"""Render ücretsiz web servisini uyanık tutmak için küçük HTTP sunucusu.

Bot polling modunda çalışır; Render 15 dk inbound trafik olmazsa servisi uyutur.
GitHub Actions her 5 dakikada /ping adresine istek atınca servis açık kalır.
"""

from __future__ import annotations

import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class PingHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write("ok".encode("utf-8"))

    def log_message(self, *_args):
        # Ping isteklerini loglamayı sessiz tut.
        pass


def start() -> None:
    port = int(os.getenv("PORT", "10000"))
    server = ThreadingHTTPServer(("0.0.0.0", port), PingHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
