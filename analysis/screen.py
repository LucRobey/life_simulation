"""Which knobs matter (T9, docs/ANALYSIS.md "Which knobs matter"). Pure functions, plus `python analysis/screen.py plan`,
which prints one line per run still to make: seed folder [knob=value] (no knob: the default world)."""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def values(x0, factor: float) -> tuple:
    """(x0 / factor, x0 · factor); a whole-number knob is rounded to the nearest whole number, halves up, never below 1."""
    lo, hi = x0 / factor, x0 * factor
    if isinstance(x0, int) and not isinstance(x0, bool):
        return max(1, math.floor(lo + 0.5)), max(1, math.floor(hi + 0.5))
    return float(lo), float(hi)


def fmt(v) -> str:
    return str(v) if isinstance(v, int) else f"{v:g}"


def folder(knob: str | None, v, years, seed) -> str:
    return f"screen_default_y{years:g}_s{seed}" if knob is None else f"screen_{knob}_{fmt(v)}_y{years:g}_s{seed}"


def effect(lo, mid, hi, s, k: float) -> dict:
    """lo, mid, hi: one number's values per seed in the worlds x⁻, x⁰, x⁺; s: the seed spread; k: the luck threshold in sd.
    → {E, B, luckE, luckB, beyond, bent}; E (or B) is None when s is missing or zero or a world is empty."""
    n = [len(lo), len(mid), len(hi)]
    luck_e = math.sqrt(1 / n[0] + 1 / n[2]) if n[0] and n[2] else None
    luck_b = math.sqrt(1 / n[0] + 1 / n[2] + 4 / n[1]) if all(n) else None
    ok = bool(s) and s > 0
    E = (np.mean(hi) - np.mean(lo)) / s if ok and luck_e else None
    B = (np.mean(hi) + np.mean(lo) - 2 * np.mean(mid)) / s if ok and luck_b else None
    return {"E": None if E is None else float(E), "B": None if B is None else float(B), "luckE": luck_e, "luckB": luck_b,
            "beyond": bool(E is not None and abs(E) > k * luck_e), "bent": bool(B is not None and abs(B) > k * luck_b)}


def _flat(d: dict, p: str = "") -> dict:
    out = {}
    for k, v in d.items():
        out |= _flat(v, f"{p}{k}.") if isinstance(v, dict) else {f"{p}{k}": v}
    return out


def plan(runs_dir, screen: dict, default: dict) -> list[tuple]:
    """[(knob, value, seed, folder)] for every run of the screen not yet in runs_dir (a folder with a meta.json); the default
    world first, as (None, None, seed, folder): its seeds are the middle of every knob, and no other world of the same length
    can stand in for it (the 100-year worlds of Twin Worlds use personal luck)."""
    runs = [(None, None)] + [(knob, v) for knob in screen["knobs"] for v in values(default[knob], screen["factor"])]
    out = []
    for knob, v in runs:
        for seed in screen["seeds"]:
            f = folder(knob, v, screen["years"], seed)
            if not (Path(runs_dir) / f / "meta.json").exists():
                out.append((knob, v, seed, f))
    return out


def main(argv=None) -> int:
    import yaml
    sys.path.insert(0, str(ROOT / "analysis"))
    from settings import app_settings
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] != ["plan"]:
        print("usage: python analysis/screen.py plan [runs_dir]")
        return 2
    runs = argv[1] if len(argv) > 1 else ROOT / "runs"
    sys.stdout.reconfigure(newline="\n")        # the lines feed a shell (xargs): a Windows "\r" would end up in folder names
    default = _flat(yaml.safe_load((ROOT / "config" / "default.yaml").read_text(encoding="utf-8")))
    for knob, v, seed, f in plan(runs, app_settings()["screen"], default):
        print(seed, f, *([] if knob is None else [f"{knob}={fmt(v)}"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
