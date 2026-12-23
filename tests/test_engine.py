import json
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
from unittest.mock import patch

from support import ROOT
from ghostgreen.model import Observation, Unclear
from ghostgreen.replay import decode, evaluate
from ghostgreen.snapshot import pair

OLD, FIX = b"x = 1", b"x = 2"
CHECK = b"""import unittest
from target import x
class Sample(unittest.TestCase):
    def test_fix(self):
        self.assertEqual(x, 2)
"""
WEAK = CHECK.replace(b"self.assertEqual(x, 2)", b"self.assertGreater(x, 0)")


class Replay(unittest.TestCase):
    def test_correct_change(self):
        row = evaluate(pair(OLD, FIX, CHECK)).rows[0]
        self.assertEqual(row.status, "detected")
        self.assertEqual(len(row.failures), 1)

    def test_gap(self):
        self.assertEqual(evaluate(pair(OLD, FIX, WEAK)).code, 1)

    def test_added_case(self):
        r = evaluate(pair(OLD, FIX, WEAK, CHECK))
        self.assertEqual(r.code, 0)
        self.assertEqual([i.status for i in r.rows], ["still green", "detected"])
        self.assertEqual(len(r.rows[-1].new_failures), 1)

    def test_weak_addition(self):
        self.assertEqual(evaluate(pair(OLD, FIX, WEAK, WEAK)).code, 1)

    def test_broken_candidate(self):
        self.assertIn("already fails", evaluate(pair(FIX, OLD, CHECK)).error)

    def test_crash_is_not_evidence(self):
        self.assertEqual(evaluate(pair(b'x = None', FIX, WEAK)).code, 2)

    def test_syntax_error(self):
        self.assertEqual(evaluate(pair(b'x=', FIX, CHECK)).code, 2)

    def test_empty(self):
        self.assertEqual(evaluate(pair(OLD, FIX, b"")).code, 2)

    def test_empty_extra(self):
        self.assertEqual(evaluate(pair(OLD, FIX, CHECK, b"")).code, 2)

    def test_skip(self):
        src = CHECK.replace(b"    def test_fix", b"    @unittest.skip('no')\n    def test_fix")
        self.assertEqual(evaluate(pair(OLD, FIX, src)).code, 2)

    def test_changed_discovery(self):
        src = CHECK + b"\nif x == 1: Sample.test_second = Sample.test_fix\n"
        self.assertIn("which tests", evaluate(pair(OLD, FIX, src)).rows[0].reason)

    def test_timeout(self):
        result = evaluate(pair(OLD, b"import time; time.sleep(5)", CHECK), timeout=.15)
        self.assertIn("timed out", result.error)

    def test_unstable_observation(self):
        passed = Observation(("x",), ())
        failed = Observation(("x",), ("x",))
        with patch("ghostgreen.replay.run", side_effect=[passed, passed, failed, passed]):
            self.assertIn("varied", evaluate(pair(OLD, FIX, CHECK)).rows[0].reason)

    def test_duplicate_names(self):
        with self.assertRaises(Unclear):
            decode(dict(names=["a","a"], failures=[]))

    def test_invalid_worker_packet(self):
        for payload in [None, {}, dict(names=["x"], failures=["y"]), dict(names=[1], failures=[])]:
            with self.assertRaises(Unclear):
                decode(payload)

    def test_identical(self):
        with self.assertRaises(Unclear):
            pair(OLD, OLD, WEAK)

    def test_no_secret_logs(self):
        data = evaluate(pair(OLD, FIX, CHECK + b'\nprint("FAKE_PRIVATE")\n'))
        self.assertNotIn("FAKE_PRIVATE", repr(data))


def node_ready():
    return shutil.which("node") and int(subprocess.check_output(
        ["node", "-p", 'process.versions.node.split(".")[0]'])) >= 24


class Examples(unittest.TestCase):
    def example(self, folder, ext):
        path = ROOT / "examples" / folder
        args = [sys.executable, str(ROOT / "ghostgreen.py"), "compare", "--json"]
        for flag, name in [("before", "before"), ("after", "after"), ("tests", "checks"),
                           ("extra-tests", "regression")]:
            args.extend(["--" + flag, str(path / (name + ext))])
        p = subprocess.run(args, text=True, capture_output=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        rows = json.loads(p.stdout)["rows"]
        self.assertEqual([r["status"] for r in rows], ["still green", "detected"])
        self.assertEqual(rows[-1]["added_failures"], 1)

    def test_python(self):
        self.example("python", ".py")

    @unittest.skipUnless(node_ready(), "needs Node 24+")
    def test_js(self):
        self.example("javascript", ".mjs")

    @unittest.skipUnless(node_ready(), "needs Node 24+")
    def test_ts(self):
        self.example("typescript", ".mts")

    @unittest.skipUnless(node_ready(), "needs Node 24+")
    def test_node_runtime_error(self):
        src = b'import test from "node:test"; test("x",()=>{throw Error("oops")})'
        self.assertEqual(evaluate(pair(OLD, FIX, src, suffix=".mjs")).code, 2)

    @unittest.skipUnless(node_ready(), "needs Node 24+")
    def test_node_skipped(self):
        src = b'import test from "node:test"; test.skip("x",()=>{})'
        self.assertEqual(evaluate(pair(OLD, FIX, src, suffix=".mjs")).code, 2)
