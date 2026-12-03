"""Prediction 5 of MODEL.md C5: the character with the most descendants is not the happiest
(test in C5.5, read from digest/winners.parquet)."""
from __future__ import annotations

import numpy as np

from selection import overlap

from .cards import card

NAME, VERSION = "winners", 1


def spearman(t: dict, a: str, b: str) -> float:
    k = (t["kind"] == "spearman") & (t["a"] == a) & (t["b"] == b)
    return float(t["value"][k][0]) if k.any() else float("nan")


def detect(tables: dict, settings: dict) -> list[dict]:
    s = settings["digest"]
    t = tables["winners"]
    q, same = float(s["winners_top"]), float(s["winners_same"])
    base = dict(notions=["genes", "happiness", "children"], lens="P3", shape="dotWhisker",
                why="Prediction 5 of the model (MODEL.md C5), tested on every run.",
                links=[{"panel": "P3", "args": {}}])
    if not len(t["kind"]):
        return [card(NAME, VERSION, "c5_5", verdict="not testable yet", score=0.0,
                     title="Are the people with the most descendants the happiest? Not testable yet",
                     text=f"Fewer than {s['min_cohort']} people were born after the burn-in early enough for "
                          f"their children to reach 18.", data={}, **base)]
    n, m = int(t["n"][0]), int(t["m"][0])
    o_h, o_w = overlap(t, "descendants", "happiness"), overlap(t, "descendants", "wealth")
    rho = spearman(t, "descendants", "happiness")
    ok = o_h < same
    title = ("The people with the most descendants are not the happiest" if ok else
             "The people with the most descendants are also the happiest")
    text = (f"Of the {m} people with the most children who reached 18 (the top {q * 100:.0f} % of {n}), "
            f"{o_h * 100:.0f} % are also among the {q * 100:.0f} % happiest; {q * 100:.0f} % would be by chance, "
            f"{same * 100:.0f} % would refute the prediction. Rank correlation over everyone: ρ = {rho:.2f}. "
            f"With the richest: {o_w * 100:.0f} % overlap.")
    return [card(NAME, VERSION, "c5_5", verdict="supported" if ok else "refuted", title=title, text=text,
                 score=float(np.clip(abs(o_h - same) / same, 0, 1)),
                 data={"n": n, "m": m, "overlap_happiness": o_h, "overlap_wealth": o_w, "chance": q,
                       "spearman_happiness": rho, "refute_at": same}, **base)]
