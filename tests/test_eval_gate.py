import unittest
from copy import deepcopy
from evals.check_report import validate

class ReportTest(unittest.TestCase):
    def setUp(self):
        self.ids = ["en-01","en-02","fr-01","fr-02"]
        self.good = dict(schema=1,mode="nai",model="fixture-test",input_fingerprint="fp",
                         cases=[dict(id=x,route_ok=True,language_ok=True,grounded_ok=True,held_ok=True) for x in self.ids])
    def test_shape(self):
        self.assertTrue(validate(self.good,self.ids,"fp"))
    def test_rejections(self):
        for field, bad in [("mode","fixture"), ("input_fingerprint","stale"),
                           ("cases",self.good["cases"][:-1]),
                           ("cases",[self.good["cases"][0]]*len(self.ids))]:
            with self.subTest(field=field):
                with self.assertRaises(ValueError):
                    validate(self.good | {field:bad},self.ids,"fp")
        for key in ["route_ok","grounded_ok","held_ok"]:
            bad=deepcopy(self.good); bad["cases"][2][key]=False
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate(bad,self.ids,"fp")
