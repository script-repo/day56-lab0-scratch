import os, unittest,tempfile
from pathlib import Path
from unittest.mock import patch
from app.main import connect,retrieve,select,cite,ingest,page,REFUSE

class Archive(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory()
  self.env=patch.dict(os.environ,{"DB_PATH":str(Path(self.tmp.name)/"archive.db"),"INFERENCE_MODE":"mock"})
  self.env.start()
  self.db=connect()
 def tearDown(self):
  self.db.close();self.env.stop();self.tmp.cleanup()
 def test_public_expected_passage_and_metadata(self):
  result=retrieve(self.db,"What does the unsolicited vendor proposal say?","public")
  self.assertEqual(result[0]["id"],"DOC-04")
  code,text=page(self.db,{"role":"public","q":"unsolicited vendor proposal"})
  self.assertEqual(code,200);self.assertIn("mock intake desk",text);self.assertIn("2026-12-01",text)
 def test_citation_exact_source(self):
  result=cite(self.db,"public","DOC-04","Procedure",1)
  self.assertEqual(result["version"],1)
  code,text=page(self.db,{"role":"public","id":result["id"],"section":result["section"],"version":"1"},"/source")
  self.assertEqual(code,200);self.assertIn(result["body"],text)
 def test_refusal_matches_unauthorized(self):
  for q in ("investigation panel","moon cheese"):
   code,text=page(self.db,{"role":"public","q":q});self.assertEqual(code,200)
   self.assertIn(REFUSE,text);self.assertNotIn("BLUE-CEDAR",text)
 def test_scope_filter_before_model_candidates(self):
  self.assertEqual(retrieve(self.db,"investigation panel","public"),[])
  self.assertEqual(retrieve(self.db,"investigation panel","manager"),[])
  self.assertEqual(retrieve(self.db,"investigation panel","custodian")[0]["id"],"DOC-29")
 def test_missing_or_unauthorized_source_same(self):
  a=page(self.db,{"id":"DOC-29","section":"Procedure","version":"1"},"/source")
  b=page(self.db,{"id":"DOC-99","section":"Procedure","version":"1"},"/source")
  self.assertEqual(a,b);self.assertEqual(a,(404,REFUSE))
 def test_content_owner_approval_and_role(self):
  item={"id":"NEW-001","title":"North training room","terms":"north training room","tag":"staff","body":"Fictional room uses the blue placard."}
  with self.assertRaises(ValueError):ingest(self.db,"custodian",item)
  item["confirmed"]="yes"
  with self.assertRaises(ValueError):ingest(self.db,"staff",item)
  ingest(self.db,"custodian",item)
  self.assertEqual(retrieve(self.db,"north training room","public"),[])
  self.assertEqual(retrieve(self.db,"north training room","staff")[0]["version"],1)
  item["body"]="Fictional room now uses the green placard."
  ingest(self.db,"custodian",item)
  self.assertEqual(retrieve(self.db,"north training room","staff")[0]["version"],2)
 def test_mock_answer_is_exact_candidate(self):
  candidates=retrieve(self.db,"unsolicited vendor proposal","public")
  self.assertEqual(select("proposal",candidates,"mock")["body"],candidates[0]["body"])
 def test_badge(self):
  with patch.dict(os.environ,{"APP_VERSION":"main-123abcd-1796700000","APP_BUILD_NUMBER":"17","APP_BUILD_ATTEMPT":"2"}):
   code,text=page(self.db,{})
  self.assertIn("Build 17.2",text);self.assertIn("main-123abcd-1796700000",text)
