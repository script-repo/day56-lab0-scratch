import os, unittest
from unittest.mock import patch
from app.main import badge, heading

class Starter(unittest.TestCase):
    def test_heading(self):
        self.assertTrue(heading())

    def test_badge(self):
        with patch.dict(os.environ, {"APP_BUILD_NUMBER":"42","APP_BUILD_ATTEMPT":"2","APP_VERSION":"synthetic"}):
            self.assertIn("Build 42.2", badge())
            self.assertIn("Image tag: synthetic", badge())
