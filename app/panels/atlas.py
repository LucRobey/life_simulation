"""B9, the Atlas (docs/APP.md 9.5): one number of summary.json along one knob (M15) or over two (M16), a world per value.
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


def _default(default_config=None) -> dict:
    return flatten(yaml.safe_load(Path(default_config or ROOT / "config" / "default.yaml").read_text(encoding="utf-8")))


def maps(cat: dict, default_config=None) -> list[dict]:
    """[{id, label, knobs: [x, y], default: [x, y], xs, ys, years, n0, worlds: {(x, y): world id}}]: two knobs, every value a
    number. The map's edges (one knob at its default) are worlds of the one-knob experiments of the same years and N0."""
    default, out = _default(default_config), []
    for e in cat["experiments"]:
        if len(e["knobs"]) != 2 or not all(_number(default.get(k)) for k in e["knobs"]):
            continue
        at = {w: tuple(cat["worlds"][w]["diff"].get(k, default[k]) for k in e["knobs"]) for w in e["worlds"]}
        if not all(_number(v) for xy in at.values() for v in xy):
            continue
        start = tuple(float(default[k]) for k in e["knobs"])
        xs, ys = (sorted({float(xy[i]) for xy in at.values()} | {start[i]}) for i in (0, 1))
        for o in cat["experiments"]:
            if (o["version"], o["years"], o["n0"]) == (e["version"], e["years"], e["n0"]) and len(o["knobs"]) == 1 and o["knobs"][0] in e["knobs"]:
                at |= {w: tuple(cat["worlds"][w]["diff"].get(k, default[k]) for k in e["knobs"]) for w in o["worlds"]}
        worlds = {(float(x), float(y)): w for w, (x, y) in at.items() if _number(x) and _number(y) and x in xs and y in ys}
        out.append({"id": e["id"], "label": e["label"], "knobs": list(e["knobs"]), "default": list(start), "xs": xs, "ys": ys,
                    "years": e["years"], "n0": e["n0"], "worlds": worlds})
    return out


def _first(e: dict) -> tuple:
    """The room opens on the one-knob line with the most worlds, then by name; maps after the lines."""
    return ("knobs" in e, -len(e["worlds"]), e["label"])


def experiments(cat: dict, default_config=None) -> list[dict]:
    """[{id, label, knob, default, worlds: [(x, world id)] by x}]: one knob, every value a number, two values or more."""
    default, out = _default(default_config), []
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
    ids = exp["worlds"].values() if "knobs" in exp else [w for _, w in exp["worlds"]]
    found = {k for w in ids for r in _runs(cat, w) for k, v in r["summary"].items()
             if k not in NOT_OBSERVABLE and _number(v)}
    head = [k for k in settings["catalog"]["headline"] if k in found]
    rest = sorted(found - set(head), key=lambda k: SUMMARY_LABELS.get(k, k))
    return [{"key": k, "label": SUMMARY_LABELS.get(k, k.replace("_", " ")), "topic": TOPIC_OF.get(k, "money")} for k in head + rest]


def room(cat: dict, settings: dict, exp_id: str | None = None, outcome: str | None = None, default_config=None) -> dict:
    """GET /api/atlas. KeyError: no such experiment or outcome; LookupError: nothing to draw yet."""
    from atlas import moved, tips, twist
    exps = experiments(cat, default_config) + maps(cat, default_config)
    if not exps:
        raise LookupError("No experiment yet: build worlds that differ by one number or two.")
    exp = next((e for e in exps if e["id"] == exp_id), None) if exp_id else min(exps, key=_first)
    if exp is None:
        raise KeyError(exp_id)
    outs = outcomes(cat, exp, settings)
    if not outs:
        raise LookupError("None of this experiment's worlds has a finished run yet.")
    out = next((o for o in outs if o["key"] == outcome), None) if outcome else outs[0]
    if out is None:
        raise KeyError(outcome)
    need, cfg = int(settings["compare"]["min_seeds"]), settings["atlas"]

    def point(wid: str) -> tuple[list[float], dict]:
        w = cat["worlds"][wid]
        seeds = [{"run": r["id"], "seed": r["seed"], "y": float(r["summary"][out["key"]])}
                 for r in _runs(cat, wid) if _number(r["summary"].get(out["key"]))]
        ys = [s["y"] for s in seeds]
        return ys, {"world": wid, "label": w["label"], "sealed": bool(w.get("sealed")), "typical": w["typical"],
                    "n": len(ys), "few": len(ys) < need, "seeds": seeds,
                       "mean": float(np.mean(ys)) if ys else None, "sd": float(np.std(ys, ddof=1)) if len(ys) > 1 else None,
                       "headline": [] if w.get("sealed") else
                       [{"label": SUMMARY_LABELS.get(k, k)} | (_stat([r["summary"].get(k) for r in _runs(cat, wid)]) or {"mean": None, "sd": None})
                        for k in settings["catalog"]["headline"]]}

    body = {"experiments": [{"id": e["id"], "label": e["label"]} for e in exps], "experiment": exp["id"], "outcomes": outs,
            "outcome": out["key"], "label": out["label"], "topic": out["topic"], "min_seeds": need}
    if "knobs" in exp:
        cells, grid = [], []
        for y in exp["ys"]:
            grid.append([])
            for x in exp["xs"]:
                wid = exp["worlds"].get((x, y))
                ys, p = point(wid) if wid else ([], {"world": None, "label": None, "sealed": False, "typical": None, "n": 0,
                                                     "few": True, "seeds": [], "mean": None, "sd": None, "headline": []})
                grid[-1].append(ys)
                cells.append({"x": x, "y": y, "missing": wid is None, "default": [x, y] == exp["default"]} | p)
        m = twist(grid, need)
        return body | {"kind": "map", "knobs": exp["knobs"], "xs": exp["xs"], "ys": exp["ys"], "default": exp["default"],
                       "cells": cells, "years": exp["years"], "n0": exp["n0"],
                       "spread": m["spread"], "twist": m["twist"], "luck": m["luck"],
                       "alone": None if m["twist"] is None else [m["cols"], m["rows"]]}
    points, values = [], []
    for x, wid in exp["worlds"]:
        ys, p = point(wid)
        values.append(ys)
        points.append({"x": x, "default": x == exp["default"]} | p)
    m = moved(values, need)
    return body | {"kind": "line", "knob": exp["knob"], "points": points, **m,
            "tips": tips([x for x, _ in exp["worlds"]], values, m["spread"], need, int(cfg["tip_values"]), float(cfg["tip_spreads"]))}


def telescope(cat: dict, default_config=None) -> dict | None:
    """The scene object on the shore of A new world, when there is an experiment to look at."""
    if not (experiments(cat, default_config) or maps(cat, default_config)):
        return None
    return {"id": "atlas", "kind": "telescope", "label": "The atlas", "tip": "What one rule, or two together, do to the world",
            "sheet": {"title": "The atlas", "claim": "One rule, turned little by little: a world for each value, and the line through them. Or two rules at once: a map.",
                      "note": "Pick a number to follow. Click a world to walk into it."},
            "opens": {"depth": "room"}}
