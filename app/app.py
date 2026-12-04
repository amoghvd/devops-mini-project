#!/usr/bin/env python3
"""Counter: a tiny visit-counter web app (standard library only).

Endpoints:
  GET /           HTML page: how many visits, which pod served you, uptime
  GET /health     {"status": "ok"}            (used by Kubernetes probes)
  GET /api/count  {"visits": N}              (JSON)
  GET /metrics    Prometheus metrics (no sidecar needed: built in)

The visit count is kept in a file (VISITS_FILE, default visits.txt in
the working directory) so it survives a restart of the process. In
Kubernetes the file lives on an emptyDir volume mounted at /data.
"""
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("PORT", "8080"))
HOST = os.environ.get("HOST", "0.0.0.0")
VISITS_FILE = os.environ.get("VISITS_FILE", "visits.txt")
STARTED = time.time()

_lock = threading.Lock()
_requests_total = 0


def _read_visits():
    try:
        with open(VISITS_FILE) as f:
            return int(f.read().strip() or 0)
    except (OSError, ValueError):
        return 0


def _write_visits(n):
    tmp = VISITS_FILE + ".tmp"
    with open(tmp, "w") as f:
        f.write(str(n))
    os.replace(tmp, VISITS_FILE)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, status, body, ctype="text/html"):
        data = body.encode() if isinstance(body, str) else body
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        global _requests_total
        with _lock:
            _requests_total += 1
        if self.path == "/":
            with _lock:
                visits = _read_visits() + 1
                _write_visits(visits)
            uptime = int(time.time() - STARTED)
            pod = os.environ.get("HOSTNAME", "local")
            self._send(200, f"""<!doctype html>
<html><head><title>Counter</title></head>
<body style="font-family: sans-serif; text-align: center; margin-top: 15%">
<h1>Visits: {visits}</h1>
<p>Served by: {pod} &middot; Uptime: {uptime}s</p>
<p><a href="/api/count">JSON</a> &middot; <a href="/metrics">Metrics</a></p>
</body></html>""")
        elif self.path == "/health":
            self._send(200, json.dumps({"status": "ok"}), "application/json")
        elif self.path == "/api/count":
            with _lock:
                visits = _read_visits()
            self._send(200, json.dumps({"visits": visits}), "application/json")
        elif self.path == "/metrics":
            uptime = time.time() - STARTED
            with _lock:
                visits = _read_visits()
                reqs = _requests_total
            self._send(200, (
                "# HELP visits_total Total visits to the home page\n"
                "# TYPE visits_total counter\n"
                f"visits_total {visits}\n"
                "# HELP http_requests_total Total HTTP requests handled\n"
                "# TYPE http_requests_total counter\n"
                f"http_requests_total {reqs}\n"
                "# HELP app_uptime_seconds Seconds since the process started\n"
                "# TYPE app_uptime_seconds gauge\n"
                f"app_uptime_seconds {uptime:.1f}\n"
                "# HELP app_up 1 when the app is running\n"
                "# TYPE app_up gauge\n"
                "app_up 1\n"
            ), "text/plain; version=0.0.4")
        else:
            self._send(404, "<h1>404</h1><p>Try <a href='/'>home</a>.</p>")


if __name__ == "__main__":
    print(f"Counter listening on {HOST}:{PORT}", flush=True)
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
