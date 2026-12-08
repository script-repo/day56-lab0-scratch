import unittest
from unittest.mock import patch
from app.main import page

class Starter(unittest.TestCase):
    def test_immutable_number_and_tag(self):
        with patch.dict("os.environ", {"APP_VERSION":"main-123abcd-1796700000","APP_BUILD_NUMBER":"17","APP_BUILD_ATTEMPT":"2"}):
            body=page()
        self.assertIn("Vegetation Triage",body)
        self.assertIn("Build 17.2",body)
        self.assertIn("main-123abcd-1796700000",body)
