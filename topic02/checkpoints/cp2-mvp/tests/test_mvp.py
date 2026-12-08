import tempfile, unittest, os
from pathlib import Path
from unittest.mock import patch
from app.main import connect,intake,ranked,export,decide,page,DRAFT

class MVP(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.env=patch.dict(os.environ,{"DB_PATH":str(Path(self.tmp.name)/"workshop.sqlite")})
        self.env.start()
        self.db=connect()
        self.raw=Path("data/patrol-notes.csv").read_text()
        with self.db:
            intake(self.db,self.raw,"mock")
    def tearDown(self):
        self.db.close()
        self.env.stop()
        self.tmp.cleanup()
    def test_intake_is_idempotent(self):
        with self.db:
            intake(self.db,self.raw,"mock")
        self.assertEqual(len(ranked(self.db)),20)
    def test_rank_and_reasons(self):
        rows=ranked(self.db)
        self.assertEqual(sum(r["urgency"]=="urgent" for r in rows[:5]),3)
        self.assertTrue(all(r["reason"] for r in rows))
    def test_filters(self):
        got=ranked(self.db,"danger tree","urgent")
        self.assertEqual(len(got),3)
    def test_override_and_durable_audit(self):
        bottom=ranked(self.db)[-1]
        with self.db:
            decide(self.db,bottom["id"],"override","Planner review only",2)
        other=connect()
        try:
            self.assertEqual(ranked(other)[1]["id"],bottom["id"])
            self.assertEqual(other.execute("SELECT reason FROM audit").fetchone()[0],"Planner review only")
        finally:
            other.close()
    def test_export_approval_and_reset(self):
        ident=ranked(self.db)[0]["id"]
        self.assertEqual(len(export(self.db).splitlines()),1)
        decide(self.db,ident,"approve","",0)
        self.assertIn(DRAFT,export(self.db))
        self.assertEqual(len(export(self.db).splitlines()),2)
        self.assertNotIn("synthetic observation",export(self.db))
        decide(self.db,ident,"override","Updated review",3)
        self.assertEqual(len(export(self.db).splitlines()),1)
    def test_malformed_batch_rolls_back(self):
        with self.assertRaises(ValueError),self.db:
            intake(self.db,"segment,note\nSYN-123,brush\nREAL-000,not allowed\n","mock")
        self.assertEqual(len(ranked(self.db)),20)
    def test_build_identity_visible(self):
        with patch.dict(os.environ,{"APP_VERSION":"main-123abcd-1796700000","APP_BUILD_NUMBER":"17","APP_BUILD_ATTEMPT":"2"}):
            body=page(self.db,{})
        self.assertIn("Build 17.2",body)
        self.assertIn("main-123abcd-1796700000",body)
    def test_planner_reason_escaped(self):
        ident=ranked(self.db)[0]["id"]
        decide(self.db,ident,"override","5 < 7 & 7 > 5",3)
        text=page(self.db,{})
        self.assertIn("5 &lt; 7 &amp; 7 &gt; 5",text)
