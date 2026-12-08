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
        from app.router import open_db
        with open_db() as db:
            if self.path == "/health":
                return self.respond(200, '{"ok":true}', "application/json")
            if self.path != "/":
                return self.respond(404, "Not found")
            rows = db.execute("SELECT * FROM cases ORDER BY id DESC").fetchall()
            cards = ''.join(card(row) for row in rows) or "<p>No requests. Try a synthetic fixture.</p>"
        css = Path(__file__).with_name("style.css").read_text()
        self.respond(200, f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{esc(heading())}</title>
<style>{css}</style></head><body><main><header><p>CONTACT CENTRE · SYNTHETIC DEMO</p>
<h1>{esc(heading())}</h1><p>Suggested routing only. Never enter real resident information.</p></header>
<section aria-labelledby="intake"><h2 id="intake">New request</h2><form method="post" action="/requests">
<label for="message">Synthetic resident message</label>
<textarea id="message" name="message" maxlength="500" required></textarea>
<button>Draft &amp; route</button></form></section>
<section aria-labelledby="queue"><h2 id="queue">Review queue</h2>{cards}</section></main>{badge()}</body></html>""")

    def do_POST(self):
        from urllib.parse import parse_qs, urlsplit
        from app.router import open_db, add_case, decide
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if not 0 < n <= 4096:
                raise ValueError("Invalid form size")
            values = parse_qs(self.rfile.read(n).decode(), max_num_fields=4)
            path = urlsplit(self.path).path
            with open_db() as db:
                if path == "/requests":
                    add_case(db, values.get("message", [""])[0])
                elif path.startswith("/decisions/"):
                    decide(db, int(path.split("/")[-1]), values.get("action", [""])[0],
                           values.get("replacement", [""])[0])
                else:
                    return self.respond(404, "Not found")
        except (ValueError, UnicodeError):
            return self.respond(400, "Unable to process form")
        self.send_response(303)
        self.send_header("Location", "/")
        self.end_headers()


def esc(v):
    return html.escape(str(v))

def card(row):
    import json
    r = json.loads(row["route"])
    draft = (f'<dl><dt>Source</dt><dd>{esc(r["source"])}</dd><dt>Suggested reply</dt>'
             f'<dd dir="auto">{esc(r["reply"])}</dd><dt>English reply · machine-assisted</dt>'
             f'<dd>{esc(r["reply_en"])}</dd></dl>') if r["source"] else "<p>Human specialist required. No answer drafted.</p>"
    decision = (
        f'<form method="post" action="/decisions/{row["id"]}">'
        '<button name="action" value="approve">Approve internally</button> '
        '<button name="action" value="reject">Reject</button></form>'
        f'<form method="post" action="/decisions/{row["id"]}">'
        f'<label for="replacement-{row["id"]}">Source-grounded replacement</label>'
        f'<select id="replacement-{row["id"]}" name="replacement"><option>{esc(r["reply"])}</option>'
        f'<option>{esc(r["alternate"])}</option></select> '
        '<button name="action" value="edit">Save edit for review</button></form>'
    ) if r["source"] and row["status"] == "pending" else ""
    return (f'<article><h3>Request {row["id"]} <span>{esc(row["status"])}</span></h3>'
            f'<p>{esc(r["language"])} · {esc(r["topic"])} · {esc(r["department"])} · {esc(r["urgency"])}</p>'
            f'<p>Demo asset: {esc(r["asset"] or "none")}</p>'
            f'<p dir="auto">{esc(row["message"])}</p>'
            f'<p>English message · machine-assisted: {esc(r["message_en"])}</p>{draft}{decision}</article>')


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
