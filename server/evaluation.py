"""Module đánh giá cho khóa luận: đo thời gian tìm kiếm, tỷ lệ thành công, độ liên quan.

Mỗi "task" là một tình huống tra cứu chuẩn (vd: tìm 3 use case healthcare có AI).
Mỗi "run" là một lần một người thực hiện task, bằng hệ thống (system) hoặc cách cũ (manual).
- system: hệ thống tự bấm giờ từ lúc bắt đầu đến lúc nộp kết quả.
- manual: người quan sát nhập thời gian đo bằng đồng hồ khi người test tìm qua OneDrive/Jira/hỏi đồng nghiệp.
"""
import json
from datetime import datetime

from . import db
from .services import ApiError, now

SCHEMA = """
CREATE TABLE IF NOT EXISTS eval_tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    scenario TEXT NOT NULL,
    expected_codes TEXT NOT NULL DEFAULT '[]',   -- đáp án tham chiếu (mã thẻ)
    required_count INTEGER NOT NULL DEFAULT 1,   -- cần tìm đúng tối thiểu bao nhiêu thẻ để tính là thành công
    created_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
);
CREATE TABLE IF NOT EXISTS eval_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id INTEGER NOT NULL REFERENCES eval_tasks(id) ON DELETE CASCADE,
    user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    participant TEXT,                            -- tên/mã người tham gia (có thể ẩn danh: P01, P02...)
    participant_role TEXT,
    method TEXT NOT NULL CHECK (method IN ('system','manual')),
    started_at TEXT,
    finished_at TEXT,
    duration_sec INTEGER,
    found_codes TEXT NOT NULL DEFAULT '[]',
    correct_count INTEGER,
    success INTEGER,
    relevance INTEGER CHECK (relevance BETWEEN 1 AND 5),
    note TEXT
);
"""


def init():
    db.get_conn().executescript(SCHEMA)
    db.get_conn().commit()


def _codes(v):
    if isinstance(v, list):
        items = v
    else:
        try:
            items = json.loads(v or "[]")
        except ValueError:
            items = str(v).split(",")
    return [str(c).strip().upper() for c in items if str(c).strip()]


def list_tasks(user):
    tasks = db.rows("SELECT * FROM eval_tasks ORDER BY id")
    for t in tasks:
        t["expected_codes"] = _codes(t["expected_codes"]) if user["role"] == "admin" else None
    return {"tasks": tasks}


def save_task(user, data, task_id=None):
    if user["role"] != "admin":
        raise ApiError(403, "Chỉ Knowledge Manager được tạo task đánh giá")
    title, scenario = (data.get("title") or "").strip(), (data.get("scenario") or "").strip()
    if not title or not scenario:
        raise ApiError(400, "Cần tiêu đề và mô tả tình huống")
    vals = (title, scenario, json.dumps(_codes(data.get("expected_codes"))), int(data.get("required_count") or 1))
    if task_id:
        db.execute("UPDATE eval_tasks SET title=?, scenario=?, expected_codes=?, required_count=? WHERE id=?", vals + (task_id,))
    else:
        task_id = db.execute("INSERT INTO eval_tasks (title, scenario, expected_codes, required_count) VALUES (?,?,?,?)", vals)
    return list_tasks(user)


def start_run(user, data):
    task = db.one("SELECT * FROM eval_tasks WHERE id = ?", (data.get("task_id"),))
    if not task:
        raise ApiError(404, "Không tìm thấy task")
    run_id = db.execute(
        "INSERT INTO eval_runs (task_id, user_id, participant, participant_role, method, started_at) VALUES (?,?,?,?, 'system', ?)",
        (task["id"], user["id"], (data.get("participant") or user["full_name"]).strip(),
         data.get("participant_role") or user["role"], now()),
    )
    return {"run_id": run_id, "task": {"id": task["id"], "title": task["title"], "scenario": task["scenario"],
                                       "required_count": task["required_count"]}, "started_at": now()}


def _grade(task, found):
    expected = set(_codes(task["expected_codes"]))
    correct = len([c for c in found if c in expected])
    return correct, 1 if correct >= task["required_count"] else 0


