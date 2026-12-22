"""Precomputed series of one run, written once at the end of the run (docs/APP.md 1, 8.5).

    python analysis/digest.py runs/<run_id> [...]    -> runs/<run_id>/digest/

The app's panels read the digest, never the full yearly table (reading a 300-year table takes
about 0.5 s and 160 MB, and each panel would redo the same group-bys). First part (milestone M0):

  digest/yearly_quantiles.parquet   one row per (year, group, column):
      year, group, column, n, mean, q10, q50, q90   (quantile names follow config/app.yaml)
      group = "all", or "wealth_1" (poorest fifth) ... "wealth_5" (richest fifth), where a
      person's fifth is the within-year rank of money_pc + K_pc (the same wealth as gini_wealth).
  digest/yearly_totals.parquet      one row per year (digest v3, M4), the headline numbers:
      from daily.parquet: pop, n_households, n_couples (on the year's last day); births, deaths,
          deaths_starvation (sums over the year's days); p_food (mean over the year's days);
      from yearly.parquet: gini_wealth, gini_money (Gini of money_pc + K_pc and of money_pc over
          everyone alive, as in summary.py); diploma_share (share of people aged edu_age or more
          with a diploma, edu >= 1);
      from events.parquet: age_death_mean, age_death_median (age of the year's deaths).
      A number that cannot be computed (no source column, no death that year) is NaN.
  digest/genes.parquet, gradients.parquet, people.parquet, winners.parquet   (digest v4, M5):
      the genes generation by generation (Price split, z, drift funnel, pooled Z), the joint
      Lande-Arnold gradients, one row per person, the winners by criterion (MODEL.md C1.1, C5.5);
      written by analysis/selection.py, whose doc lists the columns.
  digest/hypotheses.parquet         (digest v5, M7): one row per prediction's test or part (MODEL.md C5.6):
      effect e, se, z = e / se, verdict; written by analysis/hypotheses.py, whose doc lists the columns.
      digest v7: the rows AN.6a and AN.6b (rich but unhappy), read from people.parquet.
      digest v8: the row AN.1 becomes AN.1a (unchanged) and AN.1b (effort on need within one life).
      digest v9: the row AN.2 is tested (what is left of a diploma's skill lead).
  digest/insights.json              {detectors: {name: version}, cards: [...]}: the findings, one card
      each, written by the detectors of analysis/detectors/ (format in detectors/cards.py, APP.md 8.5).
  digest/lenses.parquet, lenses_members.parquet, lenses_homes.parquet, lenses_people.parquet
      (digest v5, M7b): the lenses of The years, three classes per measure with their moves,
      arrivals and departures over everyone, and the followed households (docs/ANALYSIS.md
      "Lenses"); written by analysis/lenses.py, whose doc lists the columns.
  digest v6 (M10, docs/ANALYSIS.md "The years and the findings, rest"):
      yearly_quantiles.parquet gains the groups age_1..age_4 (age cut at digest.age_groups) and
          sex_0 (women), sex_1 (men);
      digest/yearly_hist.parquet    one row per (column, group, year), group = all | sex_0 | sex_1:
          zero, below, above, c0..c<B-1> (people counted; B = digest.hist_bins). The edges are one set
          per column for the whole run (meta.json "hist": {column: {lo, hi, log, edges, values}}): see hist_edges;
      digest/customs.parquet        the customs over generations (analysis/customs.py);
      mobility.json gains the IGE, the rank-rank curve and the eigenvalues (analysis/mobility.py).
  digest/lives.parquet              (M21, docs/ANALYSIS.md "The pattern search"): one row per whole life, its facts
      (analysis/patterns.py). It has its own version in its metadata: a digest without it stays valid, and the
      pattern room adds the file. Absent when the yearly table lacks a column (a very old run).
  digest/meta.json                  digest_version, groups, columns, quantiles, age_groups, hist_bins, hist.

Later parts add files here.
"""
from __future__ import annotations

import json
import os
import sys
import warnings
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).parent))
from load import Run, gini, within_group_rank  # noqa: E402
from settings import app_settings  # noqa: E402

