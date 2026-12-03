"""Minimal local Web chat UI for Ollama (standard library only).

Start:
    python scripts/web_chat_server.py
Then open http://127.0.0.1:7860 in a browser.
It proxies /api/chat and /api/tags to the Ollama service on 127.0.0.1:11434.
"""
import http.server
import json
import os
import urllib.request

OLLAMA = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")
PORT = int(os.environ.get("WEB_CHAT_PORT", "7860"))
WEB_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=WEB_DIR, **kwargs)

    def log_message(self, fmt, *args):
        print("[web-chat] " + fmt % args, flush=True)

    def do_GET(self):
        if self.path.startswith("/api/tags"):
            self.proxy("GET", "/api/tags")
            return
        super().do_GET()

    def do_POST(self):
        if self.path.startswith("/api/chat"):
            length = int(self.headers.get("Content-Length", "0"))
            body = self.rfile.read(length)
            self.proxy("POST", "/api/chat", body)
            return
        self.send_error(404)

    def proxy(self, method, path, body=None):
        try:
            req = urllib.request.Request(
                OLLAMA + path,
                data=body,
                method=method,
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=600) as upstream:
                self.send_response(upstream.status)
                self.send_header("Content-Type", upstream.headers.get("Content-Type", "application/json"))
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()
                while True:
                    chunk = upstream.read(4096)
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    self.wfile.flush()
        except Exception as exc:
            payload = json.dumps({"error": str(exc)}, ensure_ascii=False).encode()
            self.send_response(502)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(payload)


if __name__ == "__main__":
    print("Web chat UI: http://127.0.0.1:%d  ->  Ollama %s" % (PORT, OLLAMA), flush=True)
    http.server.ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