def finish_run(user, run_id, data):
    run = db.one("SELECT * FROM eval_runs WHERE id = ?", (run_id,))
    if not run or (run["user_id"] != user["id"] and user["role"] != "admin"):
        raise ApiError(404, "Không tìm thấy lượt test")
    if run["finished_at"]:
        raise ApiError(400, "Lượt test đã kết thúc")
    task = db.one("SELECT * FROM eval_tasks WHERE id = ?", (run["task_id"],))
    found = _codes(data.get("found_codes"))
    correct, success = _grade(task, found)
    finished = now()
    started = datetime.strptime(run["started_at"], "%Y-%m-%d %H:%M:%S")
    duration = int((datetime.strptime(finished, "%Y-%m-%d %H:%M:%S") - started).total_seconds())
    rel = data.get("relevance")
    rel = int(rel) if rel not in (None, "") else None
    db.execute("""UPDATE eval_runs SET finished_at=?, duration_sec=?, found_codes=?, correct_count=?, success=?,
                  relevance=?, note=? WHERE id=?""",
               (finished, duration, json.dumps(found), correct, success, rel, data.get("note"), run_id))
    return {"run_id": run_id, "duration_sec": duration, "correct_count": correct, "success": bool(success)}


def add_manual_run(user, data):
    """Nhập kết quả baseline: người test tìm bằng cách hiện tại, người quan sát bấm giờ."""
    if user["role"] != "admin":
        raise ApiError(403, "Chỉ Knowledge Manager (người điều phối test) nhập baseline")
    task = db.one("SELECT * FROM eval_tasks WHERE id = ?", (data.get("task_id"),))
    if not task:
        raise ApiError(404, "Không tìm thấy task")
    try:
        duration = int(float(data.get("duration_sec")))
    except (TypeError, ValueError):
        raise ApiError(400, "Cần nhập thời gian (giây)")
    found = _codes(data.get("found_codes"))
    if data.get("correct_count") not in (None, ""):
        correct = int(data["correct_count"])
        success = 1 if correct >= task["required_count"] else 0
    else:
        correct, success = _grade(task, found)
    rel = data.get("relevance")
    db.execute("""INSERT INTO eval_runs (task_id, user_id, participant, participant_role, method, duration_sec,
                  found_codes, correct_count, success, relevance, note, finished_at)
                  VALUES (?,?,?,?, 'manual', ?,?,?,?,?,?,?)""",
               (task["id"], user["id"], data.get("participant"), data.get("participant_role"), duration,
                json.dumps(found), correct, success, int(rel) if rel not in (None, "") else None,
                data.get("note"), now()))
    return results(user)


def results(user):
    tasks = db.rows("SELECT id, title FROM eval_tasks ORDER BY id")
    summary = []
    for t in tasks:
        row = {"task_id": t["id"], "title": t["title"]}
        for method in ("manual", "system"):
            r = db.one("""SELECT COUNT(*) AS n, AVG(duration_sec) AS avg_time, AVG(success) AS sr, AVG(relevance) AS rel
                          FROM eval_runs WHERE task_id = ? AND method = ? AND finished_at IS NOT NULL""", (t["id"], method))
            row[method] = {"n": r["n"], "avg_time": round(r["avg_time"], 1) if r["avg_time"] is not None else None,
                           "success_rate": round(100 * r["sr"]) if r["sr"] is not None else None,
                           "avg_relevance": round(r["rel"], 2) if r["rel"] is not None else None}
        m, s = row["manual"]["avg_time"], row["system"]["avg_time"]
        row["time_reduction_pct"] = round(100 * (m - s) / m) if m and s is not None else None
        summary.append(row)
    runs = db.rows("""SELECT r.*, t.title AS task_title FROM eval_runs r JOIN eval_tasks t ON t.id = r.task_id
                      WHERE r.finished_at IS NOT NULL ORDER BY r.id DESC""")
    for r in runs:
        r["found_codes"] = _codes(r["found_codes"])
    if user["role"] != "admin":
        runs = [r for r in runs if r["user_id"] == user["id"]]
    return {"summary": summary, "runs": runs}


def export_csv(user):
    if user["role"] != "admin":
        raise ApiError(403, "Chỉ Knowledge Manager được xuất dữ liệu")
    import csv
    import io
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["run_id", "task_id", "task", "method", "participant", "participant_role", "duration_sec",
                "found_codes", "correct_count", "success", "relevance", "note", "finished_at"])
    for r in db.rows("""SELECT r.*, t.title AS task_title FROM eval_runs r JOIN eval_tasks t ON t.id=r.task_id
                        WHERE r.finished_at IS NOT NULL ORDER BY r.id"""):
        w.writerow([r["id"], r["task_id"], r["task_title"], r["method"], r["participant"], r["participant_role"],
                    r["duration_sec"], " ".join(_codes(r["found_codes"])), r["correct_count"], r["success"],
                    r["relevance"], r["note"], r["finished_at"]])
    return "﻿" + buf.getvalue()  # BOM để Excel đọc đúng tiếng Việt
