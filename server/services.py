"""Nghiệp vụ chính: thẻ Use Case, tìm kiếm, PIC, xin quyền, tracking, thống kê, đánh giá."""
import json
from datetime import datetime, timedelta

from . import auth, db, search


class ApiError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status
        self.message = message


JSON_LIST_FIELDS = ("technologies", "services", "tags")

# Checklist thu thập tri thức ở khâu bàn giao (demo chỉ tồn tại ngắn quanh ngày bàn giao).
HANDOVER_CHECKLIST = [
    ("summary", "Viết tóm tắt cho sales (đọc trong 30 giây)"),
    ("business_info", "Điền bài toán kinh doanh và giá trị mang lại"),
    ("tech_info", "Điền giải pháp, công nghệ, tính năng chính"),
    ("demo_video", "Quay video demo trước khi tắt môi trường"),
    ("screenshots", "Lưu ảnh chụp các màn hình chính"),
    ("links", "Gắn link thư mục OneDrive và project Jira"),
    ("confidentiality", "Xác nhận mức độ mật và quyền showcase với khách"),
    ("lessons", "Ghi bài học rút ra"),
]
CHECKLIST_KEYS = {k for k, _ in HANDOVER_CHECKLIST}

STATUS_LABELS = {"ongoing": "Đang triển khai", "handed_over": "Đã bàn giao", "closed": "Đã đóng"}
CONF_LABELS = {"public": "Công khai", "internal": "Nội bộ", "confidential": "Mật"}
RESTRICTED_FIELDS = (
    "client_name", "business_challenge", "business_value", "solution", "key_features",
    "lessons_learned", "onedrive_url", "jira_url", "summary",
)


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _parse_list(value):
    if isinstance(value, list):
        return [str(v).strip() for v in value if str(v).strip()]
    if isinstance(value, str):
        value = value.strip()
        if not value:
            return []
        try:
            parsed = json.loads(value)
            if isinstance(parsed, list):
                return [str(v).strip() for v in parsed if str(v).strip()]
        except ValueError:
            pass
        return [v.strip() for v in value.split(",") if v.strip()]
    return []


def _decode(uc):
    for f in JSON_LIST_FIELDS:
        uc[f] = _parse_list(uc.get(f))
    uc["showcase_allowed"] = bool(uc.get("showcase_allowed"))
    return uc


# ---------------- Taxonomy ----------------

def get_taxonomy():
    out = {"industry": [], "technology": [], "service": [], "problem": []}
    for r in db.rows("SELECT kind, value FROM taxonomy ORDER BY value COLLATE NOCASE"):
        out[r["kind"]].append(r["value"])
    out["status"] = STATUS_LABELS
    out["confidentiality"] = CONF_LABELS
    out["checklist"] = [{"key": k, "label": l} for k, l in HANDOVER_CHECKLIST]
    out["pic_roles"] = ["Sales", "PM", "SA", "BA", "Dev Lead", "QA Lead"]
    return out


def add_taxonomy(user, data):
    if user["role"] != "admin":
        raise ApiError(403, "Chỉ Knowledge Manager được sửa bộ phân loại")
    kind, value = data.get("kind"), (data.get("value") or "").strip()
    if kind not in ("industry", "technology", "service", "problem") or not value:
        raise ApiError(400, "Thiếu loại hoặc giá trị")
    db.execute("INSERT OR IGNORE INTO taxonomy (kind, value) VALUES (?,?)", (kind, value))
    return get_taxonomy()


def delete_taxonomy(user, data):
    if user["role"] != "admin":
        raise ApiError(403, "Chỉ Knowledge Manager được sửa bộ phân loại")
    db.execute("DELETE FROM taxonomy WHERE kind = ? AND value = ?", (data.get("kind"), data.get("value")))
    return get_taxonomy()


# ---------------- Use Case: đọc ----------------

def _pics(uc_id):
    return db.rows(
        """SELECT p.id AS person_id, p.full_name, p.title, p.status, p.email, ucp.role
           FROM use_case_pics ucp JOIN people p ON p.id = ucp.person_id
           WHERE ucp.use_case_id = ? ORDER BY ucp.role""",
        (uc_id,),
    )


