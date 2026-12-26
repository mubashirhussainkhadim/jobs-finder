from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from .pipeline import load_last_scan, run_scan

STATIC_DIR = Path(__file__).resolve().parent / "static"


class FinderHandler(BaseHTTPRequestHandler):
    server_version = "KSAJobFinder/1.0"

    def log_message(self, fmt: str, *args) -> None:
        print(f"[finder] {self.address_string()} {fmt % args}")

    def _send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, payload: dict, status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self._send(status, body, "application/json; charset=utf-8")

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path in {"/", "/index.html"}:
            html = (STATIC_DIR / "index.html").read_bytes()
            self._send(200, html, "text/html; charset=utf-8")
            return
        if path == "/api/leads":
            self._json(load_last_scan())
            return
        if path == "/api/scan":
            self._json({"error": "Use POST /api/scan to start a new search"}, 405)
            return
        self._send(404, b"Not found", "text/plain; charset=utf-8")

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        if path == "/api/scan":
            self._json(run_scan())
            return
        self._send(404, b"Not found", "text/plain; charset=utf-8")


def serve(host: str = "127.0.0.1", port: int = 8765) -> None:
    httpd = ThreadingHTTPServer((host, port), FinderHandler)
    print(f"Saudi Arabia IT finder: http://{host}:{port}")
    httpd.serve_forever()
