"""The Gazette (B7, docs/APP.md 9.4): the issue list and one issue of a run.

Everything is computed by analysis/gazette.py into digest/gazette.json (cached there, recomputed
when the digest version, the settings or the templates change). One lock per run folder, so two
requests never compute the same Gazette at once.

    listing(run_dir, settings) -> {name, years_per_issue, boy_seconds, flip_seconds, issues: [{issue, number, years, quiet, lead}]}
    issue(run_dir, settings, k) -> {name, count, issue, number, years, quiet, lead, shorts, numbers, raw}
A story = {rule, why, title, text, people: [{id, name}], years, value, score}; numbers = [label, value] pairs.
"""
from __future__ import annotations

import threading
from pathlib import Path

_locks: dict[str, threading.Lock] = {}
_guard = threading.Lock()


def _gazette(run_dir, settings: dict) -> dict:
    import gazette as GZ
    key = str(Path(run_dir).resolve())
    with _guard:
        lock = _locks.setdefault(key, threading.Lock())
    with lock:
        return GZ.load(run_dir, settings)


def listing(run_dir, settings: dict) -> dict:
    import gazette as GZ
    gz, g = _gazette(run_dir, settings), settings["gazette"]
    return {"name": gz["name"], "years_per_issue": gz["years_per_issue"], "boy_seconds": float(g["boy_seconds"]),
            "flip_seconds": float(g["flip_seconds"]), "issues": GZ.listing(gz)}


def issue(run_dir, settings: dict, k: int) -> dict:
    gz = _gazette(run_dir, settings)
    if not 0 <= k < len(gz["issues"]):
        raise KeyError(k)
    return {"name": gz["name"], "count": len(gz["issues"])} | gz["issues"][k]
