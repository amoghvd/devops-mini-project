"""Tests for the Counter app. Starts the real server on a free port
and hits it over HTTP. Run with: python -m unittest test_app.py
"""
import json
import os
import tempfile
import threading
import unittest
import urllib.request
import urllib.error

import app as counter_app


def _free_port():
    import socket
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


class TestCounter(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        os.environ["VISITS_FILE"] = os.path.join(cls.tmp.name, "visits.txt")
        cls.port = _free_port()
        cls.server = counter_app.ThreadingHTTPServer(
            ("127.0.0.1", cls.port), counter_app.Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.tmp.cleanup()

    def _get(self, path):
        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}{path}", timeout=5) as r:
            return r.status, r.read().decode()

    def test_home_counts_visits(self):
        _, body1 = self._get("/api/count")
        n1 = json.loads(body1)["visits"]
        status, body = self._get("/")
        self.assertEqual(status, 200)
        self.assertIn(f"Visits: {n1 + 1}", body)
        _, body2 = self._get("/api/count")
        self.assertEqual(json.loads(body2)["visits"], n1 + 1)

    def test_health(self):
        status, body = self._get("/health")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body), {"status": "ok"})

    def test_metrics(self):
        self._get("/")
        _, body = self._get("/metrics")
        self.assertIn("visits_total", body)
        self.assertIn("app_up 1", body)

    def test_unknown_path_is_404(self):
        try:
            self._get("/nope")
            self.fail("expected 404")
        except urllib.error.HTTPError as e:
            self.assertEqual(e.code, 404)


if __name__ == "__main__":
    unittest.main()
