"""HTTP notification ingress. Authentication is a Bearer token, never a URL path."""

from __future__ import annotations

import hmac
import json
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse


def bearer_matches(header: str | None, expected: str) -> bool:
    if not header or not expected:
        return False
    prefix = "bearer "
    if not header.lower().startswith(prefix):
        return False
    presented = header[len(prefix) :].strip()
    return hmac.compare_digest(presented, expected)


def make_notify_server(
    token: str,
    on_text: Callable[[str], None],
    host: str = "127.0.0.1",
    port: int = 0,
) -> ThreadingHTTPServer:
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:
            return

        def do_GET(self) -> None:
            path = urlparse(self.path).path.rstrip("/") or "/"
            if path == "/health":
                self._send(200, {"ok": True})
                return
            self._send(404, {"error": "not found"})

        def do_POST(self) -> None:
            path = urlparse(self.path).path.rstrip("/") or "/"
            if path != "/notify":
                self._send(404, {"error": "not found"})
                return
            if not bearer_matches(self.headers.get("Authorization"), token):
                self._send(401, {"error": "unauthorized"})
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                self._send(400, {"error": "invalid length"})
                return
            if length <= 0 or length > 65536:
                self._send(400, {"error": "invalid body size"})
                return
            try:
                payload = json.loads(self.rfile.read(length).decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                self._send(400, {"error": "invalid JSON"})
                return
            text = str(payload.get("text", "")).strip()
            if not text:
                self._send(400, {"error": "missing text"})
                return
            try:
                on_text(text)
            except RuntimeError as exc:
                self._send(502, {"error": str(exc)})
                return
            self._send(200, {"ok": True})

        def _send(self, status: int, payload: dict[str, object]) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    return ThreadingHTTPServer((host, port), Handler)
