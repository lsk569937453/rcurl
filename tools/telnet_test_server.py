#!/usr/bin/env python3
"""Minimal line-oriented server used to exercise the telnet command."""
import socketserver
import sys


class Handler(socketserver.BaseRequestHandler):
    def handle(self):
        self.request.sendall(b"Welcome to the test server\r\n")
        buf = b""
        while True:
            try:
                data = self.request.recv(1024)
            except OSError:
                return
            if not data:
                return
            buf += data
            while b"\n" in buf:
                line, buf = buf.split(b"\n", 1)
                text = line.rstrip(b"\r")
                if text == b"quit":
                    self.request.sendall(b"Goodbye\r\n")
                    return
                self.request.sendall(b"ECHO: " + text + b"\r\n")


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8792
    server = socketserver.ThreadingTCPServer(("127.0.0.1", port), Handler)
    print(f"telnet test server on 127.0.0.1:{port}", flush=True)
    server.serve_forever()
