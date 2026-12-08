import unittest
from app.main import HEADING, page

class StarterTests(unittest.TestCase):
    def test_heading_is_rendered(self):
        self.assertIn("<h1>" + HEADING + "</h1>", page())
        self.assertIn("</title>", page())
