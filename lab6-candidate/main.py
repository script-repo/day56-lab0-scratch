import os, json
from app.inference import classify, mask
from app.letter import draft_for, valid_draft
from pathlib import Path
from fastapi import FastAPI, Form, HTTPException
from fastapi.responses import HTMLResponse, PlainTextResponse, RedirectResponse
from jinja2 import Environment, FileSystemLoader, select_autoescape
import uvicorn
from app.store import db
from datetime import date, datetime, timezone, timedelta
from app.deadline import deadline_for, days_remaining, local_today

TEAM = "__GRP__"
GREETING = "Hello from Day 56"
app = FastAPI()
templates = Environment(loader=FileSystemLoader(Path(__file__).parent / "templates"), autoescape=select_autoescape())

def render(**context):
    number = os.getenv("APP_BUILD_NUMBER", "").strip()
    attempt = os.getenv("APP_BUILD_ATTEMPT", "1").strip()
    build = f"{number}.{attempt}" if number and attempt.isdigit() and int(attempt)>1 else number
    return HTMLResponse(templates.get_template("page.html").render(
        greeting=GREETING, team=TEAM, version=os.getenv("APP_VERSION") or "local",
        env=os.getenv("APP_ENV","local"), build=f"Build {build}" if build else "Local build", **context),
        headers={"Cache-Control":"no-store"})

@app.get("/health")
def health():
    return PlainTextResponse("ok")

@app.get("/")
@app.get("/index.html")
def home():
    return render(form_enabled=True,queue=queue_records())

def queue_records():
    with db() as conn:
        rows=[dict(x) for x in conn.execute("SELECT * FROM complaints ORDER BY received_date ASC,id ASC")]
    for row in rows:
        row["remaining"]=days_remaining(date.fromisoformat(row["received_date"]),local_today())
    return rows

@app.get("/api/complaints")
def api_queue():
    return [{**r,"text":mask(r["text"]),"draft":mask(r["draft"] or "")} for r in queue_records()]

@app.post("/complaints")
def create(text: str=Form(), received_date: date=Form(), channel: str=Form()):
    if received_date > local_today():
        response=render(form_enabled=True,error="Received date cannot be in the future.")
        response.status_code=422
        return response
    with db() as conn:
        cid=conn.execute("INSERT INTO complaints(text,received_date,channel) VALUES(?,?,?)",(text,received_date.isoformat(),channel)).lastrowid
    draft=draft_for({"text":text,"received_date":received_date.isoformat()})
    classification=classify(text)
    with db() as conn: conn.execute("UPDATE complaints SET classification=?, draft=? WHERE id=?",(json.dumps(classification),draft,cid))
    return RedirectResponse(f"/complaints/{cid}",status_code=303)

@app.get("/complaints/{cid}")
def detail(cid:int):
    with db() as conn:
        record=conn.execute("SELECT * FROM complaints WHERE id=?",(cid,)).fetchone()
    if not record: raise HTTPException(404)
    with db() as conn: audit=[dict(x) for x in conn.execute("SELECT * FROM audit WHERE complaint_id=? ORDER BY id",(cid,))]
    received=date.fromisoformat(record["received_date"])
    classification=json.loads(record["classification"] or "{}")
    similar=0
    if not classification.get("pending") and classification.get("product") and classification.get("issue_type"):
        with db() as conn:
            recent=conn.execute("SELECT classification FROM complaints WHERE received_date BETWEEN ? AND ?",((received-timedelta(days=30)).isoformat(),received.isoformat())).fetchall()
        for row in recent:
            other=json.loads(row["classification"] or "{}")
            if not other.get("pending") and all(other.get(k)==classification[k] for k in ("product","issue_type")):
                similar+=1
    return render(similar=similar, record=dict(record), deadline=deadline_for(received), remaining=days_remaining(received,local_today()), classification=json.loads(record["classification"] or "{}"),draft=record["draft"],needs_edit=not valid_draft(record["draft"] or "",received),decisions_enabled=True,audit=audit)

@app.post("/complaints/{cid}/retry")
def retry(cid:int):
    with db() as conn: record=conn.execute("SELECT text FROM complaints WHERE id=?",(cid,)).fetchone()
    if not record: raise HTTPException(404)
    with db() as conn: conn.execute("UPDATE complaints SET classification=? WHERE id=?",(json.dumps(classify(record["text"])),cid))
    return RedirectResponse(f"/complaints/{cid}",status_code=303)

@app.post("/complaints/{cid}/decision")
def decision(cid:int, actor:str=Form(), action:str=Form(), edited:str=Form("")):
    if action not in ("approve","edit","reject") or not actor.strip(): raise HTTPException(400)
    with db() as conn:
        record=conn.execute("SELECT * FROM complaints WHERE id=?",(cid,)).fetchone()
        if not record: raise HTTPException(404)
        before=record["draft"] or ""
        after=edited if action=="edit" else before
        if action=="approve" and not valid_draft(before,date.fromisoformat(record["received_date"])): raise HTTPException(400,"Draft needs edit")
        status={"approve":"approved","edit":"pending","reject":"rejected"}[action]
        conn.execute("UPDATE complaints SET draft=?, status=? WHERE id=?",(after,status,cid))
        conn.execute("INSERT INTO audit(complaint_id,actor,ts,action,before,after) VALUES(?,?,?,?,?,?)",(cid,actor.strip(),datetime.now(timezone.utc).isoformat(),action,before,after))
    return RedirectResponse(f"/complaints/{cid}",status_code=303)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT","8000")))
