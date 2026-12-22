"""Every prediction written before coding (MODEL.md C5, A11, ANALYSIS.md) with its verdict: one card
per test, read from digest/hypotheses.parquet (MODEL.md C5.6, app milestone M7). A test with two
parts gets one card: supported when both parts are, refuted when either is (hypotheses.combine)."""
from __future__ import annotations

import json

import numpy as np

from hypotheses import NULL_TESTS, PREDICTIONS, combine

from .cards import card, signed

NAME, VERSION = "hypotheses", 1
SOURCE_SAY = {"MODEL C5": "MODEL.md C5", "A11 love": "MODEL.md A11 (love)", "ANALYSIS": "ANALYSIS.md"}
PART_LABEL = {"AN.1a": "a · by wealth", "AN.1b": "b · by need", "C5.1a": "α", "C5.1b": "δ", "C5.4a": "a · couples", "C5.4b": "b · mobility", "A11.4a": "β_wealth",
              "A11.4b": "β_wage", "A11.5a": "β_happy", "A11.5b": "β_similar", "AN.5a": "a · Engel", "AN.5b": "b · concave",
              "AN.6a": "a · rich", "AN.6b": "b · unhappy"}
NOTIONS = {"C5.1": ["genes", "gifts", "children"], "C5.2": ["genes", "love"], "C5.3": ["genes", "love", "gifts"],
           "C5.4": ["mobility", "love"], "C5.6a": ["children"], "C5.6b": ["happiness", "love"], "C5.6c": ["children", "wage"],
           "A11.1": ["love", "genes"], "A11.2": ["love"], "A11.3": ["love", "genes"], "A11.4": ["love", "genes"],
           "A11.5": ["love", "genes"], "A11.6": ["love", "children"], "AN.1": ["effort", "spending"], "AN.2": ["skill"],
           "AN.3": ["school", "hunger"], "AN.4": ["school", "mobility"], "AN.5": ["spending", "happiness", "hunger"],
           "AN.6": ["happiness", "comfort"], "AN.7": ["happiness", "love"], "AN.9": ["love", "hunger"]}


def test_z(parts: list[dict], verdict: str, null: bool) -> float | None:
    """The z the board shows for a whole test: the largest |z| for a "no effect" test; otherwise the
    part that decides (the strongest refuting part, else the weakest part)."""
    zs = [p for p in parts if p["z"] is not None and np.isfinite(p["z"])]
    if not zs:
        return None
    if null:
        return max(zs, key=lambda p: abs(p["z"]))["z"]
    if verdict == "refuted":
        return max((p for p in zs if p["verdict"] == "refuted"), key=lambda p: abs(p["z"]))["z"]
    return min(zs, key=lambda p: abs(p["z"]))["z"]


def detect(tables: dict, settings: dict) -> list[dict]:
    t = tables.get("hypotheses")
    if t is None or not len(t.get("id", [])):
        return []
    flag = float(settings["digest"]["z_flag"])
    cards = []
    for tid, source, number, prediction, topic, waits in PREDICTIONS:
        m = np.flatnonzero(t["test"] == tid)
        if not m.size:
            continue
        parts = []
        for i in m:
            z = float(t["z"][i])
            parts.append({"id": str(t["id"][i]), "part": str(t["part"][i]), "label": PART_LABEL.get(str(t["id"][i]), number),
                          "e": float(t["e"][i]), "se": float(t["se"][i]), "z": z if np.isfinite(z) else None,
                          "n": int(t["n"][i]), "verdict": str(t["verdict"][i]), "word": str(t["word"][i]),
                          "text": str(t["text"][i]), "gene": str(t["gene"][i]), "detail": json.loads(str(t["detail"][i]))})
        null = tid in NULL_TESTS
        v = combine([p["verdict"] for p in parts])
        word = "within drift" if null and v == "supported" else v
        z = test_z(parts, v, null)
        wait = next((str(t["waits"][i]) for i in m if str(t["waits"][i])), "")
        text = " ".join((f"{p['label']}: " if len(parts) > 1 else "") + p["text"] for p in parts)
        if v == "not testable yet" and wait:
            text = f"Not testable yet: it waits for {wait}." + (f" {text}" if tid == "C5.3" else "")
        if tid == "AN.1" and [p["verdict"] for p in parts] == ["refuted", "supported"]:
            text += (" The two parts disagree because of character: discipline raises effort and wealth together, so "
                     "between people the rich work more, while need makes each person work more.")
        if tid == "AN.6":
            text += (" The rest of the sentence is not tested: comparing people need neighbours to compare with, and "
                     "warmth is read by no rule, so \"simple, warm people\" cannot differ.")
        if tid == "C5.1":
            text += " The second half (lines with α ≈ 0 die out) needs the lineage of every founder: it waits for The people (M8)."
        why = (f"Prediction {number} of {SOURCE_SAY[source]}, tested on every run (MODEL.md C5.6): "
               + (f"a \"no effect\" prediction, supported (within drift) when every |Z| < {flag:g}." if null else
                  f"supported when z ≥ {flag:g}, refuted when z ≤ −{flag:g}, undecided between."))
        gene = next((p["gene"] for p in parts if p["gene"]), "")
        title = prediction
        if z is not None:
            text += f" Verdict: {word} (z = {signed(z)} against ±{flag:g})."
        data = {"test": tid, "source": source, "number": number, "prediction": prediction, "topic": topic,
                "word": word, "z": z, "flag": flag, "waits": wait, "parts": parts}
        if gene:
            data["gene"] = gene
        cards.append(card(NAME, VERSION, tid, verdict=v, title=title, text=text, why=why,
                          score=0.0 if z is None or v == "not testable yet" else min(1.0, abs(z) / (2 * flag)),
                          notions=NOTIONS.get(tid, []), lens="P6", shape="zBars" if z is not None else None,
                          data=data, links=[{"panel": "P6", "args": {"test": tid}}]))
    return cards
