#!/usr/bin/env python3
"""Server pratinjau lokal: situs statis + PDF dari folder _PUSTAKA (meniru R2)."""
import http.server, socketserver, os, sys, urllib.parse, mimetypes, posixpath

ROOT = os.path.abspath("_pratinjau")
PUSTAKA = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else ""
PORT = int(os.environ.get("PORT", 8080))

class H(http.server.SimpleHTTPRequestHandler):
    def translate_path(self, path):
        p = urllib.parse.urlparse(path).path
        p = urllib.parse.unquote(p)
        if p.startswith("/pustaka/kitab"):
            rel = p[len("/pustaka/kitab"):].lstrip("/")
            return os.path.join(PUSTAKA, rel)
        if p.startswith("/pustaka"):
            rel = p[len("/pustaka"):].lstrip("/")
            return os.path.join(PUSTAKA, rel)
        if p.startswith("/kitab"):
            rel = p[len("/kitab"):].lstrip("/")
            return os.path.join(ROOT, "kitab", rel)
        return os.path.join(ROOT, p.lstrip("/"))
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()
    def log_message(self, *a): pass

socketserver.TCPServer.allow_reuse_address = True
with socketserver.ThreadingTCPServer(("0.0.0.0", PORT), H) as httpd:
    print(f"   berjalan di port {PORT} — Ctrl+C untuk berhenti", flush=True)
    httpd.serve_forever()
