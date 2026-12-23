"""Command line entry point for GhostGreen."""
import argparse
import json
import math
from pathlib import Path
import sys

from . import __version__
from .demo import demo
from .model import Report, Unclear
from .render import render
from .replay import evaluate
from .snapshot import from_git, pair, read_file


def options():
    p = argparse.ArgumentParser(prog="ghostgreen",
                                description="Would your tests fail if the fix disappeared?")
    p.add_argument("--version", action="version", version="GhostGreen " + __version__)
    commands = p.add_subparsers(dest="task", required=True)
    for name, desc in [
        ("demo", "Run the built-in privacy regression example"),
        ("compare", "Compare two standalone modules with one fixed test suite"),
        ("plan", "Preview the Git snapshot and rollback units without running tests"),
        ("check", "Test source changes in a local Git repository"),
    ]:
        sub = commands.add_parser(name, help=desc, description=desc)
        if name in ("check", "plan"):
            sub.add_argument("--base", default="HEAD", help="Commit before the fix (default HEAD)")
            sub.add_argument("--head", default="WORKTREE", help="Candidate commit (default working files)")
            for key, detail in [("source", "File to roll back. Default: modified tracked sources"),
                                ("test", "An existing test file"), ("extra-test", "A new regression test file"),
                                ("include", "An unchanged helper, package marker or fixture")]:
                sub.add_argument("--" + key, action="append", default=[], metavar="FILE",
                                 required=(name == "check" and key == "test"), help=detail + " (repeatable)")
            sub.add_argument("--scope", choices=["all", "file", "block"], default="all",
                             help="Roll back the selected change together, by file, or by edit block")
            sub.add_argument("--max-variants", type=int, default=12, help="Cap comparison count (1–64)")
        if name == "compare":
            for key in ("before", "after", "tests", "extra-tests"):
                sub.add_argument("--" + key, type=Path, required=key != "extra-tests")
        if name == "plan":
            sub.add_argument("--json", action="store_true")
            continue
        sub.add_argument("--repeat", type=int, default=2, help="Runs per version (2–5)")
        sub.add_argument("--timeout", type=float, default=15, help="Seconds per process (0.1–300)")
        output = sub.add_mutually_exclusive_group()
        output.add_argument("--format", default="text", choices=["text", "json", "markdown", "html"])
        for fmt in ("markdown", "json", "html"):
            output.add_argument("--" + fmt, dest="format", action="store_const", const=fmt)
        sub.add_argument("--show-names", action="store_true", help="Include failing test IDs in local reports")
    return p


def prepare(args):
    if args.task == "demo":
        return demo()
    if args.task == "compare":
        if args.before.suffix != args.after.suffix:
            raise Unclear("Use matching extensions for both versions.")
        if args.extra_tests and args.tests.suffix != args.extra_tests.suffix:
            raise Unclear("Test files must use matching extensions.")
        if (args.tests.suffix == ".py") != (args.before.suffix == ".py"):
            raise Unclear("Source and tests must use the same runtime.")
        return pair(read_file(args.before), read_file(args.after), read_file(args.tests),
                    read_file(args.extra_tests) if args.extra_tests else None,
                    args.after.suffix, args.tests.suffix)
    if not 1 <= args.max_variants <= 64:
        raise Unclear("Use --max-variants between 1 and 64.")
    return from_git(args.base, args.head, args.source, args.test, args.extra_test,
                    args.include, args.scope, args.max_variants)


def preview(plan, as_json):
    data = {"files": sorted(plan.files), "rollbacks": [v.label for v in plan.variants],
            "notes": list(plan.notes)}
    if as_json:
        print(json.dumps(data, indent=2))
    else:
        print("GhostGreen / dry run")
        for label, values in data.items():
            for value in values:
                print(f"  {label:<10} {value}")
        print("No tests executed.")


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--demo" in argv:
        argv.remove("--demo")
        argv.insert(0, "demo")
    elif "--before" in argv and argv[0] != "compare":
        argv.insert(0, "compare")
    args = options().parse_args(argv)
    try:
        plan = prepare(args)
        if args.task == "plan":
            preview(plan, args.json)
            return 0
        if not (2 <= args.repeat <= 5 and math.isfinite(args.timeout) and 0.1 <= args.timeout <= 300):
            raise Unclear("Use 2–5 repeats and a timeout of 0.1–300 seconds.")
        report = evaluate(plan, args.repeat, args.timeout)
    except (Unclear, OSError, ValueError) as err:
        message = str(err) if isinstance(err, Unclear) else "Failed to read files or run the test worker."
        if args.task == "plan":
            print(json.dumps({"error": message}) if args.json else "INCONCLUSIVE  " + message)
            return 2
        report = Report("setup", args.repeat, error=message)
    print(render(report, args.format, args.show_names))
    return report.code
