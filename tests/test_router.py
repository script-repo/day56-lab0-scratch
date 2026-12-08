import os,tempfile,unittest
from unittest.mock import patch
from app.router import route,dbopen,submit,decide
class Router(unittest.TestCase):
 def test_fixture_and_model_boundary(self):
  self.assertEqual(route("need a room"),"rooms")
  self.assertEqual(route("need projector"),"equipment")
  self.assertEqual(route("need a room and projector"),"hold")
  self.assertEqual(route("please order lunch"),"hold")
  self.assertEqual(route("need a room",lambda _: "equipment"),"hold")
  self.assertEqual(route("need a room",lambda _: "rooms"),"rooms")
 def test_review_and_audit(self):
  with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{"DB_PATH":d+"/test.db"}),dbopen() as db:
   a=submit(db,"Need projector; fake@example.invalid")
   b=submit(db,"need room and projector")
   with self.assertRaises(ValueError):decide(db,b,"approve")
   with self.assertRaises(ValueError):decide(db,a,"edit","forbidden")
   decide(db,a,"edit","rooms")
   self.assertEqual(db.execute("SELECT state,label,policy FROM requests WHERE id=?",(a,)).fetchone()[:],("pending","rooms","DEMO-ROOM-01"))
   decide(db,a,"approve")
   self.assertEqual(db.execute("SELECT state FROM requests WHERE id=?",(a,)).fetchone()[0],"approved internally")
   self.assertNotIn("fake@",db.execute("SELECT msg FROM requests WHERE id=?",(a,)).fetchone()[0])
