"""HTTP server (chỉ dùng thư viện chuẩn Python): REST API JSON + phục vụ frontend tĩnh."""
import json
import mimetypes
import os
import re
import traceback
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from . import auth, evaluation, services, knowledge
from .db import BASE_DIR, close_conn
from .services import ApiError

STATIC_DIR = os.path.join(BASE_DIR, "static")
mimetypes.add_type("font/woff2", ".woff2")
COOKIE = "kms_session"

ROUTES = []


def route(method, pattern, public=False):
    def deco(fn):
        ROUTES.append((method, re.compile("^" + pattern + "$"), fn, public))
        return fn
    return deco


@route("GET", "/api/knowledge")
def k_list(h,u,b,q): return knowledge.catalog(u,q)
@route("GET", "/api/knowledge/meta")
def k_meta(h,u,b,q): return knowledge.meta(u)
@route("GET", "/api/knowledge/analytics")
def k_analytics(h,u,b,q): return knowledge.analytics(u)
@route("GET", "/api/knowledge/requests")
def k_requests(h,u,b,q): return knowledge.requests(u)
@route("POST", r"/api/knowledge/requests/(\d+)")
def k_decide(h,u,b,q,i): return knowledge.decide(u,int(i),b)
@route("GET", r"/api/knowledge/(\d+)")
def k_get(h,u,b,q,i): return knowledge.detail(u,int(i))
@route("POST", "/api/knowledge")
def k_create(h,u,b,q): return knowledge.save(u,b)
@route("PUT", r"/api/knowledge/(\d+)")
def k_update(h,u,b,q,i): return knowledge.save(u,b,int(i))
@route("POST", r"/api/knowledge/(\d+)/request")
def k_request(h,u,b,q,i): return knowledge.request(u,int(i),b)
@route("POST", r"/api/knowledge/(\d+)/activity")
def k_activity(h,u,b,q,i): return knowledge.activity(u,int(i),b)

# ---------- Auth ----------
@route("POST", "/api/login", public=True)
def r_login(h, user, body, q):
    token = auth.login((body.get("username") or "").strip(), body.get("password") or "")
    if not token:
        raise ApiError(401, "Sai tên đăng nhập hoặc mật khẩu")
    h.set_cookie = f"{COOKIE}={token}; Path=/; HttpOnly; SameSite=Lax; Max-Age={auth.SESSION_HOURS * 3600}"
    return {"user": auth.public_user(auth.user_from_token(token))}


@route("POST", "/api/logout")
def r_logout(h, user, body, q):
    auth.logout(h.token)
    h.set_cookie = f"{COOKIE}=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0"
    return {"ok": True}


@route("GET", "/api/me")
def r_me(h, user, body, q):
    return {"user": auth.public_user(user)}


# ---------- Taxonomy ----------
@route("GET", "/api/taxonomy")
def r_tax(h, user, body, q):
    return services.get_taxonomy()


@route("POST", "/api/taxonomy")
def r_tax_add(h, user, body, q):
    return services.add_taxonomy(user, body)


@route("DELETE", "/api/taxonomy")
def r_tax_del(h, user, body, q):
    return services.delete_taxonomy(user, body)


# ---------- Use cases ----------
@route("GET", "/api/use-cases")
def r_search(h, user, body, q):
    return services.search_use_cases(user, q)


@route("POST", "/api/use-cases")
def r_create(h, user, body, q):
    return services.create_use_case(user, body)


@route("GET", r"/api/use-cases/(\d+)")
def r_get(h, user, body, q, uc_id):
    return services.get_use_case(user, int(uc_id), log_view=q.get("nolog") != "1")


@route("PUT", r"/api/use-cases/(\d+)")
def r_update(h, user, body, q, uc_id):
    return services.update_use_case(user, int(uc_id), body)


@route("DELETE", r"/api/use-cases/(\d+)")
def r_delete(h, user, body, q, uc_id):
    return services.delete_use_case(user, int(uc_id))


@route("POST", r"/api/use-cases/(\d+)/checklist")
def r_check(h, user, body, q, uc_id):
    return services.set_checklist(user, int(uc_id), body)


@route("POST", r"/api/use-cases/(\d+)/events")
def r_event(h, user, body, q, uc_id):
    return services.log_event(user, int(uc_id), body)


@route("POST", r"/api/use-cases/(\d+)/access-requests")
def r_req(h, user, body, q, uc_id):
    return services.create_access_request(user, int(uc_id), body)


# ---------- Access requests ----------
@route("GET", "/api/access-requests")
def r_reqs(h, user, body, q):
    return services.list_access_requests(user)


@route("POST", r"/api/access-requests/(\d+)/decide")
def r_decide(h, user, body, q, req_id):
    return services.decide_access_request(user, int(req_id), body)


# ---------- People ----------
@route("GET", "/api/people")
def r_people(h, user, body, q):
    return services.list_people(user, q)


@route("POST", "/api/people")
def r_people_add(h, user, body, q):
    return services.save_person(user, body)


