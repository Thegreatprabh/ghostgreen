"""Run the composite action with literal argv and a credential-free child environment."""
import os
from pathlib import Path
import subprocess
import sys

LAUNCHER = Path(__file__).resolve().parents[1] / "ghostgreen.py"


def build(env):
    cmd = [sys.executable, str(LAUNCHER), "check", "--markdown"]
    for key in ["base", "head", "scope"]:
        value = env["GG_" + key.upper()].strip()
        if not value:
            raise ValueError(key)
        cmd.append("--" + key + "=" + value)
    for key, option in [("SOURCES", "source"), ("TESTS", "test"),
                        ("EXTRA", "extra-test"), ("INCLUDE", "include")]:
        paths = [line.strip() for line in env.get("GG_" + key, "").splitlines() if line.strip()]
        if key in ("SOURCES", "TESTS") and not paths:
            raise ValueError(key)
        cmd.extend("--" + option + "=" + p for p in paths)
    return cmd


def main():
    try:
        cmd = build(os.environ)
        result = subprocess.run(cmd, stdout=subprocess.PIPE, text=True, encoding="utf-8",
                                env={k: v for k, v in os.environ.items()
                                     if k in ("PATH", "HOME", "LANG", "SystemRoot", "WINDIR",
                                              "TMPDIR", "TEMP", "TMP", "LC_ALL")}, check=False)
        code, summary = result.returncode, result.stdout
    except (ValueError, KeyError, OSError):
        code, summary = 2, "GhostGreen could not run. Check the inputs and runtime."
    verdict = {0: "detected", 1: "still-green"}.get(code, "inconclusive")
    print("GhostGreen verdict:", verdict)
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
        print("verdict=" + verdict, file=f)
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
        print(summary or "No comparison available.", file=f)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
