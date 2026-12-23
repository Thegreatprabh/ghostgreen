import contextlib
import io
import json
import unittest

from support import ROOT
from ghostgreen.cli import main
from ghostgreen.model import Report, Result
from ghostgreen.render import render


class Output(unittest.TestCase):
    def setUp(self):
        self.report = Report("unittest", 2, [
            Result("x|<b>.py", "Existing", "detected", 2, ("secret_case",))])

    def test_json_contract(self):
        data = json.loads(render(self.report, "json"))
        self.assertEqual(data["schema"], 1)
        self.assertEqual(data["exit_code"], 0)
        self.assertEqual(data["rows"][0]["failed_on_rollback"], 1)

    def test_default_redaction(self):
        for fmt in ["text", "markdown", "json", "html"]:
            self.assertNotIn("secret_case", render(self.report, fmt))
            self.assertIn("secret_case", render(self.report, fmt, names=True))

    def test_markdown_escape(self):
        text = render(self.report, "markdown")
        self.assertNotIn("x|", text)
        self.assertNotIn("<b>", text)

    def test_html_escape(self):
        page = render(self.report, "html")
        self.assertIn("&lt;b&gt;", page)
        self.assertNotIn("<script", page)

    def test_inconclusive_overrides(self):
        self.report.rows.append(Result("a", "Existing", "inconclusive", reason="failed"))
        self.assertEqual(self.report.code, 2)
        self.assertIsNone(json.loads(render(self.report, "json"))["rows"][-1]["failed_on_rollback"])

    def test_invalid_options(self):
        for opts in [["--repeat", "1"], ["--timeout", "nan"], ["--timeout", "0"]]:
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(main(["demo", "--json", *opts]), 2)
            self.assertEqual(json.loads(out.getvalue())["exit_code"], 2)

    def test_old_command(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(main(["--demo", "--markdown"]), 0)
        self.assertIn("3/4", out.getvalue())

    def test_missing_files(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            result = main(["--before", "not-1.py", "--after", "not-2.py", "--tests", "not-3.py"])
        self.assertEqual(result, 2)
        self.assertIn("INCONCLUSIVE", out.getvalue())
