"""P4, the relation explorer of My workbench (docs/ANALYSIS.md "P4", APP.md 9.9, M10): any logged or
derived column against another, for a group of people and a span of years, binned with clustered
errors (analysis/relations.py). Reads yearly.parquet (only the columns it needs) and caches answers.

  columns(run_dir)  -> {topics: [{topic, title, columns: [{id, title, unit, household}]}], groups, years, presets}
  relation(...)     -> {title, xlabel, ylabel, xlog, x, y, lo, hi, n, people, slope: {b, se, z, say}, other?, note}
"""
from __future__ import annotations

import threading
from collections import OrderedDict
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

from .. import notions as N

GROUPS = {"everyone": "everyone", "adults": "adults aged 18 to 64", "children": "children under 18",
          "retired": "people aged 65 and over", **{f"wealth_{k}": f"the {w} fifth by wealth" for k, w in
                                                   zip(range(1, 6), ("poorest", "second", "middle", "fourth", "richest"))},
          "women": "women", "men": "men"}
YEARS = {"burn": "after the burn-in", "window": "the years up to the shared year", "all": "all the years"}
PRESETS = [
    {"id": "engel", "title": "The Engel curve", "x": "income_pc", "y": "food_share", "group": "everyone",
     "say": "Richer households spend a smaller share on food."},
    {"id": "money_happiness", "title": "Money and happiness", "x": "money_pc", "y": "H_mean", "group": "adults",
     "say": "Does more money per member come with more happiness?"},
    {"id": "effort_lambda", "title": "Effort against the value of money", "x": "lambda_mean", "y": "effort_mean",
     "group": "adults", "say": "Workers whose coin is worth more work harder."},
    {"id": "effort_rank", "title": "Effort against wealth rank", "x": "wealth_rank", "y": "effort_mean",
     "group": "adults", "say": "Do the poor work harder than the rich?"},
]
CACHE_SIZE = 64
_cache: OrderedDict = OrderedDict()
_lock = threading.Lock()


def known(col: str) -> bool:
    return col in N.COLUMNS or col in N.DERIVED


def meta_columns(run_dir) -> list[str]:
    from .years import meta_columns as mc
    return mc(run_dir)


def available(run_dir) -> list[str]:
    cols = set(meta_columns(run_dir))
    out = [c for c in N.COLUMNS if c in cols]
    out += [d for d, spec in N.DERIVED.items() if all(c in cols for c in spec[4])]
    return out


def title_unit(col: str) -> tuple[str, str]:
    if col in N.DERIVED:
        return N.DERIVED[col][0], N.DERIVED[col][1]
    return N.COLUMNS[col][0], N.COLUMNS[col][1]


def columns(run_dir) -> dict:
    """GET /api/relation/columns: every column the explorer can draw, by topic, and the choices."""
    groups = {t: [] for t in N.TOPICS}
    for c in available(run_dir):
        title, unit = title_unit(c)
        groups[N.column_topic(c)].append({"id": c, "title": title, "unit": unit, "household": c in N.HOUSEHOLD,
                                          "derived": N.DERIVED[c][3] if c in N.DERIVED else None})
    have = set(available(run_dir))
    return {"topics": [{"topic": t, "title": N.TOPIC_TITLES[t], "columns": cs} for t, cs in groups.items() if cs],
            "groups": [{"id": k, "label": v} for k, v in GROUPS.items()],
            "years": [{"id": k, "label": v} for k, v in YEARS.items()],
            "presets": [p for p in PRESETS if p["x"] in have and p["y"] in have]}


# ---------------------------------------------------------------- the observations
def read(run_dir, cols: set[str]) -> dict[str, np.ndarray]:
    path = Path(run_dir) / "yearly.parquet"
    if not path.exists():
        raise FileNotFoundError(path)
    need = set()
    for c in cols:
        need |= set(N.DERIVED[c][4]) if c in N.DERIVED else {c}
    need |= {"year", "id", "hh", "age"}
    names = pq.read_schema(path).names
    t = pq.read_table(path, columns=[c for c in need if c in names])
    y = {c: t.column(c).to_numpy() for c in t.column_names}
    if "money_pc" in y:
        y["money_pc"] = np.where(np.abs(y["money_pc"]) < 1e-9, 0.0, y["money_pc"])
    return y


def derive(y: dict, col: str) -> np.ndarray:
    """A logged column, or a derived one by its formula (notions.DERIVED, ANALYSIS.md P4)."""
    if col == "food_share":
        f, c = y["hh_food_year"].astype(float), y["hh_comfort_year"].astype(float)
        tot = f + c
        return np.where(tot > 0, f / np.where(tot > 0, tot, 1), np.nan)
    if col == "income_pc":
        n = y["n_hh"].astype(float)
        return np.where(n > 0, y["hh_income_year"] / np.where(n > 0, n, 1), np.nan)
    if col in ("wealth_pc", "wealth_rank"):
        w = y["money_pc"].astype(float) + y.get("K_pc", np.zeros(len(y["year"]))).astype(float)
        if col == "wealth_pc":
            return w
        from load import within_group_rank
        return within_group_rank(w, y["year"])
    return np.asarray(y[col], float)


def in_group(y: dict, group: str, settings: dict) -> np.ndarray:
    sm = settings["summary"]
    age = np.asarray(y["age"], float)
    adult, retire = float(sm["adult_age"]), float(sm["retire_age"])
    if group == "everyone":
        return np.ones(age.size, bool)
    if group == "adults":
        return (age >= adult) & (age < retire)
    if group == "children":
        return age < adult
    if group == "retired":
        return age >= retire
    if group in ("women", "men"):
        if "sex" not in y:
            raise LookupError("This run did not log the sex of people.")
        return np.asarray(y["sex"]) == (0 if group == "women" else 1)
    if group.startswith("wealth_"):
        k = int(group[-1])
        r = derive(y, "wealth_rank")
        return np.minimum((r * 5).astype(int), 4) + 1 == k
    raise ValueError(group)


