"""A household's year (Z5, docs/APP.md 9.3, MODEL.md A9.1): the inside of a house.

`household(...)` returns every year of one household at once: its money as the two bars of the money
board, its members with what they did, its shadow price of money, and one sentence per year. Runs made
before the flows were logged give what they have (earned, food, comfort) and `closed: false`.
`saved(...)` is the coins each home of the island kept that year, for its tooltip.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

from ..scenes import n_

FLOWS = ("hh_start_year", "hh_inherited_year", "hh_brought_year", "hh_food_minors_year", "hh_tuition_year",
         "hh_given_year", "hh_minors")
HOUSE = ("money_hh", "hh_income_year", "hh_food_year", "hh_comfort_year", "lambda_mean")
PERSON = ("id", "sex", "age", "H_mean", "effort_mean", "care_mean", "wage_mean", "school")
WORDS = ["nobody", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"]


def _columns(run_dir) -> set[str]:
    return set(pq.read_schema(Path(run_dir) / "yearly.parquet").names)


def saved(run_dir, years: list[int], homes: list[list]) -> list[list] | None:
    """Per year, m1 - m0 of each home shown (aligned with `homes`); None when the run did not log it."""
    if not {"hh_start_year", "money_hh"} <= _columns(run_dir):
        return None
    shown = sorted({h[0] for hs in homes for h in hs})
    t = pq.read_table(Path(run_dir) / "yearly.parquet", columns=["year", "hh", "money_hh", "hh_start_year"],
                      filters=[("hh", "in", shown)]) if shown else None
    if t is None:
        return [[] for _ in years]
    s = dict(zip(zip(t["year"].to_pylist(), t["hh"].to_pylist()),
                 (t["money_hh"].to_numpy() - t["hh_start_year"].to_numpy()).round(1).tolist()))
    return [[s.get((yr, h[0])) for h in hs] for yr, hs in zip(years, homes)]


def sentence(year: int, n: int, name: str, v: dict, closed: bool) -> str:
    """One year in one sentence, from the bars' numbers."""
    who = f"{name}, alone," if n == 1 else f"the {WORDS[n] if n < len(WORDS) else n} of them"
    spent = v["food"] + v["comfort"] + v.get("tuition", 0.0)
    s = f"In year {year} {who} earned {n_(v['earned'])} coins"
    if not closed:
        return s + f" and spent {n_(v['food'])} on food and {n_(v['comfort'])} on comfort."
    extra = [f"inherited {n_(v['inherited'])}"] if v["inherited"] >= 0.5 else []
    if v["brought"] >= 0.5:
        extra.append(f"got {n_(v['brought'])} brought in by someone")
    extra.append(f"spent {n_(spent)}")
    if v["given"] >= 0.5:
        extra.append(f"gave {n_(v['given'])} to a child who left")
    kept = v["left"] - v["start"]
    end = "ended with as much as they started with" if abs(kept) < 0.5 else \
        f"ended with {n_(abs(kept))} {'more' if kept > 0 else 'less'} than they started with"
    return s + ", " + ", ".join(extra) + f" and {end}."


def household(run_dir, settings: dict, hid: int) -> dict:
    from .people import base
    hid = int(hid)
    have = _columns(run_dir)
    if not {"hh", "hh_income_year", "hh_food_year", "hh_comfort_year"} <= have:
        raise LookupError("This run did not log what its households earned and spent.")
    closed = set(FLOWS) | {"money_hh"} <= have
    cols = ["year", "hh", *(c for c in HOUSE + PERSON + FLOWS if c in have)]
    t = pq.read_table(Path(run_dir) / "yearly.parquet", columns=cols, filters=[("hh", "=", hid)])
    if t.num_rows == 0:
        raise KeyError(hid)
    y = {c: t[c].to_numpy() for c in cols}
    b = base(run_dir, settings)
    r2 = lambda v: round(float(v), 2)  # noqa: E731
    out = []
    for yr in np.unique(y["year"]).tolist():
        rows = np.flatnonzero(y["year"] == yr)
        rows = rows[np.argsort(-y["age"][rows], kind="stable")]
        g = lambda c, rows=rows: float(y[c][rows[0]])  # noqa: E731 - the same for every member
        v = {"earned": g("hh_income_year"), "food": g("hh_food_year"), "comfort": g("hh_comfort_year")}
        if closed:
            v |= {"start": g("hh_start_year"), "inherited": g("hh_inherited_year"), "brought": g("hh_brought_year"),
                  "tuition": g("hh_tuition_year"), "given": g("hh_given_year"), "left": g("money_hh"),
                  "minors": g("hh_food_minors_year")}
            came = [("start", "had", v["start"]), ("earned", "earned", v["earned"]),
                    ("inherited", "inherited", v["inherited"]), ("brought", "brought in", v["brought"])]
            went = [("food_minors", "children's food", v["minors"]), ("food_adults", "adults' food", max(0.0, v["food"] - v["minors"])),
                    ("comfort", "comfort", v["comfort"]), ("tuition", "school", v["tuition"]), ("given", "given", v["given"]),
                    ("left", "left", v["left"])]
        else:
            came = [("earned", "earned", v["earned"])]
            went = [("food", "food", v["food"]), ("comfort", "comfort", v["comfort"])]
        members = []
        for i in rows.tolist():
            pid = int(y["id"][i])
            m = {"id": pid, "name": b.name(pid), "sex": int(y["sex"][i]), "age": int(y["age"][i])}
            for key, c in (("H", "H_mean"), ("effort", "effort_mean"), ("care", "care_mean"), ("wage", "wage_mean")):
                m[key] = None if c not in y or not np.isfinite(y[c][i]) else round(float(y[c][i]), 3)
            m["school"] = int(y["school"][i]) if "school" in y else 0
            members.append(m)
        part = lambda ps: [{"id": k, "label": w, "value": r2(x)} for k, w, x in ps]  # noqa: E731
        out.append({"year": int(yr), "n": len(members), "family": b.names.surname(members[0]["id"]),
                    "say": sentence(int(yr), len(members), members[0]["name"].split(" ")[0], v, closed),
                    "came": part(came), "went": part(went), "members": members,
                    "children_cost": r2(v["minors"] + v["tuition"]) if closed else None,
                    "lam": round(g("lambda_mean"), 4) if "lambda_mean" in y else None})
    years = [r["year"] for r in out]
    totals = [max(1e-9, sum(p["value"] for p in r["went"])) for r in out]
    strip = [{"id": p["id"], "label": p["label"], "share": [round(r["went"][k]["value"] / tot, 4) for r, tot in zip(out, totals)]}
             for k, p in enumerate(out[0]["went"])]
    return {"id": hid, "closed": closed, "years": out, "strip": {"years": years, "parts": strip},
            "lam": {"x": years, "xlabel": "year", "ylabel": "λ, yearly mean", "topic": "money",
                    "series": [{"label": "λ", "y": [r["lam"] for r in out], "role": "main"}]},
            "note": ("The two bars are equally long: every coin is counted where it moves (MODEL.md A9.1). Goods are not in "
                     "it, only money. Comfort is shared, so it is not split between children and adults." if closed else
                     "This run was made before savings, school, gifts and the children's food were logged. Its houses show only "
                     "what was earned and what went to food and comfort; a new run shows the whole year.")}
