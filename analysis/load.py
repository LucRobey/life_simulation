"""Load a Life Sim run folder into plain NumPy columns, plus small statistics helpers.

No pandas (it cannot be imported on this machine): every table is a dict
``{column_name: np.ndarray}``. Input contract: docs/ARCHITECTURE.md, "Output format".

    from load import Run
    run = Run("runs/demo")
    run.yearly["money_pc"], run.events["type"], run.daily["pop"], run.config
"""
from __future__ import annotations

import json
import os
from functools import cached_property

import numpy as np
import pyarrow.parquet as pq

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None

MONEY_EPS = 1e-6  # money below this is treated as exactly zero (numerical dust)
TRAITS = ["I", "D", "A", "W", "P", "C", "G"]
TRAIT_NAMES = {"I": "Intelligence", "D": "Discipline", "A": "Ambition", "W": "Warmth",
               "P": "Patience", "C": "Contentment", "G": "Engagement"}


# ----------------------------------------------------------------------------- reading
def read_table(path: str, columns=None) -> dict[str, np.ndarray]:
    """Read a parquet file into {column: numpy array}. Missing file -> {}.
    ``columns``: read only these (those absent from the file are skipped)."""
    if not os.path.exists(path):
        return {}
    if columns is not None:
        have = set(pq.read_schema(path).names)
        columns = [c for c in columns if c in have]
    t = pq.read_table(path, columns=columns)
    out = {}
    for name in t.column_names:
        col = t.column(name)
        try:
            arr = col.to_numpy()
        except Exception:
            arr = np.asarray(col.to_pylist(), dtype=object)
        if arr.dtype == object:
            # strings stay as object arrays of str; replace None by ""
            arr = np.array(["" if v is None else v for v in arr], dtype=object)
        out[name] = arr
    return out


def find_key(cfg, key, default=None):
    """Depth-first search of a nested dict for ``key`` (also accepts 'a.b' dotted paths)."""
    if cfg is None:
        return default
    if "." in key:
        cur = cfg
        for part in key.split("."):
            if isinstance(cur, dict) and part in cur:
                cur = cur[part]
            else:
                return find_key(cfg, key.split(".")[-1], default)
        return cur
    if isinstance(cfg, dict):
        if key in cfg:
            return cfg[key]
        for v in cfg.values():
            r = find_key(v, key, None)
            if r is not None:
                return r
    return default


