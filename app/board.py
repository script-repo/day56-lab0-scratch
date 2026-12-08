import json,os,re,sqlite3,time
from pathlib import Path
from contextlib import closing,contextmanager
DATA=json.loads((Path(__file__).resolve().parents[1]/"data/brief.json").read_text())
ROLES={"research":"Researcher","analyse":"Analyst","draft":"Drafter","review":"Reviewer","hold":"Chief of Staff"}
WORDS={"research":"research brief evidence summary source", "analyse":"analyse analyze count tally metrics totals", "draft":"draft email note update send notify"}
STATES=("Queued","In progress","Needs approval","Done","Blocked")

def scrub(text):
    text=re.sub(r"(?i)\b[\w.+-]+@[\w.-]+\.\w+\b","[email redacted]",text)
    return re.sub(r"(?<!\w)\+?\d(?:[ ().-]*\d){6,14}(?!\w)","[number redacted]",text)

def plan(text, planner=None):
    words=set(re.findall(r"[a-z]+",text.lower()))
    local=[k for k,v in WORDS.items() if words.intersection(v.split())]
    choice=local if planner is None else planner(scrub(text))
    if not isinstance(choice,list) or len(choice)>3 or any(not isinstance(k,str) or k not in WORDS for k in choice):
        raise ValueError("Invalid specialist list")
    selected=[k for k in WORDS if k in choice or k=="draft" and k in local]
    return selected+(["review"] if selected else [])

@contextmanager
def dbopen():
    with closing(sqlite3.connect(os.getenv("DB_PATH","swarm.db"),timeout=5)) as db:
        db.row_factory=sqlite3.Row
        db.executescript("""
CREATE TABLE IF NOT EXISTS runs(id INTEGER PRIMARY KEY, request TEXT, created REAL, steps INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY, run INTEGER, role TEXT, state TEXT, source TEXT DEFAULT '', output TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS outbox(task INTEGER PRIMARY KEY, run INTEGER, text TEXT);
CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, run INTEGER, task INTEGER, actor TEXT, action TEXT, result TEXT, at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TRIGGER IF NOT EXISTS audit_no_update BEFORE UPDATE ON audit BEGIN SELECT RAISE(ABORT,'Append only'); END;
CREATE TRIGGER IF NOT EXISTS audit_no_delete BEFORE DELETE ON audit BEGIN SELECT RAISE(ABORT,'Append only'); END;
""")
        with db: yield db

def log(db,run,task,actor,action,result):
    db.execute("INSERT INTO audit(run,task,actor,action,result) VALUES(?,?,?,?,?)",(run,task,actor,action,result))

def submit(db,request,planner=None):
    if not 0<len(request.strip())<=400: raise ValueError("Invalid intake")
    request=scrub(request.strip())
    try: choices=plan(request,planner)
    except (ValueError,TypeError,KeyError,IndexError,OSError): choices=[]
    db.execute("BEGIN IMMEDIATE")
    if db.execute("SELECT COUNT(*) FROM runs").fetchone()[0]>=40: raise ValueError("Demo board full")
    r=db.execute("INSERT INTO runs(request,created) VALUES(?,?)",(request,time.time())).lastrowid
    log(db,r,None,"Browser reviewer","request","Synthetic intake recorded")
    for role in choices or ["hold"]:
        state="Queued" if choices else "Blocked"
        tid=db.execute("INSERT INTO tasks(run,role,state) VALUES(?,?,?)",(r,role,state)).lastrowid
        log(db,r,tid,"Chief of Staff","delegate" if choices else "hold",role)
    return r

def advance(db,r,*,steps=10,seconds=120,depth=1,chars=400):
    db.execute("BEGIN IMMEDIATE")
    run=db.execute("SELECT * FROM runs WHERE id=?",(r,)).fetchone()
    if not run: raise ValueError("Missing run")
    active=db.execute("SELECT * FROM tasks WHERE run=? AND state IN ('Queued','In progress') ORDER BY id",(r,)).fetchall()
    if not active: return False
    if run["steps"]>=steps or time.time()-run["created"]>seconds or depth<1:
        held=db.execute("SELECT id FROM tasks WHERE run=? AND state='Needs approval'",(r,)).fetchall()
        for x in [*active,*held]:
            db.execute("UPDATE tasks SET state='Blocked' WHERE id=?",(x["id"],))
            log(db,r,x["id"],"Policy","budget_stop","step/time/depth")
        return False
    x=active[0]; i,role=x["id"],x["role"]
    db.execute("UPDATE runs SET steps=steps+1 WHERE id=?",(r,))
    if x["state"]=="Queued":
        db.execute("UPDATE tasks SET state='In progress' WHERE id=?",(i,))
        log(db,r,i,ROLES[role],"start","local allow-listed operation")
        return True
    source,output=DATA[role]
    if len(output)>chars:
        db.execute("UPDATE tasks SET state='Blocked' WHERE id=?",(i,))
        log(db,r,i,"Policy","budget_stop","output size")
        if role=="review":
            for a in db.execute("SELECT id FROM tasks WHERE run=? AND role='draft' AND state='Needs approval'",(r,)):
                db.execute("UPDATE tasks SET state='Blocked' WHERE id=?",(a["id"],))
                log(db,r,a["id"],"Policy","hold","Review blocked")
        return True
    state="Needs approval" if role=="draft" else "Done"
    db.execute("UPDATE tasks SET state=?,source=?,output=? WHERE id=?",(state,source,output,i))
    log(db,r,i,ROLES[role],"local_tool",source)
    log(db,r,i,ROLES[role],"finish",state)
    return True

def decide(db,i,decision,actor):
    if actor!="Browser reviewer" or decision not in {"approve","reject"}: raise ValueError("Approval not available")
    db.execute("BEGIN IMMEDIATE")
    x=db.execute("SELECT * FROM tasks WHERE id=? AND role='draft' AND state='Needs approval'",(i,)).fetchone()
    if not x or not db.execute("SELECT 1 FROM tasks WHERE run=? AND role='review' AND state='Done'",(x["run"],)).fetchone():
        raise ValueError("No reviewed draft")
    ok=decision=="approve"
    state="Done" if ok else "Blocked"
    db.execute("UPDATE tasks SET state=? WHERE id=?",(state,i))
    if ok: db.execute("INSERT INTO outbox VALUES(?,?,?)",(i,x["run"],x["output"]))
    log(db,x["run"],i,actor,decision,"Mock outbox only" if ok else "Manual rework required")

def snapshot(db):
    tasks=[dict(r)|{"specialist":ROLES[r["role"]]} for r in db.execute("SELECT * FROM tasks ORDER BY id")]
    return {"tasks":tasks,"report":{s:sum(t["state"]==s for t in tasks) for s in STATES},
            "outbox":[dict(r) for r in db.execute("SELECT * FROM outbox ORDER BY task")],
            "audit":[dict(r) for r in db.execute("SELECT * FROM audit ORDER BY id")]}
