import os,re,sqlite3
from contextlib import closing,contextmanager
OPTIONS={"rooms":"DEMO-ROOM-01","equipment":"DEMO-EQUIP-01"}
PHRASES={"rooms":{"room","meeting","space","classroom"},"equipment":{"projector","microphone","screen","display","adapter","speaker","headset","hdmi","cable","webcam"}}

def clean(s):
 s=re.sub(r"(?i)\b[\w.+-]+@[\w.-]+\.\w+\b","[email redacted]",s)
 return re.sub(r"(?<!\w)\+?\d(?:[ ().-]*\d){6,14}(?!\w)","[number redacted]",s)

def route(s, planner=None):
 words=set(re.findall(r"[a-z]+",s.lower()))
 found=[k for k,terms in PHRASES.items() if terms & words]
 if len(found)!=1:return "hold"
 if planner is None:return found[0]
 try:
  label=planner(clean(s))
  return label if isinstance(label,str) and label==found[0] else "hold"
 except (TypeError,ValueError,IndexError,KeyError,OSError):
  return "hold"

@contextmanager
def dbopen():
 with closing(sqlite3.connect(os.getenv("DB_PATH","byo.db"))) as db:
  db.row_factory=sqlite3.Row
  db.executescript("""
CREATE TABLE IF NOT EXISTS requests(id INTEGER PRIMARY KEY,msg TEXT,label TEXT,policy TEXT,state TEXT);
CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY,request INTEGER,action TEXT,result TEXT,when_at TEXT DEFAULT CURRENT_TIMESTAMP);
""")
  with db:yield db

def submit(db,s,planner=None):
 s=clean(s.strip())
 if not 0<len(s)<=320:raise ValueError("Invalid synthetic input")
 k=route(s,planner); state="pending" if k in OPTIONS else "held"
 i=db.execute("INSERT INTO requests(msg,label,policy,state) VALUES (?,?,?,?)",(s,k,OPTIONS.get(k,""),state)).lastrowid
 db.execute("INSERT INTO audit(request,action,result) VALUES (?,?,?)",(i,"classify",k))
 return i

def decide(db,i,action,new_label=""):
 r=db.execute("SELECT * FROM requests WHERE id=?",(i,)).fetchone()
 if not r or r["state"]!="pending" or action not in ("approve","edit","reject"):
  raise ValueError("No eligible review")
 if action=="edit":
  if new_label not in OPTIONS:raise ValueError("Not an approved route")
  result="pending";k=new_label
 else:
  result="approved internally" if action=="approve" else "rejected";k=r["label"]
 changed=db.execute("UPDATE requests SET state=?,label=?,policy=? WHERE id=? AND state='pending' AND label=?",
                    (result,k,OPTIONS[k],i,r["label"])).rowcount
 if changed!=1: raise ValueError("Review stale")
 db.execute("INSERT INTO audit(request,action,result) VALUES (?,?,?)",(i,action,f"{result}:{k}"))
