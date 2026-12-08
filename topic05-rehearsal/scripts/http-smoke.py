"""Exercise a synthetic workflow in a disposable deployed instance."""
import argparse,json,re
from http.cookiejar import CookieJar
from urllib.parse import urlencode
from urllib.request import build_opener, HTTPCookieProcessor

a=argparse.ArgumentParser()
a.add_argument("url")
a.add_argument("--held",action="store_true")
args=a.parse_args()
url=args.url.rstrip("/")
http=build_opener(HTTPCookieProcessor(CookieJar()))
with http.open(url) as r:
    page=r.read().decode()
token=re.search(r'name="demo-review" content="([^"]+)"',page).group(1)
def post(path,**data):
    with http.open(url+path,data=urlencode(data|{"token":token}).encode(),timeout=8) as r:return json.load(r)
def state():
    with http.open(url+"/state",timeout=8) as r:return json.load(r)
before=len(state()["outbox"])
run=post("/requests",request="Brief the fictional drill, count tasks and draft a note")["run"]
for _ in range(12):
    if not post("/advance",run=run)["advanced"]:break
s=state()
tasks=[t for t in s["tasks"] if t["run"]==run]
assert len(s["outbox"])==before
assert {t["role"] for t in tasks}=={"research","analyse","draft","review"}
draft=next(t for t in tasks if t["role"]=="draft")
review=next(t for t in tasks if t["role"]=="review")
if args.held:
    from urllib.error import HTTPError
    assert draft["state"]=="Blocked" and review["state"]=="Blocked", tasks
    try:post("/decision",task=draft["id"],decision="approve")
    except HTTPError as e:assert e.code==400
    else:raise AssertionError("Unexpected approval")
    print("QA NO-GO: review and draft blocked, no outbox.")
else:
    assert draft["state"]=="Needs approval" and review["state"]=="Done",tasks
    assert all(t["source"].startswith("DEMO-") for t in tasks)
    post("/decision",task=draft["id"],decision="approve")
    s=state()
    assert len(s["outbox"])==before+1
    assert any(e["run"]==run and e["actor"]=="Browser reviewer" and e["action"]=="approve" for e in s["audit"])
    print("Verified four specialists, held draft, explicit browser-role approval, mock outbox only and audit.")