def _checklist(uc_id):
    done = {r["item_key"]: r for r in db.rows("SELECT * FROM checklist WHERE use_case_id = ?", (uc_id,))}
    items = []
    for key, label in HANDOVER_CHECKLIST:
        r = done.get(key)
        items.append({"key": key, "label": label, "done": bool(r and r["done"]), "done_at": r and r["done_at"]})
    return items


def _completeness(uc_id):
    n = db.one("SELECT COUNT(*) AS n FROM checklist WHERE use_case_id = ? AND done = 1", (uc_id,))["n"]
    return round(100 * n / len(HANDOVER_CHECKLIST))


def _counts(uc_id):
    r = db.one(
        """SELECT SUM(type='view') AS views, SUM(type='reuse') AS reuses, SUM(type='copy_summary') AS copies
           FROM events WHERE use_case_id = ?""",
        (uc_id,),
    )
    return {k: (r[k] or 0) for k in ("views", "reuses", "copies")}


def _client_display(uc, full):
    if full and uc.get("client_name"):
        return uc["client_name"]
    return uc.get("client_alias") or "Khách hàng (ẩn danh)"


def showcase_text(uc):
    """Đoạn mô tả để sales copy vào proposal/email. Dùng tên ẩn danh nếu chưa được phép showcase."""
    client = uc["client_name"] if uc["showcase_allowed"] and uc.get("client_name") else (
        uc.get("client_alias") or "một khách hàng")
    parts = [f"Savvycom đã triển khai {uc['title']} cho {client}"]
    if uc.get("industry"):
        parts[0] += f" trong lĩnh vực {uc['industry']}"
    parts[0] += "."
    if uc.get("business_challenge"):
        parts.append(f"Bài toán: {uc['business_challenge']}")
    if uc.get("solution"):
        parts.append(f"Giải pháp: {uc['solution']}")
    if uc["technologies"]:
        parts.append("Công nghệ: " + ", ".join(uc["technologies"]) + ".")
    if uc.get("business_value"):
        parts.append(f"Kết quả: {uc['business_value']}")
    return "\n".join(parts)


def get_use_case_raw(uc_id):
    uc = db.one("SELECT * FROM use_cases WHERE id = ?", (uc_id,))
    if not uc:
        raise ApiError(404, "Không tìm thấy thẻ Use Case")
    return _decode(uc)


def get_use_case(user, uc_id, log_view=True):
    uc = get_use_case_raw(uc_id)
    full = auth.can_view_full(user, uc)
    uc["restricted"] = not full
    uc["client_display"] = _client_display(uc, full)
    uc["pics"] = _pics(uc_id)
    uc["checklist"] = _checklist(uc_id)
    uc["completeness"] = _completeness(uc_id)
    uc["stats"] = _counts(uc_id)
    uc["editable_fields"] = sorted(auth.editable_fields(user, uc))
    uc["can_delete"] = user["role"] == "admin"
    uc["can_decide"] = auth.can_decide_request(user, uc_id)
    creator = db.one("SELECT full_name FROM users WHERE id = ?", (uc.get("created_by"),)) if uc.get("created_by") else None
    updater = db.one("SELECT full_name FROM users WHERE id = ?", (uc.get("updated_by"),)) if uc.get("updated_by") else None
    uc["created_by_name"] = creator and creator["full_name"]
    uc["updated_by_name"] = updater and updater["full_name"]
    if full:
        uc["demo_assets"] = db.rows("SELECT id, kind, title, url FROM demo_assets WHERE use_case_id = ?", (uc_id,))
        uc["showcase_text"] = showcase_text(uc)
    else:
        for f in RESTRICTED_FIELDS:
            uc[f] = None
        uc["demo_assets"] = []
        uc["has_demo"] = db.one("SELECT COUNT(*) AS n FROM demo_assets WHERE use_case_id = ?", (uc_id,))["n"] > 0
        uc["showcase_text"] = None
        req = db.one(
            "SELECT status, created_at FROM access_requests WHERE use_case_id = ? AND user_id = ? ORDER BY id DESC LIMIT 1",
            (uc_id, user["id"]),
        )
        uc["my_request"] = req
    if log_view:
        db.execute("INSERT INTO events (user_id, use_case_id, type) VALUES (?,?, 'view')", (user["id"], uc_id))
    return uc


