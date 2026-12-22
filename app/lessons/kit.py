"""What every lesson is made of (docs/APP.md 9.12): its two shapes (Try, Lesson), the words and lines of
its boards, and the ways a check reads the runs of a world."""
from __future__ import annotations

import math
import re
from collections import OrderedDict
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import numpy as np

from .. import ROOT
from .. import notions as N
from ..notions import t

MODEL_MD = ROOT / "docs" / "MODEL.md"
EPS = 1e-9          # a sum of days rounds in the last digits: 18 debts of 0.05 make 0.9000000000000001
WHISKERS = "Whiskers go from the lowest seed to the highest."


@dataclass
class Try:
    """One question of step 3: the guess, the sliders, and the board with its answer."""
    ask: str | Callable            # the question, or (cfg) -> the question when it names the run's numbers
    guess: dict                    # {"lo", "hi", "value", "unit", "step"? (1)}
    sliders: list                  # [{"key", "label", "lo", "hi", "step", "value" or "config" (a config key)}]
    answer: Callable               # (cfg, settings, values, guess) -> {"answer", "board", "say"}


@dataclass
class Lesson:
    settings: str                  # its section of config/app.yaml "lesson"
    look: Callable                 # (cfg, run_dir, year) -> {"claim", "say", "board"}
    build: Callable                # (cfg) -> [{"title", "rule", "steps": [{"tex", "words", "say"}]}]
    tries: list
    derivations: list              # keys of MODEL.md C9, one per try
    check: Callable                # (cfg, runs, settings, burn) -> {"board", "say", "note", "n"}


# ------------------------------------------------------------------ words
def derivation(key: str) -> dict:
    """{"title", "lines": [{"say", "tex"}]}: the numbered list under **Derivation (<key>):** in MODEL.md C9."""
    text = MODEL_MD.read_text(encoding="utf-8").split("\n")
    head = f"**Derivation ({key}):**"
    i = next(k for k, line in enumerate(text) if line.startswith(head))
    lines = []
    for line in text[i + 1:]:
        m = re.match(r"^\d+\. (.+?) — `(.+)`$", line)
        if not m:
            break
        lines.append({"say": m.group(1), "tex": m.group(2)})
    title = text[i][len(head):].strip()
    return {"title": title[:1].upper() + title[1:], "lines": lines}


def new(tex: str) -> str:
    """The term a step of "Build the rule" adds."""
    return t("new", tex)


def num(v: float, digits: int = 2) -> str:
    """A number as a sentence says it: 1,156 or 5.78 or 1 or 0.0001."""
    if 0 < abs(v) < 0.01 and digits >= 2:
        digits = 1 - math.floor(math.log10(abs(v)))
    return f"{v:,.0f}" if abs(v) >= 100 else f"{v:.{digits}f}".rstrip("0").rstrip(".") if digits else f"{v:.0f}"


def with_guess(guess: float, answer: float, hi: float, unit: str = "", axis: str = "x", digits: int = 2) -> list[dict]:
    """The two lines of a revealed board, upright (axis "x") or flat ("y"); one label when they would
    write over each other. hi = the length of that axis."""
    said = num(answer, digits)
    if abs(guess - answer) < (0.35 if axis == "x" else 0.1) * hi:
        first, last = sorted((guess, answer))
        return [{axis: first, "label": ""}, {axis: last, "label": f"you {num(guess)}, the model {said}"}]
    return [{axis: guess, "label": f"your guess: {num(guess)}{unit}"}, {axis: answer, "label": f"the model: {said}{unit}"}]


# ------------------------------------------------------------------ what happened in one run
def totals(run_dir, *need: str) -> dict:
    """The digest's yearly numbers as floats, with the columns a lesson needs."""
    import digest
    d = digest.read_totals(run_dir)
    if not set(need) <= set(d):
        raise LookupError("This run's digest is older than the app: compute it again.")
    return {k: np.asarray(v, dtype=float) for k, v in d.items()}


def group(run_dir, column: str, name: str, value: str = "q50") -> tuple[np.ndarray, np.ndarray]:
    """(years, one quantile of a column) in one group of the digest: "all", "wealth_1" (the poorest fifth)..."""
    import digest
    d = digest.read_quantiles(run_dir, column, name)
    o = np.argsort(d["year"], kind="mergesort")
    return np.asarray(d["year"], dtype=float)[o], np.asarray(d[value], dtype=float)[o]


# ------------------------------------------------------------------ what the runs of a world did
def yearly(run_dir, cols: list[str], why: str = "This run was made before the app logged what this check needs.") -> dict:
    """Columns of yearly.parquet, or a LookupError that says what is missing."""
    import pyarrow.parquet as pq
    path = Path(run_dir) / "yearly.parquet"
    if not path.exists():
        raise LookupError("This run's yearly logs were deleted: this check needs them.")
    if not set(cols) <= set(pq.read_schema(path).names):
        raise LookupError(why)
    table = pq.read_table(path, columns=cols)
    return {c: table.column(c).to_numpy() for c in cols}


def events(run_dir, types: list[str], cols: list[str]) -> dict:
    """The rows of events.parquet of these types, by day."""
    import pyarrow.parquet as pq
    path = Path(run_dir) / "events.parquet"
    if not path.exists():
        raise LookupError("This run's events were deleted: this check needs them.")
    table = pq.read_table(path, columns=["type", "day", *cols], filters=[("type", "in", types)])
    d = {c: table.column(c).to_numpy(zero_copy_only=False) for c in table.column_names}
    o = np.argsort(d["day"], kind="mergesort")
    return {k: v[o] for k, v in d.items()}