DIGEST_VERSION = 9
NOT_SERIES = {"year", "id", "hh", "partner", "mother", "father", "age_exact"}


def qname(q: float) -> str:
    return f"q{round(q * 100):d}"


def wealth_group(y: dict, k: int) -> np.ndarray:
    """1..k: within-year wealth group of each yearly row (1 = poorest)."""
    r = within_group_rank(y["money_pc"] + y.get("K_pc", 0.0), y["year"])
    return np.minimum((r * k).astype(int), k - 1) + 1


def group_names(k: int, age_groups=None, sexes: bool = False) -> list[str]:
    """The groups of yearly_quantiles: all, wealth_1..k, then (digest v6) age_1..age_<len+1>, sex_0, sex_1."""
    names = ["all"] + [f"wealth_{g}" for g in range(1, k + 1)]
    if age_groups is not None:
        names += [f"age_{a}" for a in range(1, len(age_groups) + 2)]
    if sexes:
        names += ["sex_0", "sex_1"]
    return names


def group_codes(y: dict, k: int, age_groups=None) -> dict[str, np.ndarray]:
    """Per yearly row: its wealth group (1..k), age group (1..len+1: age below the first cut is 1) and sex."""
    out = {"wealth": wealth_group(y, k)}
    if age_groups is not None and "age" in y:
        out["age"] = np.searchsorted(np.asarray(age_groups, float), np.asarray(y["age"], float), side="right") + 1
    if "sex" in y:
        out["sex"] = np.asarray(y["sex"])
    return out


def yearly_quantiles(y: dict, quantiles, k: int, age_groups=None) -> dict[str, np.ndarray]:
    cols = [c for c in y if c not in NOT_SERIES and np.issubdtype(np.asarray(y[c]).dtype, np.number)]
    M = np.column_stack([np.asarray(y[c], dtype=float) for c in cols])
    codes = group_codes(y, k, age_groups)
    names = group_names(k, age_groups if "age" in codes else None, "sex" in codes)
    years = np.asarray(y["year"])
    order = np.argsort(years, kind="mergesort")
    cut = np.flatnonzero(np.diff(years[order])) + 1
    out = {"year": [], "group": [], "column": [], "n": [], "mean": []}
    for q in quantiles:
        out[qname(q)] = []

    def select(rows, name):
        if name == "all":
            return rows
        kind, v = name.rsplit("_", 1)
        return rows[codes[kind][rows] == int(v)]

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)        # all-NaN slices -> NaN
        for rows in np.split(order, cut):
            yr = int(years[rows[0]])
            for name in names:
                sel = select(rows, name)
                if sel.size == 0:
                    continue
                X = M[sel]
                Q = np.nanquantile(X, quantiles, axis=0)
                n = np.isfinite(X).sum(axis=0)
                out["year"] += [yr] * len(cols)
                out["group"] += [name] * len(cols)
                out["column"] += cols
                out["n"] += n.tolist()
                out["mean"] += np.nanmean(X, axis=0).tolist()
                for qi, q in enumerate(quantiles):
                    out[qname(q)] += Q[qi].tolist()
    return {k_: np.asarray(v) for k_, v in out.items()}, cols, names


