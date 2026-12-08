import argparse,json,re
from http.cookiejar import CookieJar
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import HTTPCookieProcessor,build_opener
p=argparse.ArgumentParser();p.add_argument("url");p.add_argument("--held",action="store_true");a=p.parse_args()
base=a.url.rstrip("/")
http=build_opener(HTTPCookieProcessor(CookieJar()))
def get(path):return http.open(base+path,timeout=8).read().decode()
page=get("/")
token=re.search(r'name="token" value="([^"]+)"',page).group(1)
def post(path,**args):
 return http.open(base+path,data=urlencode(args|{"token":token}).encode(),timeout=8).read().decode()
post("/requests",request="Need a projector for the synthetic workshop")
row=json.loads(get("/state"))["requests"][0]
target="/review/"+str(row["id"])
if a.held:
 assert row["state"]=="held" and row["label"]=="hold"
 try:post(target,action="approve")
 except HTTPError as e:assert e.code==400
 else:raise AssertionError("Unexpected approval")
 assert row["policy"]==""
 print("QA NO-GO: known equipment request incorrectly held; approval denied.")
else:
 assert row["state"]=="pending" and row["label"]=="equipment" and row["policy"]=="DEMO-EQUIP-01"
 post(target,action="edit",route="rooms")
 row=json.loads(get("/state"))["requests"][0]
 assert row["state"]=="pending" and row["label"]=="rooms"
 post(target,action="approve")
 d=json.loads(get("/state"))
 assert d["requests"][0]["state"]=="approved internally"
 assert [x["action"] for x in d["audit"] if x["request"]==row["id"]]==["approve","edit","classify"]
 post("/requests",request="Need a room and a projector")
 assert json.loads(get("/state"))["requests"][0]["state"]=="held"
 print("Equipment source, edit/approve audit, mixed request held; never booked or sent.")
