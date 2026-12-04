"""Deleting runs through a trash (docs/APP.md 7).

- mode "logs": the parquet files, digest/, report/, replay.html, sea.html and app_cache/ move to
  runs/_trash/<run_id>__<timestamp>/; config.yaml, meta.json and summary.json stay and the
  summary gets logs_deleted: true (its earlier bytes are kept in the trash so a restore is exact).
- mode "all": the whole folder moves to runs/_trash/<run_id>__<timestamp>/.
- restore moves everything back; empty erases the trash for good.
Each trashed folder holds a small _trash.json: {mode, run_id, deleted, bytes}.
Callers pass run ids already checked against the catalog; trash names are checked here.
"""
from __future__ import annotations

import datetime
import json
import os
import shutil
from pathlib import Path

from .catalog import folder_bytes

LOG_ITEMS = ("digest", "report", "replay.html", "sea.html", "app_cache")
KEEP = ("config.yaml", "meta.json", "summary.json")
SIDE = "_trash.json"
OLD_SUMMARY = "_summary.before.json"


def trash_dir(runs_dir) -> Path:
    return Path(runs_dir) / "_trash"


def _stamp() -> str:
    return datetime.datetime.now().strftime("%Y%m%d-%H%M%S")


def _new_slot(runs_dir, run_id: str) -> Path:
    base = trash_dir(runs_dir) / f"{run_id}__{_stamp()}"
    p, i = base, 2
    while p.exists():
        p, i = Path(f"{base}-{i}"), i + 1
    p.mkdir(parents=True)
    return p


def log_items(run: Path) -> list[Path]:
    """What a 'logs' deletion moves: every parquet file at the top and the derived folders/pages."""
    out = [p for p in run.iterdir() if p.is_file() and p.suffix == ".parquet"]
    out += [run / n for n in LOG_ITEMS if (run / n).exists()]
    return sorted(out)


def delete(runs_dir, run_id: str, mode: str, settings: dict | None = None) -> dict:
    """Move a run (mode 'all') or its logs (mode 'logs') to the trash. -> the trash entry."""
    if mode not in ("logs", "all"):
        raise ValueError("The mode is 'logs' or 'all'.")
    run = Path(runs_dir) / run_id
    if not run.is_dir():
        raise FileNotFoundError(run_id)
    if mode == "all":
        slot = _new_slot(runs_dir, run_id)
        slot.rmdir()
        nbytes = folder_bytes(run)
        os.replace(run, slot)
    else:
        items = log_items(run)
        if not items:
            raise LookupError(f"The run '{run_id}' has no logs left to delete.")
        summary_path = run / "summary.json"
        if not summary_path.exists():
            import summary
            summary.write(run, settings)
        before = summary_path.read_bytes()
        slot = _new_slot(runs_dir, run_id)
        nbytes = 0
        for item in items:
            nbytes += folder_bytes(item) if item.is_dir() else item.stat().st_size
            os.replace(item, slot / item.name)
        (slot / OLD_SUMMARY).write_bytes(before)
        s = json.loads(before.decode("utf-8"))
        s["logs_deleted"] = True
        summary_path.write_text(json.dumps(s, indent=2), encoding="utf-8")
    side = {"mode": mode, "run_id": run_id, "deleted": datetime.datetime.now().isoformat(timespec="seconds"),
            "bytes": nbytes}
    (slot / SIDE).write_text(json.dumps(side, indent=1), encoding="utf-8")
    return {"name": slot.name, **side}


def listing(runs_dir) -> dict:
    """GET /api/trash: {items: [{name, run_id, mode, deleted, bytes}], n, bytes}."""
    items = []
    t = trash_dir(runs_dir)
    if t.is_dir():
        for p in sorted(t.iterdir()):
            if not p.is_dir():
                continue
            try:
                side = json.loads((p / SIDE).read_text(encoding="utf-8"))
            except (OSError, ValueError):
                side = {"mode": "all", "run_id": p.name.split("__")[0], "deleted": None}
            items.append({"name": p.name, "run_id": side.get("run_id"), "mode": side.get("mode"),
                          "deleted": side.get("deleted"), "bytes": folder_bytes(p)})
    return {"items": items, "n": len(items), "bytes": sum(i["bytes"] for i in items)}


def entry(runs_dir, name: str) -> Path:
    """The trash folder called `name`, found by listing the trash (never a joined raw string)."""
    t = trash_dir(runs_dir)
    found = {p.name: p for p in t.iterdir() if p.is_dir()} if t.is_dir() else {}
    if name not in found:
        raise KeyError(name)
    return found[name]


def restore(runs_dir, name: str) -> dict:
    """Move a trashed run (or its logs) back. Refuses when the target is in the way."""
    slot = entry(runs_dir, name)
    side = json.loads((slot / SIDE).read_text(encoding="utf-8")) if (slot / SIDE).exists() else \
        {"mode": "all", "run_id": slot.name.split("__")[0]}
    run = Path(runs_dir) / side["run_id"]
    if side["mode"] == "all":
        if run.exists():
            raise FileExistsError(f"A run called '{side['run_id']}' exists already.")
        (slot / SIDE).unlink(missing_ok=True)
        os.replace(slot, run)
        return {"run_id": side["run_id"], "mode": "all"}
    if not run.is_dir():
        raise FileExistsError(f"The run '{side['run_id']}' is not there any more: its logs cannot go back.")
    names = [p.name for p in slot.iterdir() if p.name not in (SIDE, OLD_SUMMARY)]
    clash = [n for n in names if (run / n).exists()]
    if clash:
        raise FileExistsError(f"The run '{side['run_id']}' already has {', '.join(clash)}.")
    for n in names:
        os.replace(slot / n, run / n)
    if (slot / OLD_SUMMARY).exists():
        os.replace(slot / OLD_SUMMARY, run / "summary.json")
    shutil.rmtree(slot, ignore_errors=True)
    return {"run_id": side["run_id"], "mode": "logs"}


def empty(runs_dir) -> dict:
    """Erase the trash for good. -> {n, bytes} freed."""
    before = listing(runs_dir)
    t = trash_dir(runs_dir)
    for p in list(t.iterdir()) if t.is_dir() else []:
        if p.is_dir():
            shutil.rmtree(p)
        else:
            p.unlink()
    return {"n": before["n"], "bytes": before["bytes"]}
