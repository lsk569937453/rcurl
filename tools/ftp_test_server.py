#!/usr/bin/env python3
"""Very small passive-mode FTP server used to exercise rcurl's ftp command."""
import socket
import socketserver
import sys


class Handler(socketserver.StreamRequestHandler):
    def reply(self, line):
        self.wfile.write((line + "\r\n").encode("utf-8"))
        self.wfile.flush()

    def handle(self):
        data_listener = None
        self.reply("220 test ftp server ready")
        while True:
            raw = self.rfile.readline()
            if not raw:
                break
            line = raw.decode("utf-8", "replace").strip()
            if not line:
                continue
            cmd, _, arg = line.partition(" ")
            cmd = cmd.upper()
            if cmd == "USER":
                self.reply("331 Password required")
            elif cmd == "PASS":
                self.reply("230 Logged in")
            elif cmd == "CWD":
                self.reply("250 Directory changed")
            elif cmd == "TYPE":
                self.reply("200 Type set")
            elif cmd == "EPSV":
                if data_listener:
                    data_listener.close()
                data_listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                data_listener.bind(("127.0.0.1", 0))
                data_listener.listen(1)
                port = data_listener.getsockname()[1]
                self.reply(f"229 Entering Extended Passive Mode (|||{port}|)")
            elif cmd == "LIST":
                self.reply("150 Here comes the directory listing")
                conn, _ = data_listener.accept()
                conn.sendall(b"-rw-r--r-- 1 u g 10 Jan 01 00:00 file1.txt\r\n-rw-r--r-- 1 u g 20 Jan 01 00:00 file2.txt\r\n")
                conn.close()
                data_listener.close()
                data_listener = None
                self.reply("226 Directory send OK")
            elif cmd == "SITE":
                self.reply("200 SITE ok")
            elif cmd == "QUIT":
                self.reply("221 Bye")
                break
            else:
                self.reply("502 Command not implemented")


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 2121
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    server = socketserver.ThreadingTCPServer(("127.0.0.1", port), Handler)
    print(f"ftp test server on 127.0.0.1:{port}", flush=True)
    server.serve_forever()
