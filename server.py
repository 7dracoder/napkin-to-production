"""Local server, bound to 127.0.0.1. Run: ./run.sh"""
import json, os, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import core

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = int(os.environ.get("PORT", "8787"))
MAX = 8 * 1024 * 1024
GALLERY = []  # in-memory in offline mode; DynamoDB in AWS mode


class H(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json"):
        b = body if isinstance(body, bytes) else body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(b)))
        self.send_header("X-Content-Type-Options", "nosniff")
        if ctype.startswith("text/html") and self.path.startswith("/sites/"):
            self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; img-src data:")
        self.end_headers(); self.wfile.write(b)

    def do_GET(self):
        p = self.path.split("?")[0]
        if p == "/":
            return self._send(200, open(f"{HERE}/static/index.html", "rb").read(), "text/html; charset=utf-8")
        if p == "/napkin-sample.svg":
            return self._send(200, open(f"{HERE}/static/napkin-sample.svg", "rb").read(), "image/svg+xml")
        if p == "/api/status":
            live = core.aws_ok()
            return self._send(200, json.dumps({"mode": "aws" if live else "offline", "model": core.MODEL_ID}))
        if p == "/api/gallery":
            return self._send(200, json.dumps(GALLERY[-12:][::-1]))
        if p == "/api/qr":
            from urllib.parse import parse_qs, urlparse
            u = parse_qs(urlparse(self.path).query).get("u", [""])[0]
            return self._send(200, core.qr_svg(u), "image/svg+xml")
        if p.startswith("/sites/") and p.endswith(".html") and "/" not in p[7:] and ".." not in p:
            f = f"{HERE}/{p[1:]}"
            if os.path.exists(f): return self._send(200, open(f, "rb").read(), "text/html; charset=utf-8")
        self._send(404, '{"error":"not found"}')

    def do_POST(self):
        if self.path != "/api/napkin": return self._send(404, '{"error":"not found"}')
        ct = self.headers.get("Content-Type", "")
        n = int(self.headers.get("Content-Length", 0))
        if ct not in ("image/png", "image/jpeg", "image/webp", "image/gif") or not 0 < n <= MAX:
            return self._send(400, '{"error":"send a png/jpeg/webp/gif image up to 8MB as the raw body"}')
        try:
            r = core.run(self.rfile.read(n), ct, base_url=f"http://{self.headers.get('Host')}")
            GALLERY.append({"id": r["id"], "url": r["url"], "mode": r["mode"]})
            self._send(200, json.dumps(r))
        except Exception as e:
            self._send(502, json.dumps({"error": f"{type(e).__name__}: {e}"[:300]}))

    def log_message(self, *a): pass


if __name__ == "__main__":
    print(f"Napkin to Production on http://127.0.0.1:{PORT}  (mode: {'AWS' if core.aws_ok() else 'OFFLINE demo'})")
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
