"""The years (M4, docs/APP.md 8.3 B1 and B2, LAYOUT.md 4.3): series over the run's years.

A series id is either a headline number of the year (`HEADLINES`, from the digest's
yearly_totals) or "col:<column>", a logged column of yearly.parquet summarised each year by its
median and its 10-90 % band (from the digest's yearly_quantiles). A board is
{id, title, topic, unit, x, xlabel, ylabel, series: [{label, y, role}], band: {lo, hi} | None,
split, note}; role = "main", "also" (a second line, dashed), "group" (a split's groups, with k and of).

M10 (APP.md 9.9): B4 splits a logged column by group (split = rich_poor | fifths | age | sex: each
group a series {label, y, role: "group", k, of});
B3 `dist` is a column's distribution year after year (digest/yearly_hist.parquet). The seeds and
the compared world (B8) are added by app/panels/seeds.py.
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
    """(title, topic, unit) of a series id ("mean:<column>" is the column's mean, the year bar's hill)."""
    if sid in HEADLINES:
        h = HEADLINES[sid]
        return h[0], h[1], h[2]
    col = sid.removeprefix("col:").removeprefix("mean:")
    title, unit, _ = N.COLUMNS[col]
    return title, N.column_topic(col), unit


SPLITS = ("none", "rich_poor", "fifths", "age", "sex")
OLDER = "This run's digest is older than the app: compute it again."


def split_name(value) -> str:
    """The split asked by the page: the old split=1 (or true) is rich_poor; anything unknown is none."""
    if value in ("1", "true", True):
        return "rich_poor"
    return value if value in SPLITS else "none"


def age_labels(cuts) -> list[str]:
    """[18, 40, 65] -> ["0 to 17", "18 to 39", "40 to 64", "65 and over"]."""
    cuts = [int(c) for c in cuts]
    lows = [0] + cuts
    return [f"{a} to {b - 1}" for a, b in zip(lows, cuts)] + [f"{cuts[-1]} and over"]


def split_groups(split: str, age_cuts) -> list[tuple[str, str, str]]:
    """[(digest group, label, role)] of a split, in the order of their rank k."""
    if split == "rich_poor":
        return [("wealth_1", FIFTHS[0], "group"), ("wealth_5", FIFTHS[4], "group")]
    if split == "fifths":
        return [(f"wealth_{g}", FIFTHS[g - 1], "group") for g in range(1, 6)]
    if split == "age":
        return [(f"age_{k + 1}", f"aged {lab}", "group") for k, lab in enumerate(age_labels(age_cuts))]
    if split == "sex":
        return [("sex_0", "women", "group"), ("sex_1", "men", "group")]
    return []


SPLIT_NOTE = {"rich_poor": " The two thin lines follow the poorest and the richest fifth (by money + possessions per member).",
              "fifths": " The five lines follow the wealth fifths (money + possessions per member), light for the poorest, dark for the richest.",
              "age": " The lines follow the age groups, light for the youngest, dark for the oldest.",
              "sex": " The two lines follow women and men."}


def series(run_dir, sid: str, split="none", age_cuts=(18, 40, 65)) -> dict:
    """The board of one series (panel B1 for a headline number, B2 for a logged column); a logged
    column may be split by group (B4)."""
    split = split_name(split) if not isinstance(split, bool) else ("rich_poor" if split else "none")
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
    col = sid.removeprefix("col:").removeprefix("mean:")
    if col not in N.COLUMNS:
        raise KeyError(sid)
    title, topic, unit = title_of(sid)
    q = _quantiles(run_dir, columns=[col])
    if not len(q["year"]):
        raise LookupError(f"This run did not log {title.lower()}.")
    mean_only = col in MEAN_ONLY or sid.startswith("mean:")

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
    groups = split_groups(split, age_cuts)
    if groups and not any((q["group"] == g).any() for g, _, _ in groups):
        raise LookupError(OLDER)
    for k, (g, label, role) in enumerate(groups):
        ys, v = line(g, "mean" if mean_only else "q50")
        full = dict(zip(ys.tolist(), v.tolist()))
        out.append({"label": label, "y": N.clean([full.get(y, np.nan) for y in years]), "role": role,
                    "k": k + 1, "of": len(groups)})
    note = (f"Mean of everyone alive each year." if mean_only else
            "Median of everyone alive each year; the band holds the middle 80 % (from the 10th to the 90th percentile).")
    note += SPLIT_NOTE.get(split, "")
    return {"id": sid, "title": title, "topic": topic, "unit": unit, "x": years.tolist(), "xlabel": "year",
            "ylabel": unit, "series": out, "band": band, "split": True, "group_split": split,
            "splits": list(SPLITS), "note": note}


# ---------------------------------------------------------------- B3: a column's distribution, year after year
DIST_GROUPS = ("all", "sex_0", "sex_1")
DIST_WHO = {"all": "everyone alive", "sex_0": "the women alive", "sex_1": "the men alive"}


def dist(run_dir, column: str, group: str = "all") -> dict:
    """B3 (ANALYSIS.md): the share of people in each bin of the column's run-wide edges, every year,
    with the exact zeros and the people outside the edges apart, and the year's median (B2's)."""
    import digest  # analysis/digest.py
    if column not in N.COLUMNS:
        raise KeyError(column)
    if group not in DIST_GROUPS:
        raise ValueError(group)
    meta = digest.read_meta(run_dir)
    if int(meta.get("digest_version", 0)) < 6 or not (Path(run_dir) / "digest" / "yearly_hist.parquet").exists():
        raise LookupError(OLDER)
    e = meta["hist"].get(column)
    if e is None:
        raise LookupError(f"This run did not log {N.COLUMNS[column][0].lower()}.")
    title, topic, unit = title_of(f"col:{column}")
    h = digest.read_hist(run_dir, column, group)
    B = max(len(e["edges"]) - 1, 0)
    C = np.column_stack([h[f"c{b}"] for b in range(B)]).astype(float) if B else np.zeros((len(h["year"]), 0))
    total = C.sum(1) + h["zero"] + h["below"] + h["above"]
    div = np.where(total > 0, total, 1.0)
    q = _quantiles(run_dir, columns=[column], group=group)
    med = dict(zip(q["year"].astype(int).tolist(), q["q50"].astype(float).tolist()))
    years = h["year"].astype(int).tolist()
    values = e.get("values")
    axis = ("one bar per value" if values else "on a log axis (equal steps of ln)" if e["log"] else "equal steps")
    note = (f"Each strip is one year: the share of {DIST_WHO[group]} in each bin of {title.lower()}, "
            f"{axis}, the same bins every year (from the run's 0.5 % to 99.5 % quantiles). "
            f"Exactly 0 has its own cell; the few beyond the edges are counted apart. The peg is the year's median.")
    return {"id": f"col:{column}", "column": column, "group": group, "title": title, "topic": topic, "unit": unit,
            "log": bool(e["log"]), "edges": [float(x) for x in e["edges"]], "values": values, "years": years,
            "shares": [N.clean(r) for r in np.round(C / div[:, None], 5)], "zero": N.clean(np.round(h["zero"] / div, 5)),
            "outside": [N.clean(r) for r in np.round(np.column_stack([h["below"] / div, h["above"] / div]), 5)],
            "n": total.astype(int).tolist(), "q50": N.clean([med.get(y, np.nan) for y in years]), "note": note}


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
