"""The real engine (src/lifesim), found and configured for a small island. The prototypes in play/ use it too.

A game is a module (keeper/game.py, play/life.py) with one function:  call(method, args) -> something JSON can hold.
The same module answers the local server (python -m keeper) and the browser alone (static/worker.js runs
this very Python with Pyodide), so it may use the standard library and NumPy only.
"""
from __future__ import annotations

import json
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))
try:
    import pyarrow.parquet  # noqa: F401
except ImportError:         # in the browser nothing writes logs to disk: the engine only needs the names to exist
    for name in ("pyarrow", "pyarrow.parquet"):
        sys.modules[name] = types.ModuleType(name)
    sys.modules["pyarrow"].parquet = sys.modules["pyarrow.parquet"]
try:
    import yaml             # noqa: F401
except ImportError:
    sys.modules["yaml"] = types.ModuleType("yaml")

from lifesim.config import Cfg  # noqa: E402
from lifesim.sim import World   # noqa: E402

_DEFAULT = None


def config(n0: int, **sections) -> Cfg:
    """config/default.yaml for an island of n0 founders whose land feeds n0 people, personal luck (A15).
    sections: education={"c1": 0}, economy={...}: values changed on top."""
    global _DEFAULT
    if _DEFAULT is None:
        packed = ROOT / "config" / "default.json"        # written by play/build_web.py for the browser
        if packed.exists():
            _DEFAULT = json.loads(packed.read_text(encoding="utf-8"))
        else:
            _DEFAULT = yaml.safe_load((ROOT / "config" / "default.yaml").read_text(encoding="utf-8"))
    cfg = Cfg(_DEFAULT).copy()
    cfg.sim.update(n0=int(n0), luck="personal", invariants_every=365)
    cfg.malthus["N_ref"] = int(n0)
    for name, values in sections.items():
        for key, value in values.items():
            if key not in cfg[name]:
                raise KeyError(f"unknown parameter '{name}.{key}'")
            cfg[name][key] = value
    return cfg


def world(cfg: Cfg, seed: int) -> World:
    return World(cfg, int(seed))
