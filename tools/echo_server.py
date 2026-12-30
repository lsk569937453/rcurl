#!/usr/bin/env python3
"""Small local echo server used for manual and automated verification of rcurl."""
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def _read_body(self):
        length = int(self.headers.get("Content-Length") or 0)
        return self.rfile.read(length) if length else b""

    def _send(self, status, body, content_type="text/plain; charset=utf-8", extra=None):
        payload = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        for key, value in (extra or {}).items():
            self.send_header(key, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(payload)

    def handle_any(self):
        body = self._read_body()
        path = self.path.split("?", 1)[0]
        if path == "/redirect":
            self._send(302, b"", extra={"Location": "/hello"})
            return
        if path == "/hello":
            self._send(200, "hello from echo server\n")
            return
        if path == "/status/404":
            self._send(404, "not found\n")
            return
        if path == "/binary":
            self._send(200, bytes([0, 1, 2, 255, 254]), "application/octet-stream")
            return
        if path == "/download":
            data = (b"0123456789abcdef" * 64)[:1000]
            self._send(200, data, "application/octet-stream")
            return
        if path == "/upload":
            self._send(200, "uploaded ${len(body)} bytes\n".replace("${len(body)}", str(len(body))))
            return
        try:
            text = body.decode("utf-8")
        except UnicodeDecodeError:
            text = body.hex()
        info = {
            "method": self.command,
            "path": self.path,
            "headers": {k: v for k, v in self.headers.items()},
            "body": text,
        }
        self._send(200, json.dumps(info, indent=2) + "\n", "application/json")

    do_GET = handle_any
    do_POST = handle_any
    do_PUT = handle_any
    do_DELETE = handle_any
    do_PATCH = handle_any
    do_HEAD = handle_any
    do_OPTIONS = handle_any


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8791
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"echo server listening on http://127.0.0.1:{port}", flush=True)
    server.serve_forever()