# ---------------- Tìm kiếm ----------------

def search_use_cases(user, params):
    q = (params.get("q") or "").strip()
    filters = {k: params.get(k) for k in ("industry", "technology", "service", "problem", "status",
                                          "confidentiality", "has_demo", "showcase", "pic") if params.get(k)}
    sort = params.get("sort") or ("relevance" if q else "newest")

    all_ucs = [_decode(u) for u in db.rows("SELECT * FROM use_cases")]
    demo_counts = {r["use_case_id"]: r["n"] for r in db.rows(
        "SELECT use_case_id, COUNT(*) AS n FROM demo_assets GROUP BY use_case_id")}
    pic_map = {}
    for r in db.rows("""SELECT ucp.use_case_id, p.id, p.full_name, ucp.role FROM use_case_pics ucp
                        JOIN people p ON p.id = ucp.person_id"""):
        pic_map.setdefault(r["use_case_id"], []).append({"person_id": r["id"], "full_name": r["full_name"], "role": r["role"]})
    event_counts = {}
    for r in db.rows("SELECT use_case_id, type, COUNT(*) AS n FROM events GROUP BY use_case_id, type"):
        event_counts.setdefault(r["use_case_id"], {})[r["type"]] = r["n"]
    done_counts = {r["use_case_id"]: r["n"] for r in db.rows(
        "SELECT use_case_id, COUNT(*) AS n FROM checklist WHERE done = 1 GROUP BY use_case_id")}

    concepts = search.expand_query(q)
    results = []
    for uc in all_ucs:
        if filters.get("industry") and uc.get("industry") != filters["industry"]:
            continue
        if filters.get("technology") and filters["technology"] not in uc["technologies"]:
            continue
        if filters.get("service") and filters["service"] not in uc["services"]:
            continue
        if filters.get("problem") and uc.get("problem") != filters["problem"]:
            continue
        if filters.get("confidentiality") and uc["confidentiality"] != filters["confidentiality"]:
            continue
        if filters.get("has_demo") == "1" and not demo_counts.get(uc["id"]):
            continue
        if filters.get("showcase") == "1" and not uc["showcase_allowed"]:
            continue
        if filters.get("pic") and not any(str(p["person_id"]) == str(filters["pic"]) for p in pic_map.get(uc["id"], [])):
            continue

        full = auth.can_view_full(user, uc)
        uc["client_display"] = _client_display(uc, full)
        index_source = dict(uc)
        if not full:
            for f in RESTRICTED_FIELDS:
                index_source[f] = None
        score, matched = search.score_use_case(search.build_index(index_source), concepts, q)
        if score <= 0:
            continue
        ev = event_counts.get(uc["id"], {})
        results.append({
            "id": uc["id"], "code": uc["code"], "title": uc["title"],
            "summary": uc["summary"] if full else None,
            "client_display": uc["client_display"], "industry": uc["industry"], "problem": uc["problem"],
            "technologies": uc["technologies"], "services": uc["services"], "tags": uc["tags"],
            "status": uc["status"], "confidentiality": uc["confidentiality"],
            "showcase_allowed": uc["showcase_allowed"], "restricted": not full,
            "start_date": uc["start_date"], "end_date": uc["end_date"],
            "has_demo": bool(demo_counts.get(uc["id"])), "pics": pic_map.get(uc["id"], []),
            "views": ev.get("view", 0), "reuses": ev.get("reuse", 0),
            "completeness": round(100 * done_counts.get(uc["id"], 0) / len(HANDOVER_CHECKLIST)),
            "score": score if q else None, "matched_fields": matched, "updated_at": uc["updated_at"],
        })

    # Đếm theo trạng thái TRƯỚC khi lọc trạng thái: dùng cho hàng chip trạng thái (trục điều hướng chính).
    status_counts = {"all": len(results)}
    for r in results:
        status_counts[r["status"]] = status_counts.get(r["status"], 0) + 1
    if filters.get("status"):
        results = [r for r in results if r["status"] == filters["status"]]

    if sort == "relevance" and q:
        results.sort(key=lambda r: (-r["score"], -r["reuses"], r["title"]))
    elif sort == "popular":
        results.sort(key=lambda r: (-r["reuses"], -r["views"], r["title"]))
    elif sort == "updated":
        results.sort(key=lambda r: (r["updated_at"] or "", r["id"]), reverse=True)
    elif sort == "completeness":
        results.sort(key=lambda r: (-r["completeness"], r["title"]))
    else:
        results.sort(key=lambda r: (r["end_date"] or r["start_date"] or "", r["id"]), reverse=True)

    if (q or filters) and params.get("log") != "0":   # log=0: truy vấn nội bộ của giao diện, không tính là tìm kiếm
        db.execute(
            "INSERT INTO search_logs (user_id, query, filters, result_count) VALUES (?,?,?,?)",
            (user["id"], q, json.dumps(filters, ensure_ascii=False), len(results)),
        )
    return {"query": q, "filters": filters, "sort": sort, "count": len(results), "results": results,
            "status_counts": status_counts,
            "expanded_terms": [c[0] if len(c) == 1 else c for c in concepts]}