class Run:
    """Lazy loader for one run folder. Tables load on first access."""

    def __init__(self, path: str, yearly_columns=None):
        """``yearly_columns``: load only these yearly columns (faster on long runs)."""
        if isinstance(path, Run):  # allow Run(Run(...))
            path = path.path
        self.yearly_columns = yearly_columns
        self.path = os.path.abspath(path)
        if not os.path.isdir(self.path):
            raise FileNotFoundError(f"run folder not found: {path}")
        self.name = os.path.basename(self.path.rstrip("/\\"))

    @cached_property
    def daily(self):
        return read_table(os.path.join(self.path, "daily.parquet"))

    @cached_property
    def yearly(self):
        """Yearly snapshots. ``age`` is normalised to completed years (int, floor) so that
        "age == 10" works; the engine's exact (float) age is kept as ``age_exact``."""
        y = read_table(os.path.join(self.path, "yearly.parquet"), self.yearly_columns)
        for c in ("money_pc", "money_hh"):
            if c in y:  # floating-point dust (e.g. 1e-9 left after spending everything) -> 0
                y[c] = np.where(np.abs(y[c]) < MONEY_EPS, 0.0, y[c])
        if "age" in y:
            y["age_exact"] = y["age"].astype(float)
            y["age"] = np.floor(y["age_exact"] + 1e-9).astype(np.int64)
        return y

    @cached_property
    def events(self):
        return read_table(os.path.join(self.path, "events.parquet"))

    @cached_property
    def config(self):
        p = os.path.join(self.path, "config.yaml")
        if not os.path.exists(p) or yaml is None:
            return {}
        with open(p, encoding="utf-8") as f:
            return yaml.safe_load(f) or {}

    @cached_property
    def meta(self):
        p = os.path.join(self.path, "meta.json")
        if not os.path.exists(p):
            return {}
        with open(p, encoding="utf-8") as f:
            return json.load(f)

    def param(self, key, default=None):
        return find_key(self.config, key, default)

    # ------------------------------------------------------------------ derived indexes
    @cached_property
    def years(self) -> np.ndarray:
        y = self.yearly.get("year")
        return np.unique(y) if y is not None and len(y) else np.array([], dtype=int)

    @cached_property
    def rows_by_id(self) -> dict[int, np.ndarray]:
        """person id -> indices of that person's yearly rows (sorted by year)."""
        y = self.yearly
        if not y:
            return {}
        order = np.lexsort((y["year"], y["id"]))
        ids = y["id"][order]
        cut = np.flatnonzero(np.diff(ids)) + 1
        return {int(g[0]): order[s:e] for g, s, e in
                zip(np.split(ids, cut), np.r_[0, cut], np.r_[cut, len(ids)])}

    @cached_property
    def wealth_rank(self) -> np.ndarray:
        """Per yearly row: percentile rank (0..1) of money_pc among all living people that year."""
        y = self.yearly
        return within_group_rank(y["money_pc"], y["year"]) if y else np.array([])

    @cached_property
    def adult_rank(self) -> dict[int, float]:
        """person id -> mean within-year wealth rank over ages 25..64 (NaN-free; absent if none)."""
        y = self.yearly
        if not y:
            return {}
        m = (y["age"] >= 25) & (y["age"] < 65)
        ids, means = group_mean(y["id"][m], self.wealth_rank[m])
        return dict(zip(ids.tolist(), means.tolist()))

    def ev(self, type_: str) -> dict[str, np.ndarray]:
        """Events of one type as a column dict."""
        e = self.events
        if not e:
            return {}
        m = e["type"] == type_
        return {k: v[m] for k, v in e.items()}

    @cached_property
    def death_of(self) -> dict[int, tuple[float, float, str]]:
        """person id -> (year, age, cause)."""
        d = self.ev("death")
        if not d:
            return {}
        return {int(p): (float(yr), float(a), str(c))
                for p, yr, a, c in zip(d["person"], d["year"], d["value"], d["info"])}

    @cached_property
    def birth_year(self) -> dict[int, float]:
        """person id -> birth year (from birth events; founders: year - age of first row)."""
        out = {}
        y = self.yearly
        if y:
            for pid, rows in self.rows_by_id.items():
                r = rows[0]
                # snapshot of year y is taken at the end of year y, i.e. at time y + 1
                out[pid] = float(y["year"][r] + 1 - y["age_exact"][r])
        b = self.ev("birth")
        if b:
            for p, yr in zip(b["person"], b["year"]):
                out[int(p)] = float(yr)
        return out

    @cached_property
    def parents(self) -> dict[int, tuple[int, int]]:
        """person id -> (mother, father), -1 if unknown."""
        out = {}
        y = self.yearly
        if y:
            for pid, rows in self.rows_by_id.items():
                r = rows[0]
                out[pid] = (int(y["mother"][r]), int(y["father"][r]))
        b = self.ev("birth")
        if b:
            for c, m, f in zip(b["person"], b["other"], b["value"]):
                out[int(c)] = (int(m), int(f))
        return out

    @cached_property
    def children(self) -> dict[int, list[int]]:
        out: dict[int, list[int]] = {}
        for c, (m, f) in self.parents.items():
            for p in (m, f):
                if p >= 0:
                    out.setdefault(p, []).append(c)
        for k in out:
            out[k] = sorted(set(out[k]), key=lambda c: (self.birth_year.get(c, 0), c))
        return out

    def quintile_of(self, pid: int) -> int | None:
        r = self.adult_rank.get(int(pid))
        return None if r is None else rank_to_quintile(r)


# ----------------------------------------------------------------------------- stats
def gini(x) -> float:
    """Gini coefficient of a non-negative sample: G = sum_i (2i - n - 1) x_(i) / (n sum x)."""
    x = np.sort(np.asarray(x, dtype=float))
    x = x[np.isfinite(x)]
    n = len(x)
    if n == 0 or x.sum() <= 0:
        return float("nan")
    x = np.clip(x, 0, None)
    i = np.arange(1, n + 1)
    return float(np.sum((2 * i - n - 1) * x) / (n * x.sum()))


def group_mean(keys, values):
    """Mean of ``values`` per unique key. Returns (unique_keys, means)."""
    keys = np.asarray(keys)
    values = np.asarray(values, dtype=float)
    ok = np.isfinite(values)
    keys, values = keys[ok], values[ok]
    if len(keys) == 0:
        return np.array([]), np.array([])
    u, inv = np.unique(keys, return_inverse=True)
    s = np.bincount(inv, weights=values, minlength=len(u))
    n = np.bincount(inv, minlength=len(u))
    return u, s / n