@route("PUT", r"/api/people/(\d+)")
def r_people_upd(h, user, body, q, pid):
    return services.save_person(user, body, int(pid))


# ---------- Stats ----------
@route("GET", "/api/stats")
def r_stats(h, user, body, q):
    return services.get_stats(user)


# ---------- Evaluation ----------
@route("GET", "/api/eval/tasks")
def r_eval_tasks(h, user, body, q):
    return evaluation.list_tasks(user)


@route("POST", "/api/eval/tasks")
def r_eval_task_add(h, user, body, q):
    return evaluation.save_task(user, body)


@route("PUT", r"/api/eval/tasks/(\d+)")
def r_eval_task_upd(h, user, body, q, tid):
    return evaluation.save_task(user, body, int(tid))


@route("POST", "/api/eval/runs")
def r_eval_start(h, user, body, q):
    return evaluation.start_run(user, body)


@route("POST", r"/api/eval/runs/(\d+)/finish")
def r_eval_finish(h, user, body, q, rid):
    return evaluation.finish_run(user, int(rid), body)


@route("POST", "/api/eval/manual-runs")
def r_eval_manual(h, user, body, q):
    return evaluation.add_manual_run(user, body)


@route("GET", "/api/eval/results")
def r_eval_results(h, user, body, q):
    return evaluation.results(user)


@route("GET", "/api/eval/export.csv")
def r_eval_export(h, user, body, q):
    h.raw_response = ("text/csv; charset=utf-8", evaluation.export_csv(user).encode("utf-8"),
                      "kms_evaluation_results.csv")
    return None


class Handler(BaseHTTPRequestHandler):
    server_version = "SavvyKMS/0.1"

    def log_message(self, fmt, *args):
        if os.environ.get("KMS_QUIET") != "1":
            super().log_message(fmt, *args)

    def _token(self):
        c = SimpleCookie(self.headers.get("Cookie", ""))
        return c[COOKIE].value if COOKIE in c else None

    def _send(self, status, payload, content_type="application/json; charset=utf-8", filename=None, cache="no-store"):
        data = payload if isinstance(payload, bytes) else json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", cache)
        if filename:
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        if getattr(self, "set_cookie", None):
            self.send_header("Set-Cookie", self.set_cookie)
        self.end_headers()
        self.wfile.write(data)

    def _handle(self, method):
        self.set_cookie = None
        self.raw_response = None
        parsed = urlparse(self.path)
        path = parsed.path
        if not path.startswith("/api/"):
            if method != "GET":
                return self._send(405, {"error": "Method not allowed"})
            return self._static(path)
        query = {k: v[0] for k, v in parse_qs(parsed.query).items()}
        try:
            body = {}
            length = int(self.headers.get("Content-Length") or 0)
            if length:
                if length > 2_000_000:
                    raise ApiError(413, "Dữ liệu quá lớn")
                raw = self.rfile.read(length)
                body = json.loads(raw.decode("utf-8")) if raw else {}
            for m, pattern, fn, public in ROUTES:
                if m != method:
                    continue
                match = pattern.match(path)
                if not match:
                    continue
                self.token = self._token()
                user = auth.user_from_token(self.token)
                if not public and not user:
                    raise ApiError(401, "Bạn cần đăng nhập")
                result = fn(self, user, body, query, *match.groups())
                if self.raw_response:
                    ctype, data, fname = self.raw_response
                    return self._send(200, data, ctype, fname)
                return self._send(200, result)
            raise ApiError(404, "Không có API này")
        except ApiError as e:
            self._send(e.status, {"error": e.message})
        except json.JSONDecodeError:
            self._send(400, {"error": "JSON không hợp lệ"})
        except Exception:
            traceback.print_exc()
            self._send(500, {"error": "Lỗi máy chủ"})
        finally:
            close_conn()

    def _static(self, path):
        if path in ("", "/"):
            path = "/index.html"
        full = os.path.normpath(os.path.join(STATIC_DIR, path.lstrip("/")))
        if not full.startswith(STATIC_DIR) or not os.path.isfile(full):
            full = os.path.join(STATIC_DIR, "index.html")
        ctype = mimetypes.guess_type(full)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript",):
            ctype += "; charset=utf-8"
        cache = "public, max-age=604800, immutable" if ctype.startswith("font/") else "no-store"
        with open(full, "rb") as f:
            self._send(200, f.read(), ctype, cache=cache)

    def do_GET(self):
        self._handle("GET")

    def do_POST(self):
        self._handle("POST")

    def do_PUT(self):
        self._handle("PUT")

    def do_DELETE(self):
        self._handle("DELETE")


def serve(host, port):
    httpd = ThreadingHTTPServer((host, port), Handler)
    print(f"Savvycom KMS đang chạy tại http://{host if host != '0.0.0.0' else 'localhost'}:{port}")
    print("Nhấn Ctrl+C để dừng.")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nĐã dừng.")
    finally:
        httpd.server_close()