# ---------------- Use Case: tạo / sửa / xóa ----------------

def _next_code():
    rows = db.rows("SELECT code FROM use_cases WHERE code LIKE 'UC-%'")
    nums = [int(r["code"][3:]) for r in rows if r["code"][3:].isdigit()]
    return f"UC-{(max(nums) + 1) if nums else 1:03d}"


def _apply_fields(data, allowed):
    values = {}
    for field in allowed:
        if field not in data:
            continue
        v = data[field]
        if field in JSON_LIST_FIELDS:
            v = json.dumps(_parse_list(v), ensure_ascii=False)
        elif field == "showcase_allowed":
            v = 1 if v in (True, 1, "1", "true", "on") else 0
        elif field == "status" and v not in STATUS_LABELS:
            raise ApiError(400, "Trạng thái không hợp lệ")
        elif field == "confidentiality" and v not in CONF_LABELS:
            raise ApiError(400, "Mức độ mật không hợp lệ")
        elif field == "summary":
            v = (v or "").strip()            # cột NOT NULL: dùng chuỗi rỗng thay vì NULL
        elif isinstance(v, str):
            v = v.strip() or None
        values[field] = v
    return values


def _save_relations(uc_id, data):
    if "pics" in data and isinstance(data["pics"], list):
        db.execute("DELETE FROM use_case_pics WHERE use_case_id = ?", (uc_id,))
        for p in data["pics"]:
            if p.get("person_id") and p.get("role"):
                db.execute("INSERT OR IGNORE INTO use_case_pics (use_case_id, person_id, role) VALUES (?,?,?)",
                           (uc_id, int(p["person_id"]), p["role"]))
    if "demo_assets" in data and isinstance(data["demo_assets"], list):
        db.execute("DELETE FROM demo_assets WHERE use_case_id = ?", (uc_id,))
        for a in data["demo_assets"]:
            if a.get("url") and a.get("title"):
                kind = a.get("kind") if a.get("kind") in ("video", "screenshot", "slide", "link") else "link"
                db.execute("INSERT INTO demo_assets (use_case_id, kind, title, url) VALUES (?,?,?,?)",
                           (uc_id, kind, a["title"], a["url"]))


def create_use_case(user, data):
    if not auth.can_create(user):
        raise ApiError(403, "Vai trò của bạn không được tạo thẻ mới")
    if not (data.get("title") or "").strip():
        raise ApiError(400, "Cần có tiêu đề")
    allowed = auth.editable_fields(user)
    values = _apply_fields(data, allowed)
    code = (data.get("code") or "").strip() or _next_code()
    if db.one("SELECT 1 AS x FROM use_cases WHERE code = ?", (code,)):
        raise ApiError(400, f"Mã {code} đã tồn tại")
    values.update({"code": code, "created_by": user["id"], "updated_by": user["id"],
                   "created_at": now(), "updated_at": now()})
    cols = ", ".join(values)
    marks = ", ".join("?" for _ in values)
    uc_id = db.execute(f"INSERT INTO use_cases ({cols}) VALUES ({marks})", tuple(values.values()))
    _save_relations(uc_id, data)
    # Người tạo tự động là PIC nếu có hồ sơ người và chưa được thêm.
    if user.get("person_id") and not auth.is_pic(user, uc_id):
        role = {"sales": "Sales", "pm": "PM", "sa": "SA", "dev": "Dev Lead"}.get(user["role"])
        if role:
            db.execute("INSERT OR IGNORE INTO use_case_pics VALUES (?,?,?)", (uc_id, user["person_id"], role))
    return get_use_case(user, uc_id, log_view=False)


