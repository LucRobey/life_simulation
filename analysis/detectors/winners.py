"""Prediction 5 of MODEL.md C5: the character with the most descendants is not the happiest
(test in C5.5, read from digest/winners.parquet): the overlap of the two winner groups against
chance, judged by the z-rule of C5.6."""
from __future__ import annotations

import numpy as np

from hypotheses import verdict
from selection import overlap

from .cards import card, signed

NAME, VERSION = "winners", 2


def spearman(t: dict, a: str, b: str) -> float:
    k = (t["kind"] == "spearman") & (t["a"] == a) & (t["b"] == b)
    return float(t["value"][k][0]) if k.any() else float("nan")


def overlap_se(t: dict) -> float:
    k = t["kind"] == "overlap"
    return float(t["se"][k][0]) if k.any() else float("nan")


def detect(tables: dict, settings: dict) -> list[dict]:
    s = settings["digest"]
    t = tables["winners"]
    q, flag = float(s["winners_top"]), float(s["z_flag"])
    base = dict(notions=["genes", "happiness", "children"], lens="P3", shape="dotWhisker",
                why=f"Prediction 5 of the model (MODEL.md C5), tested on every run (MODEL.md C5.5): the share of "
                    f"winners in common against chance, supported when z ≥ {flag:g}, refuted when z ≤ −{flag:g}, "
                    f"undecided between.",
                links=[{"panel": "P3", "args": {}}])
    if not len(t["kind"]):
        return [card(NAME, VERSION, "c5_5", verdict="not testable yet", score=0.0,
                     title="Are the people with the most descendants the happiest? Not testable yet",
                     text=f"Fewer than {s['min_cohort']} people were born after the burn-in early enough for "
                          f"their children to reach 18.", data={"z": None}, **base)]
    n, m = int(t["n"][0]), int(t["m"][0])
    chance = float(t["chance"][t["kind"] == "overlap"][0])
    o_h, o_w = overlap(t, "descendants", "happiness"), overlap(t, "descendants", "wealth")
    rho = spearman(t, "descendants", "happiness")
    se = overlap_se(t)
    e = chance - o_h                                     # the prediction says e > 0 (fewer in common than chance)
    z = e / se if se > 0 else float("nan")
    v = verdict(z, flag) if np.isfinite(z) else "undecided"
    title = {"supported": "The people with the most descendants are less often the happiest than chance",
             "refuted": "The people with the most descendants are more often the happiest than chance",
             "undecided": "Are the people with the most descendants the happiest? This run cannot tell"}[v]
    text = (f"Of the {m} people with the most children who reached 18 (the top {q * 100:.0f} % of {n}), "
            f"{o_h * 100:.0f} % are also among the {q * 100:.0f} % happiest; {chance * 100:.0f} % would be by chance "
            f"(± {se * 100:.1f} %). Rank correlation over everyone: ρ = {rho:.2f}. "
            f"With the richest: {o_w * 100:.0f} % overlap. Verdict: {v} (z = {signed(z)} against ±{flag:g}).")
    return [card(NAME, VERSION, "c5_5", verdict=v, title=title, text=text,
                 score=min(1.0, abs(z) / (2 * flag)) if np.isfinite(z) else 0.0,
                 data={"n": n, "m": m, "overlap_happiness": o_h, "overlap_wealth": o_w, "chance": chance,
                       "spearman_happiness": rho, "e": e, "se": se, "z": z if np.isfinite(z) else None,
                       "flag": flag}, **base)]
