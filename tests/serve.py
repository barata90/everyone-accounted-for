"""A small server that behaves like the host: the same short addresses and the same security headers as in site/vercel.json.

python -m tests.serve 8123
"""

import functools
import http.server
import json
import os
import sys

from people.paths import SITE

HOST = json.loads((SITE.parent / "vercel.json").read_text())
POLICY = next(h["value"] for block in HOST["headers"] for h in block["headers"] if h["key"] == "Content-Security-Policy")
REWRITES = {r["source"]: r["destination"] for r in HOST["rewrites"]}
KINDS = {".wasm": "application/wasm", ".js": "text/javascript", ".woff2": "font/woff2", ".json": "application/json", ".parquet": "application/octet-stream", ".webp": "image/webp"}


class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, **KINDS}

    def translate_path(self, path):
        plain = path.split("?")[0].split("#")[0]
        file = super().translate_path(REWRITES.get(plain, path))
        for other in (os.path.join(file, "index.html"), f"{file}.html"):
            if not os.path.isfile(file) and os.path.isfile(other):
                return other
        return file

    def end_headers(self):
        self.send_header("Content-Security-Policy", POLICY)
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def send_error(self, code, message=None, explain=None):
        """A wrong address gets the page 404, as on the host."""
        page = SITE / "404.html"
        if code != 404 or not page.exists():
            return super().send_error(code, message, explain)
        body = page.read_bytes()
        self.send_response(404)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


class Server(http.server.ThreadingHTTPServer):
    def handle_error(self, request, client_address):
        pass  # a page that is closed while a file is on its way is not a mistake


def server(port=0):
    return Server(("127.0.0.1", port), functools.partial(Handler, directory=str(SITE)))


if __name__ == "__main__":
    server(int(sys.argv[1]) if len(sys.argv) > 1 else 8123).serve_forever()