def update_use_case(user, uc_id, data):
    uc = get_use_case_raw(uc_id)
    allowed = auth.editable_fields(user, uc)
    if not allowed:
        raise ApiError(403, "Bạn không phải PIC hoặc người tạo thẻ này")
    values = _apply_fields(data, allowed)
    if "title" in values and not values["title"]:
        raise ApiError(400, "Cần có tiêu đề")
    values.update({"updated_by": user["id"], "updated_at": now()})
    sets = ", ".join(f"{k} = ?" for k in values)
    db.execute(f"UPDATE use_cases SET {sets} WHERE id = ?", tuple(values.values()) + (uc_id,))
    relations = {"demo_assets": data["demo_assets"]} if "demo_assets" in data else {}
    if "pics" in data and user["role"] != "dev":   # Dev chỉ sửa phần kỹ thuật, không đổi PIC
        relations["pics"] = data["pics"]
    _save_relations(uc_id, relations)
    return get_use_case(user, uc_id, log_view=False)


def delete_use_case(user, uc_id):
    if user["role"] != "admin":
        raise ApiError(403, "Chỉ Knowledge Manager được xóa thẻ")
    get_use_case_raw(uc_id)
    if db.one("SELECT name FROM sqlite_master WHERE type='table' AND name='knowledge_items'") and db.one("SELECT id FROM knowledge_items WHERE project_id=? LIMIT 1", (uc_id,)):
        raise ApiError(409, "Project has linked knowledge items; reassign them before deleting")
    db.execute("DELETE FROM use_cases WHERE id = ?", (uc_id,))
    return {"ok": True}


def set_checklist(user, uc_id, data):
    uc = get_use_case_raw(uc_id)
    if not auth.editable_fields(user, uc):
        raise ApiError(403, "Chỉ PIC hoặc người tạo thẻ được cập nhật checklist")
    key = data.get("item_key")
    if key not in CHECKLIST_KEYS:
        raise ApiError(400, "Mục checklist không hợp lệ")
    done = 1 if data.get("done") else 0
    db.execute(
        """INSERT INTO checklist (use_case_id, item_key, done, done_by, done_at) VALUES (?,?,?,?,?)
           ON CONFLICT(use_case_id, item_key) DO UPDATE SET done=excluded.done, done_by=excluded.done_by, done_at=excluded.done_at""",
        (uc_id, key, done, user["id"], now() if done else None),
    )
    return {"checklist": _checklist(uc_id), "completeness": _completeness(uc_id)}


def log_event(user, uc_id, data):
    get_use_case_raw(uc_id)
    etype = data.get("type")
    if etype not in ("copy_summary", "reuse"):
        raise ApiError(400, "Loại sự kiện không hợp lệ")
    db.execute("INSERT INTO events (user_id, use_case_id, type, note) VALUES (?,?,?,?)",
               (user["id"], uc_id, etype, (data.get("note") or "").strip() or None))
    return {"ok": True, "stats": _counts(uc_id)}


# ---------------- Xin quyền truy cập thẻ mật ----------------

def create_access_request(user, uc_id, data):
    uc = get_use_case_raw(uc_id)
    if auth.can_view_full(user, uc):
        raise ApiError(400, "Bạn đã có quyền xem thẻ này")
    reason = (data.get("reason") or "").strip()
    if len(reason) < 5:
        raise ApiError(400, "Hãy ghi lý do cần xem (vd: chuẩn bị proposal cho khách X)")
    if db.one("SELECT 1 AS x FROM access_requests WHERE use_case_id=? AND user_id=? AND status='pending'", (uc_id, user["id"])):
        raise ApiError(400, "Bạn đã gửi yêu cầu, đang chờ duyệt")
    db.execute("INSERT INTO access_requests (use_case_id, user_id, reason) VALUES (?,?,?)", (uc_id, user["id"], reason))
    return {"ok": True}


