# Contributing to GhostGreen

The most valuable contributions are small reproducible examples where GhostGreen gives the wrong verdict. Include the old and fixed behavior, what the test checks, and what you expected. Use synthetic data.

Run from the project root with Python 3.10+ and Node 24+.

```sh
python -m unittest discover -s tests -v
python ghostgreen.py demo --markdown
python skills/ghostgreen/scripts/run.py demo --json
```

Node cases skip when the runtime is missing or too old. Check the test summary for skips. Add a targeted regression test for code changes. Keep the CLI and skill behavior aligned and update the relevant examples and docs. Test both a positive detection and a case that should remain inconclusive.

Use small pull requests, describe the observable behavior, and keep private names or raw logs out of the report. For a sensitive report see [SECURITY.md](SECURITY.md).