def group_stats(keys, values):
    """(unique_keys, mean, standard error, count) per key."""
    keys = np.asarray(keys)
    values = np.asarray(values, dtype=float)
    ok = np.isfinite(values)
    keys, values = keys[ok], values[ok]
    if len(keys) == 0:
        e = np.array([])
        return e, e, e, e
    u, inv = np.unique(keys, return_inverse=True)
    n = np.bincount(inv, minlength=len(u)).astype(float)
    s = np.bincount(inv, weights=values, minlength=len(u))
    s2 = np.bincount(inv, weights=values ** 2, minlength=len(u))
    mean = s / n
    var = np.where(n > 1, (s2 - n * mean ** 2) / np.maximum(n - 1, 1), np.nan)
    se = np.sqrt(np.clip(var, 0, None) / n)
    return u, mean, se, n


def quantile_bins(x, q=5):
    """Bin index 0..q-1 of each value by sample quantiles (NaN -> -1)."""
    x = np.asarray(x, dtype=float)
    out = np.full(len(x), -1, dtype=int)
    ok = np.isfinite(x)
    if ok.sum() == 0:
        return out
    r = rank01(x[ok])
    out[ok] = np.minimum((r * q).astype(int), q - 1)
    return out


def rank01(x) -> np.ndarray:
    """Percentile rank in [0,1) with ties averaged: (rank - 0.5)/n."""
    x = np.asarray(x, dtype=float)
    n = len(x)
    if n == 0:
        return np.array([])
    order = np.argsort(x, kind="mergesort")
    ranks = np.empty(n)
    ranks[order] = np.arange(n)
    # average ties
    xs = x[order]
    cut = np.flatnonzero(np.diff(xs)) + 1
    for s, e in zip(np.r_[0, cut], np.r_[cut, n]):
        if e - s > 1:
            ranks[order[s:e]] = (s + e - 1) / 2
    return (ranks + 0.5) / n


def within_group_rank(x, groups) -> np.ndarray:
    """Percentile rank of x within each group (e.g. within each year)."""
    x = np.asarray(x, dtype=float)
    groups = np.asarray(groups)
    out = np.full(len(x), np.nan)
    for g in np.unique(groups):
        m = groups == g
        out[m] = rank01(x[m])
    return out


def rank_to_quintile(r: float) -> int:
    return int(min(max(int(r * 5), 0), 4))


def binned_means(x, y, nbins=15, log=False, min_count=5):
    """Equal-count bins of x; returns (x_center, y_mean, y_se, n) per bin."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    ok = np.isfinite(x) & np.isfinite(y)
    if log:
        ok &= x > 0
    x, y = x[ok], y[ok]
    if len(x) < min_count * 2:
        e = np.array([])
        return e, e, e, e
    nb = int(min(nbins, max(2, len(x) // min_count)))
    b = quantile_bins(x, nb)
    _, ym, yse, n = group_stats(b, y)
    _, xm = group_mean(b, np.log(x) if log else x)
    if log:
        xm = np.exp(xm)
    keep = n >= min_count
    return xm[keep], ym[keep], yse[keep], n[keep]


# ----------------------------------------------------------------------------- mobility
def mobility_pairs(run: Run, child_age=10, adult_ages=(35, 45)) -> dict[str, np.ndarray]:
    """Parent–child wealth pairs for the mobility matrix.

    Parent wealth = money_pc of the child's household in the year the child was ``child_age``
    (i.e. the parents' household). Child wealth = mean money_pc over ages adult_ages (inclusive).
    Ranks are percentile ranks within each year (removes time trends), averaged for the child;
    quintiles are then taken within the sample of pairs.
    """
    y = run.yearly
    empty = {k: np.array([]) for k in ("id", "parent_mpc", "parent_rank", "child_mpc",
                                       "child_rank", "parent_q", "child_q")}
    if not y:
        return empty
    wr = run.wealth_rank
    has_parent = (y["mother"] >= 0) | (y["father"] >= 0)
    m10 = (y["age"] == child_age) & has_parent
    ids10 = y["id"][m10]
    pm = dict(zip(ids10.tolist(), y["money_pc"][m10].tolist()))
    pr = dict(zip(ids10.tolist(), wr[m10].tolist()))
    ma = (y["age"] >= adult_ages[0]) & (y["age"] <= adult_ages[1]) & np.isin(y["id"], ids10)
    cid, cm = group_mean(y["id"][ma], y["money_pc"][ma])
    _, cr = group_mean(y["id"][ma], wr[ma])
    if len(cid) == 0:
        return empty
    out = {"id": cid.astype(int),
           "parent_mpc": np.array([pm[i] for i in cid.tolist()]),
           "parent_rank": np.array([pr[i] for i in cid.tolist()]),
           "child_mpc": cm, "child_rank": cr}
    out["parent_q"] = quantile_bins(out["parent_rank"], 5)
    out["child_q"] = quantile_bins(out["child_rank"], 5)
    return out