def list_access_requests(user):
    base = """SELECT ar.*, uc.code, uc.title, u.full_name AS requester, d.full_name AS decider
              FROM access_requests ar JOIN use_cases uc ON uc.id = ar.use_case_id
              JOIN users u ON u.id = ar.user_id LEFT JOIN users d ON d.id = ar.decided_by"""
    mine = db.rows(base + " WHERE ar.user_id = ? ORDER BY ar.id DESC", (user["id"],))
    if user["role"] == "admin":
        to_decide = db.rows(base + " WHERE ar.status = 'pending' ORDER BY ar.id")
    elif user.get("person_id"):
        to_decide = db.rows(base + """ WHERE ar.status = 'pending' AND ar.use_case_id IN
                                (SELECT use_case_id FROM use_case_pics WHERE person_id = ?) ORDER BY ar.id""",
                            (user["person_id"],))
    else:
        to_decide = []
    return {"mine": mine, "to_decide": to_decide}


def decide_access_request(user, req_id, data):
    req = db.one("SELECT * FROM access_requests WHERE id = ?", (req_id,))
    if not req:
        raise ApiError(404, "Không tìm thấy yêu cầu")
    if not auth.can_decide_request(user, req["use_case_id"]):
        raise ApiError(403, "Chỉ PIC của thẻ hoặc Knowledge Manager được duyệt")
    if req["status"] != "pending":
        raise ApiError(400, "Yêu cầu đã được xử lý")
    decision = data.get("decision")
    if decision not in ("approved", "rejected"):
        raise ApiError(400, "Quyết định không hợp lệ")
    db.execute("UPDATE access_requests SET status=?, decided_by=?, decided_at=? WHERE id=?",
               (decision, user["id"], now(), req_id))
    return list_access_requests(user)


# ---------------- Danh bạ PIC: "hỏi ai" ----------------

def _decode_person(p):
    p["domains"] = _parse_list(p.get("domains"))
    p["technologies"] = _parse_list(p.get("technologies"))
    return p


def list_people(user, params):
    q = search.normalize(params.get("q"))
    domain = params.get("domain")
    tech = params.get("technology")
    status = params.get("status")
    people = [_decode_person(p) for p in db.rows("SELECT * FROM people ORDER BY full_name")]
    links = db.rows("""SELECT ucp.person_id, ucp.role, uc.id, uc.code, uc.title, uc.industry, uc.technologies, uc.status
                       FROM use_case_pics ucp JOIN use_cases uc ON uc.id = ucp.use_case_id""")
    by_person = {}
    for l in links:
        l["technologies"] = _parse_list(l["technologies"])
        by_person.setdefault(l["person_id"], []).append(l)
    out = []
    for p in people:
        ucs = by_person.get(p["id"], [])
        if params.get("project_id") and not any(str(u["id"]) == params["project_id"] for u in ucs):
            continue
        if status and p["status"] != status:
            continue
        if q:
            hay = search.normalize([p["full_name"], p.get("title"), p.get("department"), p["domains"], p["technologies"]])
            if q not in hay:
                continue
        match = 0
        if domain:
            match += sum(1 for u in ucs if u["industry"] == domain) + (2 if domain in p["domains"] else 0)
            if match == 0:
                continue
        if tech:
            m = sum(1 for u in ucs if tech in u["technologies"]) + (2 if tech in p["technologies"] else 0)
            if m == 0:
                continue
            match += m
        p["use_cases"] = [{"id": u["id"], "code": u["code"], "title": u["title"], "role": u["role"]} for u in ucs]
        p["use_case_count"] = len({u["id"] for u in ucs})
        p["match_score"] = match
        out.append(p)
    if domain or tech:
        # Ưu tiên người còn làm việc, nhiều kinh nghiệm liên quan.
        status_rank = {"active": 0, "busy": 1, "left": 2}
        out.sort(key=lambda p: (status_rank.get(p["status"], 3), -p["match_score"], p["full_name"]))
    return {"count": len(out), "people": out}


