"""Kiểm thử nhanh toàn bộ luồng chính qua API thật (chỉ dùng thư viện chuẩn).

Chạy:  python tests/test_api.py
"""
import http.cookiejar
import json
import os
import socket
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TMP = tempfile.mkdtemp()
os.environ["KMS_DB_PATH"] = os.path.join(TMP, "test.db")
os.environ["KMS_QUIET"] = "1"
sys.path.insert(0, ROOT)

from server import db, evaluation, seed, knowledge  # noqa: E402
from server.http_app import Handler  # noqa: E402
from http.server import ThreadingHTTPServer  # noqa: E402


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


PORT = free_port()
BASE = f"http://127.0.0.1:{PORT}"


class Client:
    def __init__(self):
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def call(self, method, path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(BASE + path, data=data, method=method,
                                     headers={"Content-Type": "application/json"} if data else {})
        try:
            with self.opener.open(req) as r:
                raw = r.read()
                return r.status, (json.loads(raw) if r.headers.get_content_type() == "application/json" else raw)
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}")

    def login(self, u, p="demo123"):
        status, _ = self.call("POST", "/api/login", {"username": u, "password": p})
        assert status == 200, f"login {u} failed"
        return self


def codes(res):
    return [r["code"] for r in res["results"]]


class KmsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        db.init_db()
        evaluation.init()
        seed.seed_all()
        knowledge.init()
        knowledge.seed_examples()
        seed.seed_project_access_examples()
        knowledge.seed_access_examples()
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()
        time.sleep(0.2)

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()

    def test_10_knowledge_workflow(self):
        a=Client().login('admin','admin123')
        c=Client().login('minh')
        status, items=a.call('GET','/api/knowledge')
        self.assertEqual(status,200)
        self.assertGreaterEqual(len(items),5)
        sample=items[0]
        status, created=a.call('POST','/api/knowledge',dict(title='Unique zebra control',summary='Keyword evaluation',category=knowledge.CATEGORIES[0],industry=sample['industry'],project_id=sample['project_id'],project_type=knowledge.TYPES[0],stage='Delivery',pic_id=sample['pic_id'],status='Published',restricted=1,content='SECRET TEST CONTENT',source_url='https://example.com/source'))
        self.assertEqual(status,200,created)
        i=created['id']
        # Use a different PIC if this sample happens to belong to the requester.
        r=c.call('GET',f'/api/knowledge/{i}')[1]
        if not r['locked']:
            c=Client().login('duc'); r=c.call('GET',f'/api/knowledge/{i}')[1]
        self.assertTrue(r['locked'])
        self.assertEqual(r['content'],'')
        self.assertEqual(r['source_url'],'')
        self.assertEqual(c.call('GET','/api/knowledge?q=zebra')[1][0]['id'],i)
        self.assertEqual(c.call('POST',f'/api/knowledge/{i}/request',{'reason':'Test access'})[0],200)
        req=next(x for x in a.call('GET','/api/knowledge/requests')[1] if x['item_id']==i)
        self.assertEqual(a.call('POST',f"/api/knowledge/requests/{req['id']}",{'status':'approved'})[0],200)
        self.assertEqual(c.call('GET',f'/api/knowledge/{i}')[1]['content'],'SECRET TEST CONTENT')
        before=a.call('GET','/api/knowledge/analytics')[1]
        self.assertEqual(c.call('POST',f'/api/knowledge/{i}/activity',{'kind':'reuse','note':'Testing'})[0],200)
        after=a.call('GET','/api/knowledge/analytics')[1]
        self.assertEqual(before['ranking'],after['ranking'])
        self.assertEqual(after['reuse'],before['reuse']+1)
        self.assertTrue(all('reuse' not in r for r in after['ranking']))

    def test_11_demo_knowledge_access_tickets(self):
        knowledge.seed_access_examples()
        knowledge.seed_access_examples()
        minh = Client().login('minh')
        linh = Client().login('linh')
        reqs = minh.call('GET', '/api/knowledge/requests')[1]
        samples = [r for r in reqs if r['reason'].startswith('Yêu cầu mẫu:')]
        self.assertEqual(len(samples), 2)
        outgoing = next(r for r in samples if r['project_code'] == 'UC-002')
        incoming = next(r for r in samples if r['project_code'] == 'UC-005')
        self.assertFalse(outgoing['can_decide'])
        self.assertTrue(incoming['can_decide'])

        health_doc = f"/api/knowledge/{outgoing['item_id']}"
        bank_doc = f"/api/knowledge/{incoming['item_id']}"
        health_req = f"/api/knowledge/requests/{outgoing['id']}"
        bank_req = f"/api/knowledge/requests/{incoming['id']}"
        before = minh.call('GET', health_doc)[1]
        self.assertTrue(before['locked'])
        self.assertEqual(before['my_request']['status'], 'pending')
        self.assertEqual(minh.call('POST', health_req, {'status': 'approved'})[0], 403)
        self.assertEqual(minh.call('POST', health_doc + '/request', {'reason': 'Duplicate'})[0], 400)
        self.assertEqual(linh.call('POST', health_req, {'status': 'approved'})[0], 200)
        self.assertEqual(linh.call('POST', health_req, {'status': 'rejected'})[0], 400)
        self.assertEqual(minh.call('GET', health_doc)[1]['my_request']['status'], 'approved')
        self.assertEqual(minh.call('GET', health_doc)[1]['content'], knowledge.EXAMPLE_CONTENT)

        self.assertEqual(minh.call('POST', bank_req, {'status': 'rejected'})[0], 200)
        knowledge.seed_access_examples()
        rejected = linh.call('GET', bank_doc)[1]
        self.assertEqual(rejected['my_request']['status'], 'rejected')
        self.assertTrue(rejected['locked'])
        self.assertEqual(linh.call('POST', bank_doc + '/request', {'reason': 'Try again'})[0], 200)
        self.assertEqual(linh.call('GET', bank_doc)[1]['my_request']['status'], 'pending')

    def test_01_auth(self):
        c = Client()
        self.assertEqual(c.call("GET", "/api/me")[0], 401)
        self.assertEqual(c.call("POST", "/api/login", {"username": "linh", "password": "sai"})[0], 401)
        c.login("linh")
        self.assertEqual(c.call("GET", "/api/me")[1]["user"]["role"], "sales")

    def test_02_search_vietnamese_synonyms(self):
        c = Client().login("linh")
        _, r = c.call("GET", "/api/use-cases?q=AI%20y%20t%E1%BA%BF")          # "AI y tế"
        self.assertTrue({"UC-002", "UC-003"} <= set(codes(r)), codes(r))
        _, r2 = c.call("GET", "/api/use-cases?q=ai%20y%20te")                 # không dấu
        self.assertEqual(codes(r), codes(r2))
        _, r3 = c.call("GET", "/api/use-cases?q=ekyc")
        self.assertIn("UC-005", codes(r3))
        _, r4 = c.call("GET", "/api/use-cases?q=tai")                          # 'ai' không khớp nhầm 'tai'
        self.assertNotIn("UC-010", codes(r4))

    def test_03_filters(self):
        c = Client().login("linh")
        _, r = c.call("GET", "/api/use-cases?industry=Banking%20%26%20Finance&has_demo=1")
        self.assertTrue(r["count"] > 0)
        for x in r["results"]:
            self.assertEqual(x["industry"], "Banking & Finance")
            self.assertTrue(x["has_demo"])
        _, st = c.call("GET", "/api/use-cases?industry=Healthcare&status=ongoing&log=0")
        self.assertEqual(st["count"], st["status_counts"]["ongoing"])
        self.assertTrue(st["status_counts"]["all"] >= st["count"])
        _, z = c.call("GET", "/api/use-cases?q=quantum%20computing")
        self.assertEqual(z["count"], 0)

    def test_03_demo_access_coverage(self):
        before = [
            db.one(f"SELECT COUNT(*) AS n FROM {table}")["n"]
            for table in ("use_cases", "knowledge_items", "access_requests", "knowledge_requests")
        ]
        seed.seed_project_access_examples()
        knowledge.seed_access_examples()
        self.assertEqual(before, [
            db.one(f"SELECT COUNT(*) AS n FROM {table}")["n"]
            for table in ("use_cases", "knowledge_items", "access_requests", "knowledge_requests")
        ])
        for username in ("linh", "minh", "duc", "khoa", "hung", "admin"):
            with self.subTest(username=username):
                client = Client().login(username, "admin123" if username == "admin" else "demo123")
                _, me = client.call("GET", "/api/me")
                uid = me["user"]["id"]
                send_status = "approved" if username == "admin" else "pending"

                _, projects = client.call("GET", "/api/access-requests")
                self.assertTrue(any(r["status"] == send_status for r in projects["mine"]))
                self.assertTrue(any(r["user_id"] != uid for r in projects["to_decide"]))

                _, documents = client.call("GET", "/api/knowledge/requests")
                self.assertTrue(any(r["user_id"] == uid and r["status"] == send_status for r in documents))
                self.assertTrue(any(r["user_id"] != uid and r["can_decide"] for r in documents))

    def test_04_confidential_and_access_flow(self):
        minh = Client().login("minh")
        _, r = minh.call("GET", "/api/use-cases?q=x-quang")
        uc2 = next(x for x in r["results"] if x["code"] == "UC-002")
        self.assertTrue(uc2["restricted"])
        self.assertIsNone(uc2["summary"])
        _, d = minh.call("GET", f"/api/use-cases/{uc2['id']}")
        self.assertTrue(d["restricted"])
        self.assertIsNone(d["solution"])
        self.assertEqual(d["demo_assets"], [])
        self.assertEqual(d["my_request"]["status"], "pending")      # yêu cầu có sẵn trong dữ liệu mẫu
        # Linh là PIC của UC-002 nên thấy đầy đủ và được duyệt
        linh = Client().login("linh")
        _, full = linh.call("GET", f"/api/use-cases/{uc2['id']}")
        self.assertFalse(full["restricted"])
        _, reqs = linh.call("GET", "/api/access-requests")
        req = next(x for x in reqs["to_decide"] if x["code"] == "UC-002")
        # Người không phải PIC không duyệt được
        duc = Client().login("duc")
        self.assertEqual(duc.call("POST", f"/api/access-requests/{req['id']}/decide", {"decision": "approved"})[0], 403)
        self.assertEqual(linh.call("POST", f"/api/access-requests/{req['id']}/decide", {"decision": "approved"})[0], 200)
        _, after = minh.call("GET", f"/api/use-cases/{uc2['id']}")
        self.assertFalse(after["restricted"])
        self.assertTrue(after["demo_assets"])

    def test_05_role_based_editing(self):
        hung = Client().login("hung")   # dev, PIC của UC-002
        _, r = hung.call("GET", "/api/use-cases?q=x-quang")
        uc_id = next(x["id"] for x in r["results"] if x["code"] == "UC-002")
        status, saved = hung.call("PUT", f"/api/use-cases/{uc_id}", {"solution": "Giải pháp mới", "client_name": "Hack"})
        self.assertEqual(status, 200)
        self.assertEqual(saved["solution"], "Giải pháp mới")
        self.assertEqual(saved["client_name"], "MedVision Clinic Chain")   # dev không sửa được phần kinh doanh
        _, r1 = hung.call("GET", "/api/use-cases?q=dat%20lich%20kham")
        uc1 = r1["results"][0]["id"]                                       # UC-001: hung không phải PIC
        self.assertEqual(hung.call("PUT", f"/api/use-cases/{uc1}", {"solution": "x"})[0], 403)
        self.assertEqual(hung.call("POST", "/api/use-cases", {"title": "x"})[0], 403)

    def test_06_create_checklist_events(self):
        linh = Client().login("linh")
        status, uc = linh.call("POST", "/api/use-cases", {
            "title": "App đặt lịch tiêm chủng", "industry": "Healthcare", "summary": "Đặt lịch tiêm cho trẻ",
            "services": ["Mobile App Development"], "technologies": ["Flutter"], "solution": "bị bỏ qua vì là sales"})
        self.assertEqual(status, 200)
        self.assertTrue(uc["code"].startswith("UC-"))
        self.assertIsNone(uc["solution"])
        self.assertTrue(any(p["role"] == "Sales" for p in uc["pics"]))     # người tạo tự thành PIC
        _, ck = linh.call("POST", f"/api/use-cases/{uc['id']}/checklist", {"item_key": "summary", "done": True})
        self.assertIn(ck["completeness"], (12, 13))   # 1/8 mục
        _, ev = linh.call("POST", f"/api/use-cases/{uc['id']}/events", {"type": "reuse", "note": "Proposal"})
        self.assertEqual(ev["stats"]["reuses"], 1)
        _, d = linh.call("GET", f"/api/use-cases/{uc['id']}")
        self.assertIn("Savvycom đã triển khai", d["showcase_text"])
        status, bare = linh.call("POST", "/api/use-cases", {"title": "Chỉ có tiêu đề", "summary": ""})  # form trống
        self.assertEqual(status, 200, bare)

    def test_07_people_who_to_ask(self):
        c = Client().login("linh")
        _, r = c.call("GET", "/api/people?domain=Logistics")
        self.assertTrue(r["count"] > 0)
        statuses = [p["status"] for p in r["people"]]
        self.assertEqual(statuses, sorted(statuses, key=lambda s: {"active": 0, "busy": 1, "left": 2}[s]))

    def test_08_evaluation(self):
        admin = Client().login("admin", "admin123")
        _, tasks = admin.call("GET", "/api/eval/tasks")
        t1 = tasks["tasks"][0]
        _, run = admin.call("POST", "/api/eval/runs", {"task_id": t1["id"], "participant": "P01"})
        _, done = admin.call("POST", f"/api/eval/runs/{run['run_id']}/finish",
                             {"found_codes": ["UC-002", "UC-003"], "relevance": 5})
        self.assertTrue(done["success"])
        admin.call("POST", "/api/eval/manual-runs", {"task_id": t1["id"], "participant": "P01", "duration_sec": 600,
                                                     "found_codes": "UC-002", "relevance": 3})
        _, res = admin.call("GET", "/api/eval/results")
        row = res["summary"][0]
        self.assertEqual(row["manual"]["success_rate"], 0)
        self.assertEqual(row["system"]["success_rate"], 100)
        self.assertIsNotNone(row["time_reduction_pct"])
        status, csv = admin.call("GET", "/api/eval/export.csv")
        self.assertEqual(status, 200)
        self.assertIn(b"run_id", csv)
        sales = Client().login("linh")
        self.assertIsNone(sales.call("GET", "/api/eval/tasks")[1]["tasks"][0]["expected_codes"])  # sales không thấy đáp án

    def test_09_stats_and_static(self):
        c = Client().login("admin", "admin123")
        _, s = c.call("GET", "/api/stats")
        self.assertTrue(s["total_use_cases"] >= 22)
        self.assertTrue(s["searches_total"] > 0)
        status, html = c.call("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn(b"Knowledge Hub", html)


if __name__ == "__main__":
    unittest.main(verbosity=2)
