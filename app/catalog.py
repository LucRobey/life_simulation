"""The catalog: runs -> worlds -> experiments, rebuilt from the run folders (docs/APP.md 4.3).

No state is stored: everything is recomputed from runs/, so a folder copied in by hand appears.

- run: a folder with config.yaml and meta.json. Names starting with "_" are scratch runs, except
  "_running" and "_trash", which are never listed.
- world: runs with the same model version and the same config except sim.seed. sim.years and
  sim.n0 are taken from meta.json (the CLI's --years and --n0 do not rewrite config.yaml).
- experiment: worlds of the same version, years and n0 that differ from config/default.yaml in
  the same 1..max_knobs keys; the default world of that version, years and n0 is its reference.
"""
from __future__ import annotations

import json
import math
import os
from pathlib import Path

import numpy as np
import yaml

from . import ROOT

HIDDEN = {"_running", "_trash"}
LOG_FILES = ("daily.parquet", "yearly.parquet", "events.parquet")
NOT_OBSERVABLE = {"summary_version", "burn_years", "window_years", "logs_deleted", "invariant_errors",
                  "runtime_s", "years", "n0", "seed", "version", "commit", "dirty"}


def flatten(d: dict, prefix: str = "") -> dict:
    out = {}
    for k, v in (d or {}).items():
        if isinstance(v, dict):
            out.update(flatten(v, f"{prefix}{k}."))
        else:
            out[f"{prefix}{k}"] = v
    return out


def current_version() -> str:
    from lifesim.sim import VERSION
    return VERSION


def folder_bytes(path: Path) -> int:
    total = 0
    for dirpath, _, files in os.walk(path):
        for f in files:
            try:
                total += os.path.getsize(os.path.join(dirpath, f))
            except OSError:
                pass
    return total


def _read_json(p: Path):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _fmt(v) -> str:
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return str(v)


def world_label(diff: dict) -> str:
    """The config diff in words: 'founders.mode = young · 300 years', 'default · 300 years'."""
    parts = [] if any(k not in ("sim.years", "sim.n0") for k in diff) else ["default"]
    for k in sorted(diff, key=lambda k: ({"sim.years": 1, "sim.n0": 2}.get(k, 0), k)):
        v = diff[k]
        if k == "sim.years":
            parts.append(f"{_fmt(v)} years")
        elif k == "sim.n0":
            parts.append(f"N0 = {_fmt(v)}")
        else:
            parts.append(f"{k} = {_fmt(v)}")
    return " · ".join(parts)


# keys added to the config after runs were made: what their absence means (the world is the same one)
IMPLIED = {"sim.luck": "stream", "sim.dice": 0, "family.birth_gap": 0}


def scan_run(path: Path, default: dict) -> dict | None:
    meta = _read_json(path / "meta.json")
    try:
        cfg = yaml.safe_load((path / "config.yaml").read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError):
        return None
    if meta is None or not isinstance(cfg, dict):
        return None
    flat = {**IMPLIED, **flatten(cfg)}
    flat.pop("sim.seed", None)
    if meta.get("years") is not None:
        flat["sim.years"] = meta["years"]
    if meta.get("n0") is not None:
        flat["sim.n0"] = meta["n0"]
    diff = {k: v for k, v in flat.items() if k not in default or default[k] != v}
    missing = sorted(k for k in default if k not in flat and k != "sim.seed")
    summary = _read_json(path / "summary.json")
    has_logs = all((path / f).exists() for f in LOG_FILES)
    return {
        "id": path.name,
        "seed": meta.get("seed"),
        "years": meta.get("years"),
        "n0": meta.get("n0"),
        "version": meta.get("version"),
        "commit": meta.get("commit"),
        "dirty": meta.get("dirty"),
        "created": meta.get("created"),
        "runtime_s": meta.get("runtime_s"),
        "bytes": folder_bytes(path),
        "scratch": path.name.startswith("_"),
        "failed": bool(meta.get("invariant_errors")) or "error" in meta or (path / "failed.json").exists(),
        "logs_deleted": bool(summary and summary.get("logs_deleted")) or not has_logs,
        "summary_missing": summary is None,
        "summary": summary,
        "diff": diff,
        "not_in_run": missing,
        "_flat": flat,
    }


def typical_run(runs: list[dict], min_runs: int) -> str | None:
    """The run closest to the world's median: minimise the sum over observables of squared
    z-scores across the world's summarised runs. Fewer than min_runs summarised: lowest seed."""
    if not runs:
        return None
    by_seed = sorted(runs, key=lambda r: (r["seed"] is None, r["seed"], r["id"]))
    done = [r for r in by_seed if r["summary"]]
    if len(done) < min_runs:
        return by_seed[0]["id"]
    keys = sorted({k for r in done for k, v in r["summary"].items()
                   if k not in NOT_OBSERVABLE and isinstance(v, (int, float)) and not isinstance(v, bool)})
    score = np.zeros(len(done))
    for k in keys:
        vals = [r["summary"].get(k) for r in done]
        if any(v is None or isinstance(v, bool) for v in vals):
            continue
        x = np.asarray(vals, dtype=float)
        sd = x.std()
        if not np.isfinite(sd) or sd == 0:
            continue
        score += ((x - x.mean()) / sd) ** 2
    return done[int(np.argmin(score))]["id"]


