"""Kết nối SQLite và schema cơ sở dữ liệu."""
import os
import sqlite3
import threading

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_DB_PATH = os.path.join(BASE_DIR, "data", "kms.db")

_local = threading.local()
DB_PATH = os.environ.get("KMS_DB_PATH", DEFAULT_DB_PATH)

SCHEMA = """
PRAGMA foreign_keys = ON;

-- Danh bạ con người (PIC). Không phải hệ thống HR: chỉ lưu thông tin cần để biết "hỏi ai".
CREATE TABLE IF NOT EXISTS people (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    title TEXT,
    department TEXT,
    email TEXT,
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','busy','left')),
    domains TEXT NOT NULL DEFAULT '[]',        -- JSON list: industry/domain phụ trách
    technologies TEXT NOT NULL DEFAULT '[]',   -- JSON list
    note TEXT
);

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    salt TEXT NOT NULL,
    full_name TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('admin','sales','pm','sa','dev')),
    person_id INTEGER REFERENCES people(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS sessions (
    token TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    expires_at TEXT NOT NULL
);

-- Bộ phân loại (taxonomy) cấu hình được: sửa danh sách không cần sửa code.
CREATE TABLE IF NOT EXISTS taxonomy (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kind TEXT NOT NULL CHECK (kind IN ('industry','technology','service','problem')),
    value TEXT NOT NULL,
    UNIQUE (kind, value)
);

-- Thẻ Use Case: đối tượng trung tâm, nối phần sales (OneDrive) và phần dev (Jira).
CREATE TABLE IF NOT EXISTS use_cases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    summary TEXT NOT NULL DEFAULT '',          -- tóm tắt cho sales, đọc trong 30 giây
    -- Nhóm thông tin kinh doanh (sales điền)
    client_name TEXT,
    client_alias TEXT,                          -- tên ẩn danh khi không được showcase
    industry TEXT,
    problem TEXT,                               -- loại bài toán (taxonomy)
    business_challenge TEXT,
    business_value TEXT,
    services TEXT NOT NULL DEFAULT '[]',        -- JSON list
    onedrive_url TEXT,
    -- Nhóm thông tin kỹ thuật (PM/SA/Dev điền)
    solution TEXT,
    key_features TEXT,
    technologies TEXT NOT NULL DEFAULT '[]',    -- JSON list
    jira_url TEXT,
    lessons_learned TEXT,
    -- Nhóm quản trị
    tags TEXT NOT NULL DEFAULT '[]',            -- JSON list, tag tự do
    status TEXT NOT NULL DEFAULT 'ongoing' CHECK (status IN ('ongoing','handed_over','closed')),
    start_date TEXT,
    end_date TEXT,
    confidentiality TEXT NOT NULL DEFAULT 'internal' CHECK (confidentiality IN ('public','internal','confidential')),
    showcase_allowed INTEGER NOT NULL DEFAULT 0,
    created_by INTEGER REFERENCES users(id),
    updated_by INTEGER REFERENCES users(id),
    created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
);

CREATE TABLE IF NOT EXISTS use_case_pics (
    use_case_id INTEGER NOT NULL REFERENCES use_cases(id) ON DELETE CASCADE,
    person_id INTEGER NOT NULL REFERENCES people(id) ON DELETE CASCADE,
    role TEXT NOT NULL,                         -- Sales, PM, SA, Dev Lead, BA...
    PRIMARY KEY (use_case_id, person_id, role)
);

-- Tài sản demo lưu lâu dài (video, ảnh, slide) thay cho môi trường demo tạm thời.
CREATE TABLE IF NOT EXISTS demo_assets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    use_case_id INTEGER NOT NULL REFERENCES use_cases(id) ON DELETE CASCADE,
    kind TEXT NOT NULL CHECK (kind IN ('video','screenshot','slide','link')),
    title TEXT NOT NULL,
    url TEXT NOT NULL
);

-- Checklist thu thập tri thức ở khâu bàn giao.
CREATE TABLE IF NOT EXISTS checklist (
    use_case_id INTEGER NOT NULL REFERENCES use_cases(id) ON DELETE CASCADE,
    item_key TEXT NOT NULL,
    done INTEGER NOT NULL DEFAULT 0,
    done_by INTEGER REFERENCES users(id),
    done_at TEXT,
    PRIMARY KEY (use_case_id, item_key)
);

CREATE TABLE IF NOT EXISTS access_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    use_case_id INTEGER NOT NULL REFERENCES use_cases(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    reason TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','approved','rejected')),
    decided_by INTEGER REFERENCES users(id),
    decided_at TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
);

-- Ghi nhận sử dụng: view, copy tóm tắt, đánh dấu đã tái sử dụng.
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    use_case_id INTEGER REFERENCES use_cases(id) ON DELETE CASCADE,
    type TEXT NOT NULL CHECK (type IN ('view','copy_summary','reuse')),
    note TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
);

-- Nhật ký tìm kiếm: dùng cho đánh giá và phát hiện lỗ hổng tri thức (tìm mà không ra).
CREATE TABLE IF NOT EXISTS search_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    query TEXT,
    filters TEXT,
    result_count INTEGER NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
);

CREATE INDEX IF NOT EXISTS idx_events_uc ON events(use_case_id, type);
CREATE INDEX IF NOT EXISTS idx_pics_person ON use_case_pics(person_id);
"""


def get_conn():
    conn = getattr(_local, "conn", None)
    if conn is None:
        os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
        conn = sqlite3.connect(DB_PATH, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA journal_mode = WAL")
        _local.conn = conn
    return conn


def close_conn():
    """Đóng kết nối của luồng hiện tại (mỗi request HTTP chạy trên một luồng riêng)."""
    conn = getattr(_local, "conn", None)
    if conn is not None:
        conn.close()
        _local.conn = None


def init_db():
    conn = get_conn()
    conn.executescript(SCHEMA)
    conn.commit()


def is_empty():
    row = get_conn().execute("SELECT COUNT(*) AS n FROM users").fetchone()
    return row["n"] == 0


def rows(sql, params=()):
    return [dict(r) for r in get_conn().execute(sql, params).fetchall()]


def one(sql, params=()):
    r = get_conn().execute(sql, params).fetchone()
    return dict(r) if r else None


def execute(sql, params=()):
    conn = get_conn()
    cur = conn.execute(sql, params)
    conn.commit()
    return cur.lastrowid