def in_years(y: dict, years: str, burn: float, year, window: int) -> np.ndarray:
    yr = np.asarray(y["year"])
    if years == "all":
        return np.ones(yr.size, bool)
    if years == "window":
        last = int(yr.max()) if year in (None, "") else int(float(year))
        return (yr > last - window) & (yr <= last)
    if years == "burn":
        return yr >= burn
    raise ValueError(years)


def _compute(run_dir, x: str, yc: str, group: str, years: str, year, settings: dict, burn: float) -> dict:
    import relations as R  # analysis/relations.py
    cols = {x, yc} | ({"wealth_pc"} if group.startswith("wealth_") else set()) | ({"sex"} if group in ("women", "men") else set())
    y = read(run_dir, cols)
    s = settings["relation"]
    keep = in_group(y, group, settings) & in_years(y, years, burn, year, int(s["window"]))
    X, Y = derive(y, x)[keep], derive(y, yc)[keep]
    household = x in N.HOUSEHOLD and yc in N.HOUSEHOLD
    if household:                                    # one observation per household-year: its first member
        hh, yr = np.asarray(y["hh"])[keep], np.asarray(y["year"])[keep]
        _, first = np.unique(np.stack([yr, hh], 1), axis=0, return_index=True)
        X, Y, cluster = X[first], Y[first], hh[first]
    else:
        cluster = np.asarray(y["id"])[keep]
    ok = np.isfinite(X) & np.isfinite(Y)
    X, Y, cluster = X[ok], Y[ok], cluster[ok]
    log = R.log_axis(X, float(s["log_ratio"]), int(s["bins"]))
    return {"curve": R.binned(X, Y, cluster, int(s["bins"]), log), "slope": R.slope(X, Y, cluster, log), "log": log,
            "household": household, "n": int(X.size)}


def cached(run_dir, key: tuple, fn):
    path = Path(run_dir) / "yearly.parquet"
    k = (str(run_dir), path.stat().st_mtime if path.exists() else 0) + key
    with _lock:
        if k in _cache:
            _cache.move_to_end(k)
            return _cache[k]
    v = fn()
    with _lock:
        _cache[k] = v
        while len(_cache) > CACHE_SIZE:
            _cache.popitem(last=False)
    return v


def relation(run_dir, x: str, yc: str, group: str, years: str, settings: dict, burn: float, year=None,
             other_dir=None, other_burn: float | None = None) -> dict:
    """GET /api/relation: y against x for a group in a span of years (ANALYSIS.md P4)."""
    for c in (x, yc):
        if not known(c):
            raise KeyError(c)
    if group not in GROUPS:
        raise ValueError(group)
    if years not in YEARS:
        raise ValueError(years)
    have = set(available(run_dir))
    for c in (x, yc):
        if c not in have:
            raise LookupError(f"This run did not log {title_unit(c)[0].lower()}.")
    yr_key = year if years == "window" else None
    r = cached(run_dir, (x, yc, group, years, yr_key), lambda: _compute(run_dir, x, yc, group, years, year, settings, burn))
    xt, xu = title_unit(x)
    yt, yu = title_unit(yc)
    c, sl = r["curve"], r["slope"]
    if sl["b"] is None:
        say = "Too few observations for a slope."
    elif r["log"]:
        say = (f"Each doubling of {xt.lower()} adds {sl['b'] * np.log(2):+.3g} to {yt.lower()}"
               + (f" (z = {sl['z']:+.1f})." if sl["z"] is not None else "."))
    else:
        say = (f"Each unit of {xt.lower()} adds {sl['b']:+.3g} to {yt.lower()}"
               + (f" (z = {sl['z']:+.1f})." if sl["z"] is not None else "."))
    unit = "household-years" if r["household"] else "person-years"
    note = (f"{r['n']:,}".replace(",", " ") + f" {unit} of {GROUPS[group]}, {YEARS[years]}, in {len(c['x'])} bins of equal count of "
            f"{xt.lower()}{' (log axis)' if r['log'] else ''}; each dot is the bin's mean with a band of ± 1.96 "
            f"standard errors, counting each {'household' if r['household'] else 'person'} once (clustered), "
            f"not each year.")
    out = {"title": f"{yt} against {xt.lower()}", "x_id": x, "y_id": yc, "group": group, "years": years,
           "xlabel": f"{xt} ({xu})" if xu else xt, "ylabel": f"{yt} ({yu})" if yu else yt, "xlog": r["log"],
           "x": N.clean(c["x"]), "y": N.clean(c["y"]), "lo": N.clean(c["lo"]), "hi": N.clean(c["hi"]),
           "n": [int(v) for v in c["n"]], "people": [int(v) for v in c["people"]],
           "slope": {"b": sl["b"], "se": sl["se"], "z": sl["z"], "say": say}, "note": note}
    if other_dir is not None:
        o = cached(other_dir, (x, yc, group, years, yr_key),
                   lambda: _compute(other_dir, x, yc, group, years, year, settings, other_burn or burn))
        out["other"] = {"x": N.clean(o["curve"]["x"]), "y": N.clean(o["curve"]["y"]),
                        "lo": N.clean(o["curve"]["lo"]), "hi": N.clean(o["curve"]["hi"])}
    return out
