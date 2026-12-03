"""Đăng nhập, phiên làm việc và quy tắc phân quyền."""
import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from . import db

SESSION_HOURS = 12


def _now():
    return datetime.now(timezone.utc).replace(tzinfo=None)

# Nhóm trường theo vai trò nhập liệu: mỗi người chỉ điền phần mình nắm.
BUSINESS_FIELDS = {
    "client_name", "client_alias", "industry", "problem", "business_challenge",
    "business_value", "services", "onedrive_url",
}
TECH_FIELDS = {
    "solution", "key_features", "technologies", "jira_url", "lessons_learned",
}
COMMON_FIELDS = {
    "title", "summary", "tags", "status", "start_date", "end_date",
    "confidentiality", "showcase_allowed",
}

ROLE_LABELS = {
    "admin": "Knowledge Manager",
    "sales": "Sales",
    "pm": "Project Manager",
    "sa": "Solution Architect",
    "dev": "Developer",
}


def hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 120_000)
    return digest.hex(), salt


def verify_password(password, password_hash, salt):
    digest, _ = hash_password(password, salt)
    return secrets.compare_digest(digest, password_hash)


def create_user(username, password, full_name, role, person_id=None):
    h, salt = hash_password(password)
    return db.execute(
        "INSERT INTO users (username, password_hash, salt, full_name, role, person_id) VALUES (?,?,?,?,?,?)",
        (username, h, salt, full_name, role, person_id),
    )


def login(username, password):
    user = db.one("SELECT * FROM users WHERE username = ?", (username,))
    if not user or not verify_password(password, user["password_hash"], user["salt"]):
        return None
    token = secrets.token_urlsafe(32)
    expires = (_now() + timedelta(hours=SESSION_HOURS)).isoformat()
    db.execute("INSERT INTO sessions (token, user_id, expires_at) VALUES (?,?,?)", (token, user["id"], expires))
    return token


def logout(token):
    db.execute("DELETE FROM sessions WHERE token = ?", (token,))


def user_from_token(token):
    if not token:
        return None
    row = db.one(
        """SELECT u.id, u.username, u.full_name, u.role, u.person_id, s.expires_at
           FROM sessions s JOIN users u ON u.id = s.user_id WHERE s.token = ?""",
        (token,),
    )
    if not row or row["expires_at"] < _now().isoformat():
        return None
    row.pop("expires_at")
    row["role_label"] = ROLE_LABELS.get(row["role"], row["role"])
    return row


def public_user(user):
    return {k: user[k] for k in ("id", "username", "full_name", "role", "role_label", "person_id")}


# ---------- Quy tắc phân quyền ----------

def is_pic(user, use_case_id):
    if not user.get("person_id"):
        return False
    return db.one(
        "SELECT 1 AS x FROM use_case_pics WHERE use_case_id = ? AND person_id = ?",
        (use_case_id, user["person_id"]),
    ) is not None


def has_grant(user, use_case_id):
    return db.one(
        "SELECT 1 AS x FROM access_requests WHERE use_case_id = ? AND user_id = ? AND status = 'approved'",
        (use_case_id, user["id"]),
    ) is not None


def can_view_full(user, uc):
    """Thẻ 'confidential' chỉ xem đầy đủ khi là admin, PIC, người tạo, hoặc đã được duyệt quyền."""
    if uc["confidentiality"] != "confidential":
        return True
    if user["role"] == "admin" or uc.get("created_by") == user["id"]:
        return True
    return is_pic(user, uc["id"]) or has_grant(user, uc["id"])


def can_create(user):
    return user["role"] in ("admin", "sales", "pm", "sa")


def editable_fields(user, uc=None):
    """Trả về tập trường user được sửa. Rỗng nghĩa là không được sửa."""
    role = user["role"]
    if role == "admin":
        return BUSINESS_FIELDS | TECH_FIELDS | COMMON_FIELDS
    if uc is not None:
        owner = uc.get("created_by") == user["id"] or is_pic(user, uc["id"])
        if not owner:
            return set()
    if role == "sales":
        return BUSINESS_FIELDS | COMMON_FIELDS
    if role in ("pm", "sa"):
        return TECH_FIELDS | COMMON_FIELDS
    if role == "dev":
        return TECH_FIELDS
    return set()


def can_decide_request(user, use_case_id):
    return user["role"] == "admin" or is_pic(user, use_case_id)
