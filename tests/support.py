"""Put the package ahead of the repository's launcher during source tests."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "ghostgreen" / "scripts"))