_homes: OrderedDict = OrderedDict()          # (run folder, its time) -> its home-years, a few runs kept


def homes(run_dir) -> dict:
    """Every home-year that can be checked (MODEL.md C9.1): {"year", "n", "rho", "hungry", "food"}.
    rho = days of food per member its income buys, food = the share of the income spent on food (NaN if not logged).
    Kept: homes present the year before with as many members, so the income covers the whole year."""
    import pyarrow.parquet as pq
    path = Path(run_dir) / "yearly.parquet"
    if not path.exists():
        raise LookupError("This run's yearly logs were deleted: this check needs them.")
    key = (str(path), path.stat().st_mtime_ns)
    if key in _homes:
        _homes.move_to_end(key)
        return _homes[key]
    y = yearly(run_dir, ["year", "hh", "n_hh", "hh_income_year", "hunger_mean"],
               "This run was made before homes logged their income: this check needs it.")
    spent = yearly(run_dir, ["hh_food_year"])["hh_food_year"] if "hh_food_year" in pq.read_schema(path).names else None
    tot = totals(run_dir, "p_food")
    span = int(y["hh"].max()) + 1
    home, first, inv = np.unique(y["year"].astype(np.int64) * span + y["hh"], return_index=True, return_inverse=True)
    hunger = np.zeros(home.size)
    np.maximum.at(hunger, inv, np.nan_to_num(y["hunger_mean"]))
    n, year = y["n_hh"][first], home // span
    before = np.clip(np.searchsorted(home, home - span), 0, home.size - 1)
    price = np.interp(year, tot["year"], tot["p_food"])
    keep = (home[before] == home - span) & (n[before] == n) & (n > 0) & (price > 0)
    income = y["hh_income_year"][first]
    rho = income / (365.0 * np.maximum(n, 1) * price)
    food = np.full(home.size, np.nan)
    if spent is not None:
        np.divide(spent[first], income, out=food, where=income > 0)
    out = {"year": year[keep], "n": n[keep], "rho": rho[keep], "hungry": hunger[keep] > EPS, "food": food[keep]}
    _homes[key] = out
    while len(_homes) > 8:
        _homes.popitem(last=False)
    return out


def late(rows: dict, burn: float) -> dict:
    """The rows of the years after the burn-in."""
    ok = rows["year"] >= burn
    return {k: v[ok] for k, v in rows.items()}


def gather(runs, read: Callable) -> tuple[list, str]:
    """(read(folder) of every seed that has what the check needs, a sentence about the others)."""
    seeds, missing = [], []
    for _, run_dir in runs:
        try:
            seeds.append(read(run_dir))
        except LookupError as e:
            missing.append(str(e))
    if not seeds:
        raise LookupError(missing[0] if missing else "There is no digested run in this world to check.")
    return seeds, (f" {len(missing)} seed{'s' if len(missing) > 1 else ''} could not be read: {missing[0]}" if missing else "")


def spread(each: np.ndarray, together: np.ndarray) -> dict:
    """{"y", "lo", "hi"}: the pooled value of each point, and the lowest and highest seed. each = (seeds, points)."""
    lo, hi = np.full(together.size, np.nan), np.full(together.size, np.nan)
    some = np.isfinite(each).any(axis=0) & np.isfinite(together)
    lo[some], hi[some] = np.nanmin(each[:, some], axis=0), np.nanmax(each[:, some], axis=0)
    return {"y": together, "lo": np.fmin(lo, together), "hi": np.fmax(hi, together)}


def means(edges, x, y, least: int) -> tuple[np.ndarray, np.ndarray]:
    """(mean of y, count) in each bin of x; NaN where fewer than least rows."""
    y = np.asarray(y, dtype=float)
    ok = np.isfinite(y)
    n = np.histogram(x[ok], edges)[0]
    return np.where(n >= max(least, 1), np.histogram(x[ok], edges, weights=y[ok])[0] / np.maximum(n, 1), np.nan), n


def binned(edges, seeds: list, least: int) -> dict:
    """The mean of y in each bin of x, the seeds together, with the lowest and highest seed: seeds = [(x, y)]."""
    edges = np.asarray(edges, dtype=float)
    each = np.array([means(edges, x, y, least)[0] for x, y in seeds])
    together, n = means(edges, np.concatenate([x for x, _ in seeds]), np.concatenate([y for _, y in seeds]), least)
    return {"x": (edges[:-1] + edges[1:]) / 2, "n": n.tolist()} | spread(each, together)


def measured(label: str, point: dict, **kw) -> dict:
    """A series of what the runs did: dots with their whiskers."""
    return {"label": label, "role": "main", "y": N.clean(point["y"]), "lo": N.clean(point["lo"]), "hi": N.clean(point["hi"])} | kw


def below(y, top: float) -> np.ndarray:
    """The part of a curve under the top of its board: one that shoots up would flatten all the others."""
    y = np.asarray(y, dtype=float)
    return np.where(y <= top, y, np.nan)


def formula(y, label: str = "dashed: the formula") -> dict:
    return {"label": label, "role": "other", "y": N.clean(y)}


def counted(n: int, what: str, seeds: list, burn: float) -> str:
    return f"{num(n, 0)} {what} of {len(seeds)} seed{'s' if len(seeds) > 1 else ''} of this world, after year {num(burn)}."
