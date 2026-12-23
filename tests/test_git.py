import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from support import ROOT
from ghostgreen.model import Unclear
from ghostgreen.snapshot import blocks, validate_path


class Paths(unittest.TestCase):
    def test_traversal(self):
        for p in ["../escape", "/abs", ".", "lib/../a", "a\\b", "zz\nb", ".git/HEAD", ".env.local"]:
            with self.subTest(p=p), self.assertRaises(Unclear):
                validate_path(p)

    def test_preserve_space(self):
        self.assertEqual(validate_path("my folder/a.py"), "my folder/a.py")

    def test_separate_edits(self):
        old = b"a=1\nb=2\nc=3\n"
        new = b"a=4\nb=2\nc=5\n"
        variants = list(blocks("x", old, new))
        self.assertEqual([v.changes["x"] for v in variants], [b"a=1\nb=2\nc=5\n", b"a=4\nb=2\nc=3\n"])

    def test_deletion(self):
        variant, = blocks("x", b"a\nb\n", b"b\n")
        self.assertEqual(variant.changes["x"], b"a\nb\n")

    def test_binary_guard(self):
        with self.assertRaises(Unclear):
            list(blocks("x", b"a\0", b"b"))


class Git(unittest.TestCase):
    def git(self, *args):
        return subprocess.check_output(["git", "-c", "user.name=Fixture",
                                        "-c", "user.email=fixture@example.invalid",
                                        "-c", "commit.gpgsign=false", *args], cwd=self.root)

    def put(self, name, source):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(source, encoding="utf-8")

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.git("init", "-q")
        self.git("config", "core.autocrlf", "false")
        self.put("calc.py", "first = 1\nmiddle = 3\nlast = 5\n")
        self.put("tests/test_calc.py", """import unittest
import calc
class Changes(unittest.TestCase):
    def test_first(self):
        self.assertEqual(calc.first, 2)
""")
        self.git("add", ".")
        self.git("commit", "-qm", "initial")
        self.put("calc.py", "first = 2\nmiddle = 3\nlast = 6\n")
        self.put("tests/extra.py", """import unittest
import calc
class Last(unittest.TestCase):
    def test_last(self):
        self.assertEqual(calc.last, 6)
""")

    def cli(self, *args, code=0):
        p = subprocess.run([sys.executable, str(ROOT / "ghostgreen.py"), *args, "--json"],
                           cwd=self.root, text=True, capture_output=True)
        self.assertEqual(p.returncode, code, p.stdout + p.stderr)
        return json.loads(p.stdout)

    def test_plan_no_execution(self):
        self.put("tests/test_calc.py", "raise RuntimeError('never execute')")
        result = self.cli("plan", "--test", "tests/test_calc.py")
        self.assertEqual(result["rollbacks"], ["calc.py"])

    def test_worktree_and_index_unchanged(self):
        self.git("add", "calc.py")
        self.put("untracked.txt", "unchanged")
        before = self.git("status", "--porcelain"), self.git("diff", "--cached")
        report = self.cli("check", "--test", "tests/test_calc.py", "--scope", "block", code=1)
        self.assertEqual([r["status"] for r in report["rows"]], ["detected", "still green"])
        self.assertEqual(before, (self.git("status", "--porcelain"), self.git("diff", "--cached")))

    def test_extra_test_both_blocks(self):
        report = self.cli("check", "--source", "calc.py", "--test", "tests/test_calc.py",
                          "--extra-test", "tests/extra.py", "--scope", "block")
        self.assertEqual(len(report["rows"]), 4)
        self.assertEqual(report["rows"][-1]["added_failures"], 1)

    def test_revision_is_frozen(self):
        self.git("add", ".")
        self.git("commit", "-qm", "fix")
        self.put("calc.py", "raise RuntimeError('dirty checkout')")
        report = self.cli("check", "--head", "HEAD", "--base", "HEAD^", "--test", "tests/test_calc.py")
        self.assertEqual(report["rows"][0]["status"], "detected")

    def test_includes(self):
        self.put("helpers.py", "correct = 2")
        path = self.root / "tests/test_calc.py"
        self.put("tests/test_calc.py", "import helpers\n" + path.read_text().replace("first, 2", "first, helpers.correct"))
        args = ("check", "--test", "tests/test_calc.py")
        self.cli(*args, code=2)
        self.cli(*args, "--include", "helpers.py")

    def test_variant_limit(self):
        self.cli("plan", "--scope", "block", "--max-variants", "1", code=2)

    def test_same_test_and_source(self):
        self.cli("check", "--source", "calc.py", "--test", "calc.py", code=2)

    def test_invalid_base(self):
        self.cli("plan", "--base", "missing-commit", code=2)

    @unittest.skipIf(os.name == "nt", "symlink privileges vary on Windows")
    def test_symlink(self):
        (self.root / "linked.py").symlink_to("calc.py")
        self.cli("plan", "--include", "linked.py", code=2)

    def test_file_scope(self):
        self.put("second.py", "x = 1")
        self.git("add", "second.py")
        self.git("commit", "-qm", "second")
        self.put("second.py", "x = 2")
        report = self.cli("check", "--test", "tests/test_calc.py", "--scope", "file", code=1)
        self.assertEqual([r["status"] for r in report["rows"]], ["detected", "still green"])
