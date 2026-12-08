import os
import tempfile
import unittest
from unittest.mock import patch
from app.router import KB, SPECIAL, route, open_db, add_case, decide

class RouterTests(unittest.TestCase):
    def test_multilingual_grid(self):
        for topic, row in KB.items():
            for lang, term in row["terms"].items():
                with self.subTest(topic=topic, lang=lang):
                    r = route(term + " DEMO-WA-123")
                    self.assertEqual((r["topic"],r["language"],r["department"],r["asset"]), (topic,lang,row["department"],"DEMO-WA-123"))
                    self.assertEqual((r["source"], r["reply"], r["reply_en"]), (row["code"],row["reply"][lang],row["reply"]["en"]))
    def test_specialist(self):
        for lang, samples in SPECIAL.items():
            for phrase in samples:
                self.assertEqual(route(phrase)["department"],"Human specialist")
                self.assertFalse(route(phrase)["reply"])
    def test_unsupported(self):
        self.assertFalse(route("can you replace an air filter")["reply"])
        self.assertFalse(route("missed pickup and damaged bench")["reply"])
    def test_review_and_privacy(self):
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{"DB_PATH":d+"/tmp.db"}), open_db() as db:
            i = add_case(db,"missed pickup DEMO-WA-123")
            with self.assertRaises(ValueError):
                decide(db,i,"edit","invented price")
            decide(db,i,"edit",route("missed pickup")["alternate"])
            decide(db,i,"approve")
            with self.assertRaises(ValueError):
                decide(db,i,"reject")
            j = add_case(db,"fake@example.invalid 555-010-9981")
            with self.assertRaises(ValueError):
                decide(db,j,"approve")
            self.assertNotIn("fake@",db.execute("SELECT message FROM cases WHERE id=?",(j,)).fetchone()["message"])
            self.assertEqual([i[0] for i in db.execute("SELECT action FROM audit")],["routed","edit","approve","held"])
            self.assertEqual(db.execute("SELECT status FROM cases WHERE id=?",(i,)).fetchone()[0],"approved internally")

    def test_live_classifier_boundary(self):
        from app import model
        response={"language":"fr","topic":"waste","urgency":"routine","message_en":"Missed collection"}
        with patch.object(model,"classify",return_value=response) as call:
            r=route("Texte synthétique fake@example.invalid",mode="nai")
            self.assertEqual((r["source"],r["reply"]),(KB["waste"]["code"],KB["waste"]["reply"]["fr"]))
            self.assertNotIn("fake@",call.call_args.args[0])
            self.assertFalse(route("danger immédiat",mode="nai")["reply"])
            self.assertEqual(call.call_count,1)
        with patch.object(model,"classify",side_effect=ValueError("bad response")):
            self.assertFalse(route("collecte manquée",mode="nai")["reply"])
