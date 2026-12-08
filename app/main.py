from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HEADING = "Toronto Agentic AI Workshop | December 9"

def page():
    return "<!doctype html><title>Day 56 scratch</title><h1>" + escape(HEADING) + "</h1>"

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = (("ok" if self.path == "/health" else page())).encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/plain" if self.path == "/health" else "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(body)

if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