# ---------------------------------------------------------------- B3: distributions moving (digest v6)
def hist_edges(x, bins: int, q_range=(0.005, 0.995), log_ratio: float = 20) -> dict:
    """One set of edges for a column over the whole run (ANALYSIS.md B3). Exact zeros are kept apart,
    so the edges come from the finite non-zero values: a column with at most `bins` distinct integer
    values gets one bin per value (`values`, edges halfway between them); otherwise lo, hi = the
    run's q_range quantiles, bins equal in ln c when every value is positive, hi / lo > log_ratio and the
    median would fall in the first equal bin,
    else equal in c. -> {lo, hi, log, edges, values}."""
    x = np.asarray(x, float)
    v = x[np.isfinite(x) & (x != 0)]
    if v.size == 0:
        return {"lo": None, "hi": None, "log": False, "edges": [], "values": None}
    u = np.unique(v)
    if u.size <= bins and np.all(u == np.round(u)):
        mids = (u[1:] + u[:-1]) / 2
        edges = np.r_[u[0] - 0.5, mids, u[-1] + 0.5]
        return {"lo": float(edges[0]), "hi": float(edges[-1]), "log": False, "edges": edges.tolist(),
                "values": u.tolist()}
    lo, mid, hi = (float(q) for q in np.quantile(v, [q_range[0], 0.5, q_range[1]]))
    if hi <= lo:
        hi = lo + 1.0
    log = bool(v.min() > 0 and lo > 0 and hi / lo > log_ratio and mid < lo + (hi - lo) / bins)
    edges = np.exp(np.linspace(np.log(lo), np.log(hi), bins + 1)) if log else np.linspace(lo, hi, bins + 1)
    return {"lo": lo, "hi": hi, "log": log, "edges": edges.tolist(), "values": None}


def hist_slots(x, e: dict, bins: int) -> np.ndarray:
    """Slot of each value: 0..bins-1 a bin, bins = exactly zero, bins+1 below lo, bins+2 above hi,
    -1 not finite."""
    x = np.asarray(x, float)
    out = np.full(x.size, -1, dtype=np.int64)
    fin = np.isfinite(x)
    out[fin & (x == 0)] = bins
    if not e["edges"]:
        return out
    edges = np.asarray(e["edges"])
    nb = len(edges) - 1
    rest = fin & (x != 0)
    below, above = rest & (x < edges[0]), rest & (x > edges[-1])
    out[below], out[above] = bins + 1, bins + 2
    inside = rest & ~below & ~above
    xi = x[inside]
    if e["log"]:
        k = np.floor((np.log(xi) - np.log(edges[0])) / (np.log(edges[-1]) - np.log(edges[0])) * nb)
    else:
        k = np.searchsorted(edges, xi, side="right") - 1
    out[inside] = np.clip(k, 0, nb - 1).astype(np.int64)
    return out


HIST_GROUPS = ("all", "sex_0", "sex_1")


def yearly_hist(y: dict, cols: list[str], bins: int, q_range=(0.005, 0.995), log_ratio: float = 20):
    """digest/yearly_hist.parquet (ANALYSIS.md B3): per column, group and year, the people counted in
    each bin of the column's run-wide edges, at exactly zero, below lo and above hi. -> (table, edges)."""
    years = np.asarray(y["year"]).astype(int)
    uy, yi = np.unique(years, return_inverse=True)
    sex = np.asarray(y["sex"]) if "sex" in y else None
    groups = [g for g in HIST_GROUPS if g == "all" or sex is not None]
    S = bins + 3
    out = {"column": [], "group": [], "year": [], "zero": [], "below": [], "above": []}
    for k in range(bins):
        out[f"c{k}"] = []
    edges = {}
    for c in cols:
        x = np.asarray(y[c], float)
        e = hist_edges(x, bins, q_range, log_ratio)
        edges[c] = e
        slot = hist_slots(x, e, bins)
        for g in groups:
            keep = slot >= 0
            if g != "all":
                keep &= sex == int(g[-1])
            n = np.bincount(yi[keep] * S + slot[keep], minlength=uy.size * S).reshape(uy.size, S)
            out["column"] += [c] * uy.size
            out["group"] += [g] * uy.size
            out["year"] += uy.tolist()
            out["zero"] += n[:, bins].tolist()
            out["below"] += n[:, bins + 1].tolist()
            out["above"] += n[:, bins + 2].tolist()
            for k in range(bins):
                out[f"c{k}"] += n[:, k].tolist()
    table = {k: np.asarray(v, dtype=str if k in ("column", "group") else np.int64) for k, v in out.items()}
    return table, edges


