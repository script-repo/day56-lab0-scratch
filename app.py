"""Starter build for Lab 0; copy the checkpoint after building the functional MVP."""
import html
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

def badge():
    number = os.getenv("APP_BUILD_NUMBER")
    attempt = os.getenv("APP_BUILD_ATTEMPT", "1")
    label = f"Build {number}" + (f".{attempt}" if attempt != "1" else "") if number else "Local build"
    tag = os.getenv("APP_VERSION", "local")
    return f'<footer class="build-badge" title="Image tag: {html.escape(tag)}"><code>{html.escape(label)}</code></footer>'

def heading():
    return Path(__file__).with_name("heading.txt").read_text().strip()

class Handler(BaseHTTPRequestHandler):
    def respond(self, code, body, kind="text/html; charset=utf-8"):
        payload = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        if self.path == "/health":
            return self.respond(200, '{"ok":true}', "application/json")
        if self.path != "/":
            return self.respond(404, "Not found")
        self.respond(200, f'<!doctype html><html lang="en"><meta charset="utf-8"><title>Bring Your Own Mission</title><h1>{html.escape(heading())}</h1>{badge()}</html>')

if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
