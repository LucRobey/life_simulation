"""Life Sim app: a local server that reads runs and serves the Wooden World pages (docs/APP.md)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT / "analysis", ROOT / "src"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
