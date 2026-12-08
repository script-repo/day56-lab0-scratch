import os,sqlite3,tempfile,unittest
from unittest.mock import patch
from app.board import dbopen,plan,submit,advance,decide,snapshot
class Board(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
  self.env=patch.dict(os.environ,{"DB_PATH":self.tmp.name+"/db"});self.env.start();self.addCleanup(self.env.stop)
 def submit(self,text="brief count and draft a note"):
  with dbopen() as db:return submit(db,text)
 def settle(self,r):
  for _ in range(10):
   with dbopen() as db:
    if not advance(db,r):break
 def test_plan(self):
  self.assertEqual(plan("brief count and draft a note"),["research","analyse","draft","review"])
  self.assertEqual(plan("draft note",lambda _:["research"]),["research","draft","review"])
  self.assertEqual(plan("unsupported"),[])
 def test_approval(self):
  r=self.submit()
  self.settle(r)
  with dbopen() as db:
   s=snapshot(db);self.assertFalse(s["outbox"]);self.assertEqual(s["report"]["Needs approval"],1)
   t=next(t["id"] for t in s["tasks"] if t["role"]=="draft")
   with self.assertRaises(ValueError):decide(db,t,"approve","Drafter")
   decide(db,t,"approve","Browser reviewer")
   self.assertEqual(len(snapshot(db)["outbox"]),1)
 def test_reject_and_append_only(self):
  r=self.submit("draft note");self.settle(r)
  with dbopen() as db:
   t=next(t["id"] for t in snapshot(db)["tasks"] if t["role"]=="draft");decide(db,t,"reject","Browser reviewer")
   self.assertFalse(snapshot(db)["outbox"]);self.assertEqual(snapshot(db)["report"]["Blocked"],1)
   for statement in ["DELETE FROM audit","UPDATE audit SET actor='test'"]:
    with self.assertRaises(sqlite3.IntegrityError):db.execute(statement)
 def test_budgets(self):
  for kwargs in [{"steps":0},{"seconds":0},{"depth":0},{"chars":1}]:
   r=self.submit()
   for _ in range(10):
    with dbopen() as db:
     if not advance(db,r,**kwargs):break
   with dbopen() as db:
    self.assertTrue(any(x["run"]==r and x["action"]=="budget_stop" for x in snapshot(db)["audit"]))
    self.assertFalse(snapshot(db)["outbox"])
