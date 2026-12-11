"""B9, the Atlas (docs/APP.md 9.5, M15): one number of summary.json along one knob, a world per value.
The math is analysis/atlas.py. Takes the SEALED catalog (App.catalog()), so a sealed world has no numbers here."""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import yaml

from .. import ROOT
from ..catalog import NOT_OBSERVABLE, _stat, flatten
from .seeds import SUMMARY_LABELS

TOPICS = {"money": ("mean_p_food", "median_lambda", "gini_money", "gini_wealth", "top10_share"),
          "body": ("starvation_share", "hunger_share", "food_share", "deaths_per_year"),
          "mind": ("mean_H", "share_H_below_half", "mean_effort"),
          "family": ("pop_final", "pop_mean", "growth_rate", "births_per_year", "n_pairs", "rank_corr_parent_child", "lambda2"),
          "learning": ("edu_share",)}
TOPIC_OF = {k: t for t, keys in TOPICS.items() for k in keys}


def _number(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def experiments(cat: dict, default_config=None) -> list[dict]:
    """[{id, label, knob, default, worlds: [(x, world id)] by x}]: one knob, every value a number, two values or more."""
    default = flatten(yaml.safe_load(Path(default_config or ROOT / "config" / "default.yaml").read_text(encoding="utf-8")))
    out = []
    for e in cat["experiments"]:
        if len(e["knobs"]) != 1:
            continue
        knob = e["knobs"][0]
        ws = [(cat["worlds"][w]["diff"].get(knob, default.get(knob)), w) for w in e["worlds"]]
        if len(ws) >= 2 and all(_number(x) for x, _ in ws):
            start = default.get(knob)
            out.append({"id": e["id"], "label": e["label"], "knob": knob, "default": float(start) if _number(start) else None,
                        "worlds": sorted((float(x), w) for x, w in ws)})
    return out


def _runs(cat: dict, wid: str) -> list[dict]:
    """A world's finished runs, by seed."""
    return [r for r in (cat["runs"][i] for i in cat["worlds"][wid]["runs"]) if r["summary"] and not r["failed"]]


def outcomes(cat: dict, exp: dict, settings: dict) -> list[dict]:
    found = {k for _, w in exp["worlds"] for r in _runs(cat, w) for k, v in r["summary"].items()
             if k not in NOT_OBSERVABLE and _number(v)}
    head = [k for k in settings["catalog"]["headline"] if k in found]
    rest = sorted(found - set(head), key=lambda k: SUMMARY_LABELS.get(k, k))
    return [{"key": k, "label": SUMMARY_LABELS.get(k, k.replace("_", " ")), "topic": TOPIC_OF.get(k, "money")} for k in head + rest]


def room(cat: dict, settings: dict, exp_id: str | None = None, outcome: str | None = None, default_config=None) -> dict:
    """GET /api/atlas. KeyError: no such experiment or outcome; LookupError: nothing to draw yet."""
    from atlas import moved, tips
    exps = experiments(cat, default_config)
    if not exps:
        raise LookupError("No experiment with one knob yet: build worlds that differ by one number.")
    exp = next((e for e in exps if e["id"] == exp_id), None) if exp_id else exps[0]
    if exp is None:
        raise KeyError(exp_id)
    outs = outcomes(cat, exp, settings)
    if not outs:
        raise LookupError("None of this experiment's worlds has a finished run yet.")
    out = next((o for o in outs if o["key"] == outcome), None) if outcome else outs[0]
    if out is None:
        raise KeyError(outcome)
    need, cfg = int(settings["compare"]["min_seeds"]), settings["atlas"]
    points, values = [], []
    for x, wid in exp["worlds"]:
        w = cat["worlds"][wid]
        seeds = [{"run": r["id"], "seed": r["seed"], "y": float(r["summary"][out["key"]])}
                 for r in _runs(cat, wid) if _number(r["summary"].get(out["key"]))]
        ys = [s["y"] for s in seeds]
        values.append(ys)
        points.append({"x": x, "world": wid, "label": w["label"], "sealed": bool(w.get("sealed")), "typical": w["typical"],
                       "default": x == exp["default"], "n": len(ys), "few": len(ys) < need, "seeds": seeds,
                       "mean": float(np.mean(ys)) if ys else None, "sd": float(np.std(ys, ddof=1)) if len(ys) > 1 else None,
                       "headline": [] if w.get("sealed") else
                       [{"label": SUMMARY_LABELS.get(k, k)} | (_stat([r["summary"].get(k) for r in _runs(cat, wid)]) or {"mean": None, "sd": None})
                        for k in settings["catalog"]["headline"]]})
    m = moved(values, need)
    return {"experiments": [{"id": e["id"], "label": e["label"]} for e in exps], "experiment": exp["id"], "knob": exp["knob"],
            "outcomes": outs, "outcome": out["key"], "label": out["label"], "topic": out["topic"], "points": points,
            "min_seeds": need, **m,
            "tips": tips([x for x, _ in exp["worlds"]], values, m["spread"], need, int(cfg["tip_values"]), float(cfg["tip_spreads"]))}


def telescope(cat: dict, default_config=None) -> dict | None:
    """The scene object on the shore of A new world, when there is an experiment to look at."""
    n = len(experiments(cat, default_config))
    if not n:
        return None
    return {"id": "atlas", "kind": "telescope", "label": "The atlas", "tip": "What one rule does to the world",
            "sheet": {"title": "The atlas", "claim": "One rule, turned little by little: a world for each value, and the line through them.",
                      "note": "Pick a number to follow. Click a world to walk into it."},
            "opens": {"depth": "room"}}
