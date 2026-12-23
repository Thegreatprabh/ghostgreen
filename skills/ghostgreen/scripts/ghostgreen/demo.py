"""Small synthetic fixtures. Deliberately no real tokens or live services."""
from .snapshot import pair


def demo():
    old = b'''def audit(event, token):
    return f"{event} token={token}"
'''
    fixed = b'''def audit(event, token):
    return f"{event} token=[hidden]"
'''
    tests = b'''import unittest
from target import audit

class LogTests(unittest.TestCase):
    def test_event(self):
        self.assertTrue(audit("login", "DEMO_42").startswith("login "))

    def test_field(self):
        self.assertIn("token=", audit("login", "DEMO_42"))

    def test_one_line(self):
        self.assertEqual(len(audit("login", "DEMO_42").splitlines()), 1)
'''
    extra = b'''import unittest
from target import audit

class PrivacyTests(unittest.TestCase):
    def test_token_is_hidden(self):
        self.assertNotIn("DEMO_42", audit("login", "DEMO_42"))
'''
    return pair(old, fixed, tests, extra)