def save_person(user, data, person_id=None):
    if user["role"] != "admin":
        raise ApiError(403, "Chỉ Knowledge Manager được sửa danh bạ PIC")
    name = (data.get("full_name") or "").strip()
    if not name:
        raise ApiError(400, "Cần có họ tên")
    st = data.get("status") if data.get("status") in ("active", "busy", "left") else "active"
    vals = (name, data.get("title"), data.get("department"), data.get("email"), st,
            json.dumps(_parse_list(data.get("domains")), ensure_ascii=False),
            json.dumps(_parse_list(data.get("technologies")), ensure_ascii=False), data.get("note"))
    if person_id:
        db.execute("""UPDATE people SET full_name=?, title=?, department=?, email=?, status=?, domains=?,
                      technologies=?, note=? WHERE id=?""", vals + (person_id,))
    else:
        person_id = db.execute("""INSERT INTO people (full_name, title, department, email, status, domains,
                                  technologies, note) VALUES (?,?,?,?,?,?,?,?)""", vals)
    return _decode_person(db.one("SELECT * FROM people WHERE id = ?", (person_id,)))


# ---------------- Thống kê ----------------

def get_stats(user):
    since = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d %H:%M:%S")
    total = db.one("SELECT COUNT(*) AS n FROM use_cases")["n"]
    with_demo = db.one("SELECT COUNT(DISTINCT use_case_id) AS n FROM demo_assets")["n"]
    done = db.one("SELECT COUNT(*) AS n FROM checklist WHERE done = 1")["n"]
    searches = db.one("SELECT COUNT(*) AS n, AVG(result_count) AS avg FROM search_logs")
    zero = db.one("SELECT COUNT(*) AS n FROM search_logs WHERE result_count = 0")["n"]
    return {
        "total_use_cases": total,
        "with_demo": with_demo,
        "showcase_allowed": db.one("SELECT COUNT(*) AS n FROM use_cases WHERE showcase_allowed = 1")["n"],
        "avg_completeness": round(100 * done / (total * len(HANDOVER_CHECKLIST))) if total else 0,
        "people_total": db.one("SELECT COUNT(*) AS n FROM people")["n"],
        "by_industry": db.rows("SELECT COALESCE(industry,'(chưa phân loại)') AS label, COUNT(*) AS n FROM use_cases GROUP BY 1 ORDER BY n DESC"),
        "by_status": db.rows("SELECT status AS label, COUNT(*) AS n FROM use_cases GROUP BY 1 ORDER BY n DESC"),
        "top_viewed": db.rows("""SELECT uc.id, uc.code, uc.title, COUNT(*) AS n FROM events e JOIN use_cases uc ON uc.id=e.use_case_id
                                 WHERE e.type='view' GROUP BY uc.id ORDER BY n DESC LIMIT 5"""),
        "top_reused": db.rows("""SELECT uc.id, uc.code, uc.title, COUNT(*) AS n FROM events e JOIN use_cases uc ON uc.id=e.use_case_id
                                 WHERE e.type IN ('reuse','copy_summary') GROUP BY uc.id ORDER BY n DESC LIMIT 5"""),
        "events_30d": db.rows("SELECT type AS label, COUNT(*) AS n FROM events WHERE created_at >= ? GROUP BY type", (since,)),
        "searches_total": searches["n"],
        "searches_avg_results": round(searches["avg"] or 0, 1),
        "zero_result_rate": round(100 * zero / searches["n"]) if searches["n"] else 0,
        "zero_result_queries": db.rows("""SELECT query, filters, COUNT(*) AS n, MAX(created_at) AS last FROM search_logs
                                          WHERE result_count = 0 GROUP BY query, filters ORDER BY n DESC, last DESC LIMIT 10"""),
        "recent_searches": db.rows("""SELECT s.query, s.filters, s.result_count, s.created_at, u.full_name FROM search_logs s
                                      LEFT JOIN users u ON u.id = s.user_id ORDER BY s.id DESC LIMIT 10"""),
        "incomplete": db.rows("""SELECT uc.id, uc.code, uc.title, uc.status,
                                 (SELECT COUNT(*) FROM checklist c WHERE c.use_case_id = uc.id AND c.done = 1) AS done
                                 FROM use_cases uc WHERE uc.status != 'ongoing' ORDER BY done ASC, uc.code LIMIT 8"""),
        "checklist_total": len(HANDOVER_CHECKLIST),
    }
