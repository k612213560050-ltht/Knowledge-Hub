"""Savvycom Knowledge Hub — điểm khởi chạy.

Cách chạy:  python app.py            (mặc định cổng 8000)
            python app.py --port 8080
            python app.py --reset    (xóa dữ liệu, nạp lại dữ liệu mẫu)
Chỉ cần Python 3.9+, không cần cài thêm thư viện.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from server import db, evaluation, seed, knowledge  # noqa: E402
from server.http_app import serve  # noqa: E402


def main():
    # Console Windows mặc định không phải UTF-8: tránh lỗi khi in tiếng Việt.
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    parser = argparse.ArgumentParser(description="Savvycom Knowledge Hub (webapp)")
    parser.add_argument("--host", default=os.environ.get("KMS_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("KMS_PORT", "8000")))
    parser.add_argument("--reset", action="store_true", help="Xóa database và nạp lại dữ liệu mẫu")
    parser.add_argument("--no-seed", action="store_true", help="Không nạp dữ liệu mẫu (chỉ tạo tài khoản admin)")
    args = parser.parse_args()

    if args.reset:
        for suffix in ("", "-wal", "-shm"):
            path = db.DB_PATH + suffix
            if os.path.exists(path):
                os.remove(path)
        print("Đã xóa database cũ.")

    db.init_db()
    evaluation.init()
    knowledge.init()
    if db.is_empty():
        if args.no_seed:
            seed.seed_admin_only()
            print("Đã tạo tài khoản admin / admin123 (không có dữ liệu mẫu).")
        else:
            seed.seed_all()
            knowledge.seed_examples()
            print("Đã nạp dữ liệu mẫu. Tài khoản demo xem trong README.md")
    if not args.no_seed:
        knowledge.seed_access_examples()
    serve(args.host, args.port)


if __name__ == "__main__":
    main()
