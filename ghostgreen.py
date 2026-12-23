#!/usr/bin/env python3
"""Run the source checkout directly."""
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent / "skills" / "ghostgreen" / "scripts"))
    from ghostgreen.cli import main
    raise SystemExit(main())
