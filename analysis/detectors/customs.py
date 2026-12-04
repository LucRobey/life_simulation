"""Customs that changed over generations (docs/ANALYSIS.md P7, APP.md 9.9): one card per custom of
digest/customs.parquet whose trend has |z| >= digest.z_flag. Verdict-free: the card's verdict is
"custom" (never a flag; the findings list gives it the chip "Customs"), its word "a change over
generations"."""
from __future__ import annotations

import numpy as np

from customs import CUSTOMS

from .cards import card, signed

NAME, VERSION = "customs", 1
WORD = "a change over generations"


def say(cid: str, slope: float, z: float, first: float, last: float, unit: str) -> str:
    way = "rises" if slope > 0 else "falls"
    return (f"{CUSTOMS[cid][0]} {way} by {abs(slope):.3g} {unit} per generation "
            f"({first:.3g} in the first window, {last:.3g} in the last; z = {signed(z)}).")


def detect(tables: dict, settings: dict) -> list[dict]:
    t = tables.get("customs")
    if t is None or not len(t.get("custom", [])):
        return []
    s = settings["digest"]
    flag, L = float(s["z_flag"]), float(s["gen_years"])
    cards = []
    for cid, (title, unit, topic, units, what) in CUSTOMS.items():
        m = t["custom"] == cid
        tr = m & (t["k"] == -1)
        if not tr.any():
            continue
        z, slope, se = (float(t[c][tr][0]) for c in ("z", "slope", "se_slope"))
        if not np.isfinite(z) or abs(z) < flag:
            continue
        w = m & (t["k"] >= 0)
        vals, frm, n = t["value"][w], t["from"][w], t["n"][w]
        text = (say(cid, slope, z, vals[0], vals[-1], unit) +
                f" The value is the {what}, one per unit ({units}) in each window of {L:g} years; "
                f"{len(vals)} windows, {int(n.sum())} {units}. The trend is a weighted least-squares line "
                f"over the windows (weights 1/se²): {signed(slope, 4)} ± {se:.2g} per generation.")
        cards.append(card(NAME, VERSION, cid, verdict="custom", title=f"{title}: {WORD}", text=text,
                          why=f"Every custom of ANALYSIS.md P7 is measured on every run; a card is written when its "
                              f"trend over generations has |z| ≥ {flag:g}. It says a change, not a verdict: "
                              f"no prediction was written for it.",
                          score=min(1.0, abs(z) / (2 * flag)) * 0.9, notions=["children"] if topic == "family" else ["gifts"],
                          lens="P7", shape="customBoard",
                          data={"custom": cid, "topic": topic, "word": WORD, "z": z, "slope": slope, "se": se,
                                "unit": unit, "windows": [{"from": float(a), "value": float(v)} for a, v in zip(frm, vals)]},
                          links=[{"panel": "P7", "args": {"custom": cid}}]))
    return cards