def read_hist(run_dir, column: str, group: str = "all") -> dict:
    """One column and group of digest/yearly_hist.parquet as {field: array}, sorted by year."""
    t = pq.read_table(Path(run_dir) / "digest" / "yearly_hist.parquet",
                      filters=[("column", "=", column), ("group", "=", group)])
    d = {c: t.column(c).to_numpy(zero_copy_only=False) for c in t.column_names}
    o = np.argsort(d["year"], kind="mergesort")
    return {k: v[o] for k, v in d.items()}


def read_meta(run_dir) -> dict:
    path = Path(run_dir) / "digest" / "meta.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


TOTALS = ("births", "deaths", "deaths_starvation")
LAST_DAY = ("n_households", "n_couples")
NEW_IN_V3 = ("n_households", "n_couples", "p_food", "gini_wealth", "gini_money", "diploma_share",
             "age_death_mean", "age_death_median")


def _by_year(keys, values, years, fn) -> np.ndarray:
    """fn(values of one year) for each year of `years` (NaN when the year has none)."""
    keys = np.asarray(keys)
    values = np.asarray(values, dtype=float)
    order = np.argsort(keys, kind="mergesort")
    k, v = keys[order], values[order]
    out = np.full(len(years), np.nan)
    for i, yr in enumerate(years):
        a, b = np.searchsorted(k, yr, "left"), np.searchsorted(k, yr, "right")
        if b > a:
            out[i] = fn(v[a:b])
    return out


def yearly_totals(daily: dict, yearly: dict | None = None, events: dict | None = None,
                  edu_age: float = 25) -> dict[str, np.ndarray]:
    """The headline numbers of each whole year (floor of the daily year): see the module doc."""
    yr = np.floor(np.asarray(daily["year"], dtype=float)).astype(int)
    years, first = np.unique(yr, return_index=True)
    last = np.r_[first[1:], yr.size] - 1
    n_days = np.diff(np.r_[first, yr.size])
    nan = np.full(len(years), np.nan)
    out = {"year": years, "pop": np.asarray(daily["pop"])[last].astype(int)}
    for c in TOTALS:
        out[c] = np.add.reduceat(np.asarray(daily[c], dtype=float), first).astype(int)
    for c in LAST_DAY:
        out[c] = np.asarray(daily[c], dtype=float)[last] if c in daily else nan
    out["p_food"] = (np.add.reduceat(np.asarray(daily["p_food"], dtype=float), first) / n_days
                     if "p_food" in daily else nan)
    if yearly is not None and "money_pc" in yearly:
        y_years = np.asarray(yearly["year"]).astype(int)
        money = np.asarray(yearly["money_pc"], dtype=float)
        wealth = money + np.asarray(yearly.get("K_pc", 0.0), dtype=float)
        out["gini_wealth"] = _by_year(y_years, wealth, years, gini)
        out["gini_money"] = _by_year(y_years, money, years, gini)
        if "edu" in yearly and "age" in yearly:
            grown = np.asarray(yearly["age"], dtype=float) >= edu_age
            out["diploma_share"] = _by_year(y_years[grown], np.asarray(yearly["edu"])[grown] >= 1, years, np.mean)
        else:
            out["diploma_share"] = nan
    else:
        out["gini_wealth"] = out["gini_money"] = out["diploma_share"] = nan
    if events is not None and len(events.get("type", [])):
        dead = np.asarray(events["type"]) == "death"
        e_years = np.floor(np.asarray(events["year"], dtype=float)[dead]).astype(int)
        ages = np.asarray(events["value"], dtype=float)[dead]
        out["age_death_mean"] = _by_year(e_years, ages, years, np.mean)
        out["age_death_median"] = _by_year(e_years, ages, years, np.median)
    else:
        out["age_death_mean"] = out["age_death_median"] = nan
    return out


def version(run_dir) -> int:
    """The digest_version of a run's digest (0 when there is none)."""
    path = Path(run_dir) / "digest" / "meta.json"
    return int(json.loads(path.read_text(encoding="utf-8")).get("digest_version", 1)) if path.exists() else 0


