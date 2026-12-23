import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from support import ROOT

sys.path.insert(0, str(ROOT / "tools"))
from action import build


class Action(unittest.TestCase):
    def setUp(self):
        self.env = dict(GG_BASE="HEAD^", GG_HEAD="HEAD", GG_SCOPE="all", GG_SOURCES="calc.py",
                        GG_TESTS="test_rating.py", GG_INCLUDE="", GG_EXTRA="")

    def test_multiline(self):
        self.env["GG_INCLUDE"] = "a.py\nfolder/file with spaces.txt\n"
        self.assertEqual(build(self.env)[-2:], ["--include=a.py", "--include=folder/file with spaces.txt"])

    def test_empty(self):
        self.env["GG_TESTS"] = "\n"
        with self.assertRaises(ValueError):
            build(self.env)

    def test_action_step(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            def git(*args):
                subprocess.check_call(["git", "-c", "user.name=Fixture",
                                       "-c", "user.email=fixture@example.invalid",
                                       "-c", "commit.gpgsign=false", *args], cwd=root)
            git("init", "-q")
            (root / "calc.py").write_text("rating = 1\n")
            (root / "test_rating.py").write_text(
                "import unittest, calc\nclass Rating(unittest.TestCase):\n"
                "    def test_rating(self): self.assertEqual(calc.rating, 2)\n")
            git("add", ".")
            git("commit", "-qm", "old")
            (root / "calc.py").write_text("rating = 2\n")
            git("commit", "-qam", "fix")
            out, summary = root / "output", root / "summary"
            env = dict(os.environ, **self.env, GITHUB_OUTPUT=str(out), GITHUB_STEP_SUMMARY=str(summary))
            p = subprocess.run([sys.executable, str(ROOT / "tools" / "action.py")], cwd=root,
                               env=env, text=True, capture_output=True)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertEqual(out.read_text().strip(), "verdict=detected")
            self.assertIn("DETECTED", summary.read_text())
