import html,json,os,secrets
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs
from app.router import dbopen,submit,decide
ROOT=Path(__file__).resolve().parent
TOKEN=secrets.token_urlsafe(32)
def heading():return (ROOT/"heading.txt").read_text().strip()
def badge():
 n,a=os.getenv("APP_BUILD_NUMBER"),os.getenv("APP_BUILD_ATTEMPT","1")
 label=f"Build {n}"+(f".{a}" if a!="1" else "") if n else "Local build"
 return f'<footer class="build-badge" title="Image tag: {html.escape(os.getenv("APP_VERSION","local"))}"><code>{html.escape(label)}</code></footer>'
def record(r):
 i=r["id"]
 controls=""
 if r["state"]=="pending":
  controls=(f'<form method="post" action="/review/{i}"><input type="hidden" name="token" value="{TOKEN}">'
            f'<label for="route-{i}">Optional replacement route</label><select name="route" id="route-{i}"><option value="rooms">Rooms</option><option value="equipment">Equipment</option></select>'
            '<button name="action" value="edit">Save changed route</button> <button name="action" value="approve">Approve internally</button> <button name="action" value="reject">Reject</button></form>')
 return (f'<article><h3>Request {i} · {html.escape(r["state"])}</h3><p>{html.escape(r["msg"])}</p>'
         f'<p>Route: {html.escape(r["label"])} · {html.escape(r["policy"] or "Send to manual review")}</p>{controls}</article>')
class Handler(BaseHTTPRequestHandler):
 def reply(self,code,value,mime="application/json",cookie=False):
  data=(json.dumps(value,ensure_ascii=False) if mime=="application/json" else value).encode()
  self.send_response(code);self.send_header("Content-Type",mime+"; charset=utf-8");self.send_header("Cache-Control","no-store")
  self.send_header("X-Content-Type-Options","nosniff");self.send_header("Content-Length",str(len(data)))
  if cookie:self.send_header("Set-Cookie",f"byo_demo={TOKEN}; HttpOnly; SameSite=Strict; Path=/")
  self.end_headers();self.wfile.write(data)
 def do_GET(self):
  if self.path=="/health":return self.reply(200,{"ok":True})
  if self.path=="/style.css":return self.reply(200,(ROOT/"style.css").read_text(),"text/css")
  if self.path not in ("/","/state"):return self.reply(404,{"error":"Not found"})
  with dbopen() as db:
   rows=db.execute("SELECT * FROM requests ORDER BY id DESC").fetchall()
   trace=db.execute("SELECT * FROM audit ORDER BY id DESC").fetchall()
  if self.path=="/state":return self.reply(200,{"requests":[dict(x) for x in rows],"audit":[dict(x) for x in trace]})
  cards="".join(record(r) for r in rows) or "<p>No requests yet.</p>"
  checks="".join(f'<li>Request {x["request"]} · {html.escape(x["action"])} · {html.escape(x["result"])}</li>' for x in trace[:12])
  page=f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(heading())}</title><link rel="stylesheet" href="/style.css"></head><body><main>
<header><p>ILLUSTRATIVE BYO REHEARSAL · SYNTHETIC</p><h1>{html.escape(heading())}</h1><p>No bookings are made. This sample is not the attendee's mission.</p></header>
<section><h2>New sample request</h2><form method="post" action="/requests"><input type="hidden" name="token" value="{TOKEN}">
<label for="request">Synthetic request</label><textarea name="request" id="request" maxlength="320" required></textarea><button>Suggest route</button></form></section>
<section><h2>Review desk</h2>{cards}</section><section><h2>Decision audit</h2><ol>{checks}</ol></section></main>{badge()}</body></html>'''
  return self.reply(200,page,"text/html",True)
 def do_POST(self):
  try:
   n=int(self.headers.get("Content-Length","0"))
   if not 0<n<=4096:raise ValueError()
   args={k:v[0] for k,v in parse_qs(self.rfile.read(n).decode(),max_num_fields=5).items()}
   cookie=SimpleCookie(self.headers.get("Cookie",""))
   if "byo_demo" not in cookie or not secrets.compare_digest(cookie["byo_demo"].value,TOKEN) or not secrets.compare_digest(args.get("token",""),TOKEN):
    return self.reply(403,{"error":"Use the workshop browser"})
   with dbopen() as db:
    if self.path=="/requests":
     planner=None
     if os.getenv("BYO_SAMPLE_MODE","fixture")=="nai":
      from app.model import classify
      planner=classify
     if os.getenv("BYO_REHEARSAL_HOLD_ALL")=="1":
      planner=lambda _: "hold"
     submit(db,args["request"],planner)
    elif self.path.startswith("/review/"):
     decide(db,int(self.path.split("/")[-1]),args["action"],args.get("route",""))
    else:return self.reply(404,{"error":"Not found"})
  except (ValueError,KeyError,UnicodeError):return self.reply(400,{"error":"Unavailable decision"})
  self.send_response(303);self.send_header("Location","/");self.end_headers()
if __name__=="__main__":ThreadingHTTPServer(("0.0.0.0",8000),Handler).serve_forever()