def read_totals(run_dir) -> dict[str, np.ndarray]:
    """digest/yearly_totals.parquet, or (no file) its daily numbers pop, births and deaths from daily.parquet."""
    path = Path(run_dir) / "digest" / "yearly_totals.parquet"
    if path.exists():
        t = pq.read_table(path)
    else:
        t = pq.read_table(Path(run_dir) / "daily.parquet", columns=["year", "pop", *TOTALS])
        out = yearly_totals({c: t.column(c).to_numpy() for c in t.column_names})
        return {k: out[k] for k in ("year", "pop", *TOTALS)}
    return {c: t.column(c).to_numpy() for c in t.column_names}


def write_mobility(run: Run, out_dir: Path, settings: dict | None = None) -> Path:
    """digest/mobility.json: the parent -> child wealth fifth matrix per era of the children's birth
    years and for the whole run, with lambda_2, -1/ln lambda_2 and the rank slope (analysis/mobility.py)."""
    import mobility
    path = Path(out_dir) / "mobility.json"
    path.write_text(json.dumps(mobility.compute(run, settings or app_settings()), indent=1), encoding="utf-8")
    return path


def write(run_dir, settings: dict | None = None) -> Path:
    s = (settings or app_settings())["digest"]
    run = Run(run_dir)
    out_dir = Path(run_dir) / "digest"
    out_dir.mkdir(exist_ok=True)
    table, cols, groups = yearly_quantiles(run.yearly, list(s["quantiles"]), int(s["wealth_groups"]),
                                           list(s["age_groups"]))
    pq.write_table(pa.table(table), out_dir / "yearly_quantiles.parquet")
    bins = int(s["hist_bins"])
    hist, edges = yearly_hist(run.yearly, cols, bins, tuple(s["hist_range"]), float(s["hist_log_ratio"]))
    pq.write_table(pa.table(hist), out_dir / "yearly_hist.parquet")
    events = run.events if (Path(run_dir) / "events.parquet").exists() else None
    totals = yearly_totals(run.daily, run.yearly, events, float((settings or app_settings())["summary"]["edu_age"]))
    pq.write_table(pa.table(totals), out_dir / "yearly_totals.parquet")
    mob = write_mobility(run, out_dir, settings)
    rows = write_selection(run, out_dir, settings or app_settings())
    write_hypotheses(run, out_dir, settings or app_settings(), rows, json.loads(mob.read_text(encoding="utf-8")))
    write_customs(run, out_dir, settings or app_settings())
    write_insights(run_dir, settings or app_settings())
    write_lenses(run, out_dir, settings or app_settings())
    write_lives(run_dir, settings)
    meta = {"digest_version": DIGEST_VERSION, "quantiles": list(s["quantiles"]),
            "groups": groups, "wealth": "within-year rank of money_pc + K_pc", "columns": cols,
            "age_groups": list(s["age_groups"]), "hist_bins": bins, "hist": edges}
    (out_dir / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return out_dir


def write_customs(run: Run, out_dir: Path, settings: dict) -> None:
    """Digest v6 (M10): the customs over generations (analysis/customs.py) -> digest/customs.parquet."""
    import customs
    pq.write_table(pa.table(customs.compute(run, settings)), out_dir / "customs.parquet")


def write_lenses(run: Run, out_dir: Path, settings: dict) -> None:
    """Digest v5 (M7b): the lenses and their sample (analysis/lenses.py, ANALYSIS.md "Lenses")."""
    import lenses
    lenses.write(run.yearly, out_dir, settings)


LIVES_VERSION = 1


def lives_stamp(settings: dict) -> bytes:
    """What digest/lives.parquet depends on besides the run: its version and the ages the facts are averaged over."""
    p = settings["patterns"]
    return json.dumps([LIVES_VERSION, p["adult_ages"], p["child_ages"]]).encode()


def has_lives(run_dir, settings: dict) -> bool:
    path = Path(run_dir) / "digest" / "lives.parquet"
    try:
        return (pq.read_schema(path).metadata or {}).get(b"lives") == lives_stamp(settings)
    except (OSError, pa.ArrowInvalid):
        return False


def write_lives(run_dir, settings: dict | None = None) -> bool:
    """M21: one row per whole life (analysis/patterns.py) -> digest/lives.parquet. False when the yearly table lacks a column."""
    import patterns
    settings = settings or app_settings()
    source, out_dir, p = Path(run_dir) / "yearly.parquet", Path(run_dir) / "digest", settings["patterns"]
    if set(patterns.COLUMNS) - set(pq.read_schema(source).names):
        return False
    t = pq.read_table(source, columns=patterns.COLUMNS)
    lives = patterns.lives({c: t.column(c).to_numpy() for c in t.column_names}, p["adult_ages"], p["child_ages"])
    out_dir.mkdir(exist_ok=True)
    tmp = out_dir / "lives.tmp"                                               # whole or absent, whoever reads meanwhile
    pq.write_table(pa.table(lives).replace_schema_metadata({b"lives": lives_stamp(settings)}), tmp)
    os.replace(tmp, out_dir / "lives.parquet")
    return True


SELECTION_PARTS = ("genes", "gradients", "people", "winners")


def write_selection(run: Run, out_dir: Path, settings: dict) -> list[dict]:
    """Digest v4 (M5): genes per generation, joint gradients, people, winners (MODEL.md C1.1, C5.5).
    Returns the generations (evolution.generations) for the hypothesis tests."""
    import selection  # analysis/selection.py
    from summary import burn_years
    sm = settings["summary"]
    years = float(run.meta.get("years") or run.daily["year"][-1])
    tables, rows = selection.compute(run, settings["digest"], burn_years(years, sm), float(sm["adult_age"]), with_rows=True)
    for name in SELECTION_PARTS:
        pq.write_table(pa.table(tables[name]), out_dir / f"{name}.parquet")
    return rows


def write_hypotheses(run: Run, out_dir: Path, settings: dict, rows: list[dict], mob: dict | None) -> None:
    """Digest v5 (M7): every prediction's test (MODEL.md C5.6) -> digest/hypotheses.parquet."""
    import hypotheses  # analysis/hypotheses.py
    genes, people = read_part(out_dir.parent, "genes"), read_part(out_dir.parent, "people")
    pq.write_table(pa.table(hypotheses.compute(run, settings, rows, genes, mob, people)), out_dir / "hypotheses.parquet")


def write_insights(run_dir, settings: dict) -> list[dict]:
    """Run every detector of analysis/detectors/ on the digest's tables -> digest/insights.json."""
    import detectors  # analysis/detectors/
    tables = {name: read_part(run_dir, name) for name in SELECTION_PARTS + ("hypotheses",)}
    if (Path(run_dir) / "digest" / "customs.parquet").exists():
        tables["customs"] = read_part(run_dir, "customs")
    cards = detectors.run_all(tables, settings)
    detectors.write(Path(run_dir) / "digest" / "insights.json", cards)
    return cards


def read_insights(run_dir) -> list[dict]:
    """The cards of digest/insights.json (none when the digest is older than v4)."""
    path = Path(run_dir) / "digest" / "insights.json"
    return json.loads(path.read_text(encoding="utf-8"))["cards"] if path.exists() else []


def read_part(run_dir, name: str, filters=None) -> dict[str, np.ndarray]:
    """One table of the digest (genes, gradients, people, winners...) as {column: array}."""
    t = pq.read_table(Path(run_dir) / "digest" / f"{name}.parquet", filters=filters or None)
    return {c: t.column(c).to_numpy(zero_copy_only=False) for c in t.column_names}


def read_quantiles(run_dir, column: str | None = None, group: str | None = None) -> dict:
    """The digest's yearly quantiles as {field: array}, optionally for one column and group."""
    path = Path(run_dir) / "digest" / "yearly_quantiles.parquet"
    filters = [(k, "=", v) for k, v in (("column", column), ("group", group)) if v is not None]
    t = pq.read_table(path, filters=filters or None)
    return {c: t.column(c).to_numpy(zero_copy_only=False) for c in t.column_names}


def main(argv=None):
    for p in (argv if argv is not None else sys.argv[1:]):
        print(f"[digest] wrote {write(p)}")


if __name__ == "__main__":
    main()
