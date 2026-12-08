import html,json,os,secrets
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs
from app.board import dbopen,submit,advance,decide,snapshot
ROOT=Path(__file__).resolve().parent
TOKEN=secrets.token_urlsafe(32)
def heading():return (ROOT/"heading.txt").read_text().strip()
def badge():
    n,a=os.getenv("APP_BUILD_NUMBER"),os.getenv("APP_BUILD_ATTEMPT","1")
    label=f"Build {n}"+(f".{a}" if a!="1" else "") if n else "Local build"
    return f'<footer class="build-badge" title="Image tag: {html.escape(os.getenv("APP_VERSION","local"))}"><code>{html.escape(label)}</code></footer>'
class Handler(BaseHTTPRequestHandler):
    def reply(self,code,value,mime="application/json",cookie=False):
        raw=(json.dumps(value,ensure_ascii=False) if mime=="application/json" else value).encode()
        self.send_response(code)
        self.send_header("Content-Type",mime+"; charset=utf-8")
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Content-Length",str(len(raw)))
        if cookie:self.send_header("Set-Cookie",f"swarm_demo={TOKEN}; HttpOnly; SameSite=Strict; Path=/")
        self.end_headers();self.wfile.write(raw)
    def do_GET(self):
        if self.path=="/health":return self.reply(200,{"ok":True})
        if self.path=="/":
            p=(ROOT/"page.html").read_text().replace("{{HEADING}}",html.escape(heading())).replace("{{TOKEN}}",TOKEN).replace("{{BADGE}}",badge())
            return self.reply(200,p,"text/html",True)
        if self.path in ("/style.css","/board.js"):
            return self.reply(200,(ROOT/self.path[1:]).read_text(),"text/css" if self.path.endswith("css") else "text/javascript")
        if self.path=="/state":
            with dbopen() as db:return self.reply(200,snapshot(db))
        self.reply(404,{"error":"Not found"})
    def do_POST(self):
        try:
            n=int(self.headers.get("Content-Length","0"))
            if not 0<n<=4096:raise ValueError()
            form={k:v[0] for k,v in parse_qs(self.rfile.read(n).decode(),max_num_fields=5).items()}
            cookie=SimpleCookie(self.headers.get("Cookie",""))
            if "swarm_demo" not in cookie or not secrets.compare_digest(cookie["swarm_demo"].value,TOKEN) or not secrets.compare_digest(form.get("token",""),TOKEN):
                return self.reply(403,{"error":"Workshop browser required"})
            with dbopen() as db:
                if self.path=="/requests":
                    planner=None
                    if os.getenv("SWARM_MODE","fixture")=="nai":
                        from app.model import plan_remote
                        planner=plan_remote
                    return self.reply(201,{"run":submit(db,form["request"],planner)})
                if self.path=="/advance":
                    return self.reply(200,{"advanced":advance(db,int(form["run"]))})
                if self.path=="/decision":
                    decide(db,int(form["task"]),form["decision"],"Browser reviewer");return self.reply(200,{"ok":True})
        except (ValueError,KeyError,UnicodeError):return self.reply(400,{"error":"Invalid or unavailable decision"})
        self.reply(404,{"error":"Not found"})
if __name__=="__main__":ThreadingHTTPServer(("0.0.0.0",8000),Handler).serve_forever()
