"""HTTP boundary tests using the same server the browser uses."""
import json
import threading
import unittest
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from web_app import BASE, Handler


class WebTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        class Quiet(Handler):
            def log_message(self, *args):
                pass
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Quiet)
        cls.thread = threading.Thread(target=cls.server.serve_forever)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.thread.join()
        cls.server.server_close()

    def setUp(self):
        self.d = json.loads((BASE / "example.json").read_text())

    def request(self, path="/api/plan", data=None, headers=None):
        conn = HTTPConnection("127.0.0.1", self.server.server_port)
        try:
            conn.request("GET" if data is None else "POST", path, data, headers or {})
            response = conn.getresponse()
            return response.status, response.read()
        finally:
            conn.close()

    def plan(self, **options):
        payload = dict(scenario=self.d, route="A*", solver="MRV+FC")
        payload.update(options)
        status, body = self.request(data=json.dumps(payload), headers={"Content-Type":"application/json"})
        return status, json.loads(body)

    def test_assets(self):
        for path in ("/", "/ui.js", "/style.css", "/example.json"):
            self.assertEqual(self.request(path)[0], 200)
        self.assertEqual(self.request("/engine.py")[0], 404)

    def test_capacity(self):
        status, result = self.plan()
        self.assertEqual(status, 200)
        self.assertEqual(result["schedule"]["status"], "feasible")
        self.assertEqual(result["minutes"]["A"], 16)
        self.d["slots"][0] = 15
        self.assertEqual(self.plan()[1]["schedule"]["status"], "infeasible")

    def test_edits_and_algorithms(self):
        self.assertEqual(self.plan(route="BFS", solver="BT")[1]["minutes"]["A"], 24)
        self.d["robots"]["R2"] = [2,3]
        self.assertEqual(self.plan()[1]["schedule"]["status"], "infeasible")
        self.d["grid"][0] = "S...A"
        self.assertEqual(self.plan()[1]["minutes"]["A"], 8)

    def test_invalid(self):
        for failed in (self.plan(route="unsupported"), self.plan(scenario=None),
                       self.plan(scenario=dict(self.d, tasks={"A":{"pickup":"#"}}))):
            self.assertEqual(failed[0],400)
            self.assertIn("error", failed[1])
        self.assertEqual(self.request(data="bad", headers={"Content-Type":"application/json"})[0],400)
        self.assertEqual(self.request(data="{}")[0],415)
        self.assertEqual(self.request("/",headers={"Origin":"https://invalid.example"})[0],403)

