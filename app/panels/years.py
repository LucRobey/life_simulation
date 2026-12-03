"""The years (M4, docs/APP.md 8.3 B1 and B2, LAYOUT.md 4.3): series over the run's years.

A series id is either a headline number of the year (`HEADLINES`, from the digest's
yearly_totals) or "col:<column>", a logged column of yearly.parquet summarised each year by its
median and its 10-90 % band (from the digest's yearly_quantiles). A board is
{id, title, topic, unit, x, xlabel, ylabel, series: [{label, y, role}], band: {lo, hi} | None,
split, note}; role = "main", "also" (a second line, dashed) or "poor" / "rich" (the wealth fifths).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from .. import notions as N
from ..scenes import FIFTHS, _quantiles

# id: (title, topic, unit, [(label, totals column)], note)
HEADLINES = {
    "pop": ("People alive", "body", "people", [("people alive", "pop")], "Counted on the last day of each year."),
    "births": ("Births per year", "family", "births a year", [("births", "births")], "Summed over each year."),
    "deaths": ("Deaths per year", "body", "deaths a year", [("all deaths", "deaths"), ("of hunger", "deaths_starvation")],
               "Summed over each year; the dashed line counts the deaths of hunger."),
    "age_death": ("Age at death", "body", "years", [("mean age at death", "age_death_mean"), ("median", "age_death_median")],
                  "Age of the people who died that year; the dashed line is the median."),
    "p_food": ("Food price", "body", "coins for a day of food", [("food price", "p_food")],
               "Mean price over the days of each year (the rule Food price)."),
    "gini_wealth": ("Inequality of wealth (Gini)", "money", "0 = equal, 1 = one person owns all",
                    [("Gini of wealth", "gini_wealth"), ("Gini of money alone", "gini_money")],
                    "Wealth = money + possessions per household member, over everyone alive; the dashed line counts money alone."),
    "diploma_share": ("Adults with a diploma", "learning", "share of people aged 25 and over",
                      [("share with a diploma", "diploma_share")], "Secondary or higher, among people aged 25 and over."),
    "couples": ("Couples and households", "family", "count", [("couples", "n_couples"), ("households", "n_households")],
                "Counted on the last day of each year; the dashed line counts households."),
}
MEAN_ONLY = {"sex", "edu", "school"}      # columns whose median says little: shown by their mean, no band

# The places of the island: id, label, series ids (the first is shown first), what it tells.
PLACES = [
    ("bakery", "The bakery", ["p_food"], "The price of a day of food, year after year. The more mouths, the dearer the bread."),
    ("manor", "The richest house", ["gini_wealth"], "How unequal the village is. Everybody started with the same house."),
    ("graveyard", "The graveyard", ["age_death", "deaths"], "How old people were when they died, and how many died of hunger."),
    ("square", "The square", ["col:H_mean"], "How happy people are: the middle of the village and its spread."),
    ("school", "The school", ["diploma_share", "col:edu"], "How many grown-ups went to school long enough for a diploma."),
    ("market", "The market", ["col:wage_mean", "col:lambda_mean"], "What a day of work pays, and how much one more coin is worth to a household."),
    ("nursery", "The nursery", ["births", "col:n_children"], "How many children are born each year, and how many each person has had."),
]


def series_ids(meta_columns: list[str]) -> list[str]:
    """Every series of a run: the headline numbers, then each logged column the registry knows."""
    return list(HEADLINES) + [f"col:{c}" for c in N.COLUMNS if c in meta_columns]


def title_of(sid: str) -> tuple[str, str, str]:
    """(title, topic, unit) of a series id."""
    if sid in HEADLINES:
        h = HEADLINES[sid]
        return h[0], h[1], h[2]
    col = sid.removeprefix("col:")
    title, unit, _ = N.COLUMNS[col]
    return title, N.column_topic(col), unit


def series(run_dir, sid: str, split: bool = False) -> dict:
    """The board of one series (panel B1 for a headline number, B2 for a logged column)."""
    import digest  # analysis/digest.py
    if sid in HEADLINES:
        title, topic, unit, cols, note = HEADLINES[sid]
        t = digest.read_totals(run_dir)
        missing = [c for _, c in cols if c not in t]
        if missing:
            raise LookupError("This run's digest is older than the app: compute it again.")
        out = [{"label": lab, "y": N.clean(t[c]), "role": "main" if i == 0 else "also"} for i, (lab, c) in enumerate(cols)]
        return {"id": sid, "title": title, "topic": topic, "unit": unit, "x": t["year"].astype(int).tolist(),
                "xlabel": "year", "ylabel": unit, "series": out, "band": None, "split": False, "note": note}
    col = sid.removeprefix("col:")
    if col not in N.COLUMNS:
        raise KeyError(sid)
    title, topic, unit = title_of(sid)
    q = _quantiles(run_dir, columns=[col])
    if not len(q["year"]):
        raise LookupError(f"This run did not log {title.lower()}.")
    mean_only = col in MEAN_ONLY

    def line(group, field):
        m = q["group"] == group
        years, vals = q["year"][m].astype(int), q[field][m].astype(float)
        o = np.argsort(years)
        return years[o], vals[o]

    years, mid = line("all", "mean" if mean_only else "q50")
    out = [{"label": ("mean" if mean_only else "median"), "y": N.clean(mid), "role": "main"}]
    band = None
    if not mean_only:
        _, lo = line("all", "q10")
        _, hi = line("all", "q90")
        band = {"lo": N.clean(lo), "hi": N.clean(hi), "label": "middle 80 %"}
    if split:
        for g, role in ((1, "poor"), (5, "rich")):
            ys, v = line(f"wealth_{g}", "mean" if mean_only else "q50")
            full = dict(zip(ys.tolist(), v.tolist()))
            out.append({"label": FIFTHS[g - 1], "y": N.clean([full.get(y, np.nan) for y in years]), "role": role})
    note = (f"Mean of everyone alive each year." if mean_only else
            "Median of everyone alive each year; the band holds the middle 80 % (from the 10th to the 90th percentile).")
    if split:
        note += " The two thin lines follow the poorest and the richest fifth (by money + possessions per member)."
    return {"id": sid, "title": title, "topic": topic, "unit": unit, "x": years.tolist(), "xlabel": "year",
            "ylabel": unit, "series": out, "band": band, "split": True, "note": note}


def notice_board(meta_columns: list[str]) -> list[dict]:
    """Every series of the run, by topic (the notice board's list): {topic, title, items}."""
    groups = {t: [] for t in N.TOPICS}
    for sid in series_ids(meta_columns):
        title, topic, unit = title_of(sid)
        groups[topic].append({"label": title, "value": unit, "series": sid})
    return [{"topic": t, "title": N.TOPIC_TITLES[t], "items": items} for t, items in groups.items() if items]


def meta_columns(run_dir) -> list[str]:
    import json
    path = Path(run_dir) / "digest" / "meta.json"
    return json.loads(path.read_text(encoding="utf-8")).get("columns", []) if path.exists() else []
