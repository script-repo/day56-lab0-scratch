"""Vegetation Triage - Lab 0 hello app (standard library only).

Lab 2 replaces this with the FastAPI app. Keep the contract:
  * `python -m app.main` starts the server on 0.0.0.0:8000
  * GET /health returns 200 "ok"
"""
import html
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

TEAM = "__GRP__"
GREETING = "Hello from Vegetation Triage"  # Lab 0 smoke test: change only this heading.


def page() -> str:
    env = html.escape(os.getenv("APP_ENV", "local"))
    version = html.escape(os.getenv("APP_VERSION") or "local")
    number = os.getenv("APP_BUILD_NUMBER", "").strip()
    attempt = os.getenv("APP_BUILD_ATTEMPT", "1").strip()
    build = f"{number}.{attempt}" if number and attempt.isdigit() and int(attempt) > 1 else number
    build_label = f"Build {html.escape(build)}" if build else "Local build"
    return (
        "<!doctype html><html lang='en'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width, initial-scale=1'>"
        "<title>Vegetation Triage</title><style>"
        "body{font-family:system-ui,sans-serif;margin:clamp(1rem,5vw,3rem);padding-bottom:7rem}"
        ".build-badge{position:fixed;left:max(1rem,env(safe-area-inset-left));"
        "bottom:max(1rem,env(safe-area-inset-bottom));z-index:10;box-sizing:border-box;"
        "max-width:calc(100vw - 2rem);padding:.65rem .85rem;border:1px solid #bfb0ea;"
        "border-radius:.65rem;background:#21163a;color:#fff;line-height:1.35;"
        "box-shadow:0 3px 14px #21163a30;font-size:.8rem;overflow-wrap:anywhere}"
        ".build-badge code{font-size:.83rem;color:#f0e6ff}"
        "</style></head><body>"
        f"<h1>{html.escape(GREETING)}</h1>"
        f"<p>Team: <b>{html.escape(TEAM)}</b></p>"
        "<p><i>Fictional workshop app. Synthetic data only.</i></p>"
        f"<footer class='build-badge' aria-label='Running build' title='Image tag: {version}'>"
        f"<b>{env}</b> &middot; <code>{build_label}</code></footer>"
        "</body></html>"
    )


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802
        if self.path == "/health":
            body, ctype, code = b"ok", "text/plain", 200
        elif self.path in ("/", "/index.html"):
            body, ctype, code = page().encode(), "text/html; charset=utf-8", 200
        else:
            body, ctype, code = b"not found", "text/plain", 404
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        if ctype.startswith("text/html"):
            self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        print("%s %s" % (self.address_string(), fmt % args), flush=True)


def serve(port: int = 8000) -> ThreadingHTTPServer:
    return ThreadingHTTPServer(("0.0.0.0", port), Handler)


if __name__ == "__main__":
    port = int(os.getenv("PORT", "8000"))
    print(f"Vegetation Triage ({TEAM}) listening on :{port}", flush=True)
    serve(port).serve_forever()