def _stat(values):
    x = np.asarray([v for v in values if v is not None], dtype=float)
    x = x[np.isfinite(x)]
    if x.size == 0:
        return None
    return {"mean": float(x.mean()), "sd": float(x.std(ddof=1)) if x.size > 1 else None, "n": int(x.size)}


def build(runs_dir, default_config=None, version: str | None = None, settings: dict | None = None) -> dict:
    """Scan runs_dir and return the catalog (plain JSON-ready dicts; see module docstring)."""
    from settings import app_settings
    s = (settings or app_settings())["catalog"]
    runs_dir = Path(runs_dir)
    with open(default_config or ROOT / "config" / "default.yaml", encoding="utf-8") as f:
        default = flatten(yaml.safe_load(f))
    default.pop("sim.seed", None)
    version = version or current_version()

    runs = []
    if runs_dir.is_dir():
        for p in sorted(runs_dir.iterdir()):
            if p.is_dir() and p.name not in HIDDEN:
                r = scan_run(p, default)
                if r is not None:
                    r["comparable"] = r["version"] == version
                    runs.append(r)

    # ---- worlds
    worlds: dict[str, dict] = {}
    for r in runs:
        key = json.dumps([r["version"], r["scratch"], r["_flat"]], sort_keys=True, default=str)
        w = worlds.setdefault(key, {"version": r["version"], "scratch": r["scratch"],
                                    "comparable": r["comparable"], "diff": r["diff"],
                                    "label": world_label(r["diff"]), "years": r["years"],
                                    "n0": r["n0"], "runs": []})
        w["runs"].append(r)
    world_list = sorted(worlds.values(), key=lambda w: (w["scratch"], w["label"], w["version"] or ""))
    used = set()
    for w in world_list:
        wid = w["label"] + ("" if w["comparable"] else f" [{w['version']}]") + (" (scratch)" if w["scratch"] else "")
        base, i = wid, 2
        while wid in used:
            wid, i = f"{base} #{i}", i + 1
        used.add(wid)
        w["id"] = wid
        w["runs"].sort(key=lambda r: (r["seed"] is None, r["seed"], r["id"]))
        w["typical"] = typical_run(w["runs"], s["typical_min_runs"])
        w["n_seeds"] = len(w["runs"])
        w["bytes"] = sum(r["bytes"] for r in w["runs"])
        w["knobs"] = sorted(k for k in w["diff"] if k not in ("sim.years", "sim.n0"))
        w["headline"] = {k: _stat([(r["summary"] or {}).get(k) for r in w["runs"]]) for k in s["headline"]}
        for r in w["runs"]:
            r["world"] = wid
            r["typical"] = r["id"] == w["typical"]

    # ---- experiments (comparable, non-scratch worlds only)
    live = [w for w in world_list if w["comparable"] and not w["scratch"]]
    experiments: dict[tuple, dict] = {}
    other, baselines = [], []
    for w in live:
        n = len(w["knobs"])
        if n == 0:
            baselines.append(w)
        elif n <= s["max_knobs"]:
            key = (w["version"], w["years"], w["n0"], tuple(w["knobs"]))
            e = experiments.setdefault(key, {"knobs": list(w["knobs"]), "years": w["years"], "n0": w["n0"],
                                             "version": w["version"], "worlds": [], "reference": None})
            e["worlds"].append(w["id"])
        else:
            other.append(w["id"])
    exp_list = []
    for e in experiments.values():
        ref = next((b for b in baselines if (b["years"], b["n0"]) == (e["years"], e["n0"])), None)
        if ref is not None:
            e["reference"] = ref["id"]
            e["worlds"].insert(0, ref["id"])
        e["label"] = " × ".join(e["knobs"]) + f" · {_fmt(e['years'])} years · N0 = {_fmt(e['n0'])}"
        e["id"] = e["label"]
        exp_list.append(e)
    exp_list.sort(key=lambda e: e["label"])

    older = [r for r in runs if not r["comparable"]]
    for r in runs:
        r.pop("_flat", None)
    for w in world_list:
        w["runs"] = [r["id"] for r in w["runs"]]
    return {
        "version": version,
        "runs": {r["id"]: r for r in runs},
        "worlds": {w["id"]: w for w in world_list},
        "experiments": exp_list,
        "baselines": [b["id"] for b in baselines],
        "other_worlds": other,
        "scratch": [w["id"] for w in world_list if w["scratch"] and w["comparable"]],
        "older": {"n_runs": len(older), "bytes": sum(r["bytes"] for r in older),
                  "runs": [r["id"] for r in older]},
        "bytes_total": sum(r["bytes"] for r in runs),
    }


def json_safe(obj):
    """NaN and infinities become null (docs/APP.md 3)."""
    if isinstance(obj, float):
        return obj if math.isfinite(obj) else None
    if isinstance(obj, dict):
        return {k: json_safe(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [json_safe(v) for v in obj]
    if isinstance(obj, np.generic):
        return json_safe(obj.item())
    return obj
