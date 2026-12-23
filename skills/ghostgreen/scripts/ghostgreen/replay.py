"""Execute each comparison in fresh directories and classify observed evidence."""
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile

from .model import Observation, Report, Result, Unclear

REASONS = {
    "empty": "No runnable tests in a selected file. Check the test framework.",
    "skipped": "A test was skipped, marked todo, or had an expected failure.",
    "runtime": "A test errored or produced an unsupported result. Check dependencies and imports.",
    "load": "A test module could not load. Check syntax, imports and --include files.",
}


def decode(data):
    if not isinstance(data, dict):
        raise Unclear("Invalid worker response.")
    if "problem" in data:
        raise Unclear(REASONS.get(str(data["problem"]), "The test runner could not finish."))
    names, failures = data.get("names"), data.get("failures")
    if (not isinstance(names, list) or not isinstance(failures, list) or not names
            or not all(isinstance(n, str) and n for n in names + failures)
            or len(set(names)) != len(names) or len(set(failures)) != len(failures)
            or not set(failures).issubset(names)):
        raise Unclear("Missing or duplicate test identities. Use unique test names.")
    return Observation(tuple(sorted(names)), tuple(sorted(failures)))


def invoke(command, work, timeout):
    env = {k: os.environ[k] for k in ("PATH", "SystemRoot", "WINDIR", "LANG", "LC_ALL")
           if k in os.environ}
    env.update(HOME=str(work.parent), USERPROFILE=str(work.parent), TMPDIR=str(work.parent),
               TEMP=str(work.parent), TMP=str(work.parent), TZ="UTC")
    with subprocess.Popen(command, cwd=work, env=env, stdin=subprocess.DEVNULL,
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                          start_new_session=os.name == "posix") as process:
        try:
            status = process.wait(timeout=timeout)
        except (subprocess.TimeoutExpired, KeyboardInterrupt) as exc:
            try:
                if os.name == "posix":
                    os.killpg(process.pid, signal.SIGKILL)
                else:
                    process.kill()
            except ProcessLookupError:
                pass
            process.wait()
            if isinstance(exc, KeyboardInterrupt):
                raise
            raise Unclear("A run timed out. Check for hangs or increase --timeout.") from None
    if status:
        raise Unclear("The test process exited unexpectedly. Check runtime support.")


def run(plan, changes, tests, timeout):
    with tempfile.TemporaryDirectory(prefix="ghostgreen-") as scratch:
        work = Path(scratch) / "work"
        output = Path(scratch) / "result.json"
        for key, value in plan.files.items():
            if key in plan.extra and key not in tests:
                continue
            dest = work / key
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(changes.get(key, value))
        if plan.engine == "node:test":
            node = shutil.which("node")
            if not node:
                raise Unclear("Node.js 24 or newer is required for Node tests.")
            command = [node, str(Path(__file__).with_name("node_worker.mjs"))]
        else:
            command = [sys.executable, "-I", "-B", str(Path(__file__).with_name("unittest_worker.py"))]
        invoke([*command, str(output), *tests], work, timeout)
        if output.is_symlink() or not output.is_file() or output.stat().st_size > 4 * 1024 * 1024:
            raise Unclear("The runner returned no usable result.")
        try:
            return decode(json.loads(output.read_text(encoding="utf-8")))
        except ValueError:
            raise Unclear("The runner returned invalid data.") from None


def repeated(plan, changes, tests, count, timeout):
    first = run(plan, changes, tests, timeout)
    for _ in range(count - 1):
        if run(plan, changes, tests, timeout) != first:
            raise Unclear("Results varied between runs. Check for flaky tests.")
    return first


def evaluate(plan, repeats=2, timeout=15):
    report = Report(plan.engine, repeats, notes=plan.notes)
    suites = [("Existing", plan.tests)]
    if plan.extra:
        suites.append(("With proposed tests", plan.tests + plan.extra))
    original = None
    for label, tests in suites:
        try:
            fixed = repeated(plan, {}, tests, repeats, timeout)
            if fixed.failures:
                raise Unclear("The candidate already fails. Start with a passing suite.")
            if original and not set(original.names).issubset(fixed.names):
                raise Unclear("The extended suite dropped existing tests.")
            original = fixed
        except Unclear as exc:
            report.error = f"{label} / candidate: {exc}"
            break
        for variant in plan.variants:
            try:
                old = repeated(plan, variant.changes, tests, repeats, timeout)
                if old.names != fixed.names:
                    raise Unclear("The rollback changed which tests ran.")
                additions = tuple(n for n in old.failures if n.partition("::")[0] in plan.extra)
                status = "detected" if old.failures else "still green"
                report.rows.append(Result(variant.label, label, status, len(fixed.names),
                                          old.failures, additions))
            except Unclear as exc:
                report.rows.append(Result(variant.label, label, "inconclusive",
                                          len(fixed.names), reason=str(exc)))
    return report
