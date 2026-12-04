"""B8: the seeds of one world, and two worlds compared (docs/ANALYSIS.md "B8", APP.md 9.9, M10).

A world W has seeds s = 1..n_W (its runs with a digest). For a series y_s(t):
- each seed is a faint line (role "seed"); the world's line m_W(t) = mean of the seeds' lines;
- the seed band m_W(t) ± sd_W(t) only when n_W >= compare.min_seeds (`seed_band`, beside the people's `band`);
- the compared world's mean is a dashed line (role "other");
- "do these two worlds differ?": per seed its mean after the burn-in ȳ_s, then Welch's
  d = (ȳ_A − ȳ_B) / √(s_A²/n_A + s_B²/n_B), only when both worlds have n >= compare.min_seeds.
The seeds table applies the same to every numeric key of summary.json.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from .. import notions as N
from ..catalog import NOT_OBSERVABLE
from ..scenes import has_digest

SUMMARY_LABELS = {
    "pop_final": "People alive at the end", "pop_mean": "People alive (mean after the burn-in)",
    "growth_rate": "Growth rate a year", "births_per_year": "Births a year", "deaths_per_year": "Deaths a year",
    "starvation_share": "Share of deaths from hunger", "mean_H": "Mean happiness", "mean_p_food": "Mean food price",
    "share_H_below_half": "Adults with happiness below 0.5", "hunger_share": "Hungry person-years",
    "mean_effort": "Mean work effort", "median_lambda": "Median value of money λ", "food_share": "Food share of spending",
    "edu_share": "Adults with a diploma", "gini_money": "Gini of money", "gini_wealth": "Gini of wealth",
    "top10_share": "Wealth of the richest 10 %", "rank_corr_parent_child": "Parent-child rank correlation",
    "lambda2": "Mobility λ₂", "n_pairs": "Parent-child pairs",
}


# ---------------------------------------------------------------- the math (pure)
def welch(a, b) -> float | None:
    """Welch's statistic d = (ā − b̄) / √(s_a²/n_a + s_b²/n_b), s² with n − 1 (None when undefined)."""
    a = np.asarray([v for v in a if v is not None], float)
    b = np.asarray([v for v in b if v is not None], float)
    a, b = a[np.isfinite(a)], b[np.isfinite(b)]
    if a.size < 2 or b.size < 2:
        return None
    den = np.sqrt(a.var(ddof=1) / a.size + b.var(ddof=1) / b.size)
    if not den > 0:
        return None
    return float((a.mean() - b.mean()) / den)


def mean_sd(values) -> tuple[float | None, float | None]:
    v = np.asarray([x for x in values if x is not None], float)
    v = v[np.isfinite(v)]
    if v.size == 0:
        return None, None
    return float(v.mean()), (float(v.std(ddof=1)) if v.size > 1 else None)


def too_few_say(n_a: int, n_b: int) -> str:
    who = f"{n_a} seeds each" if n_a == n_b else f"{n_a} and {n_b} seeds"
    return f"{who}: too few to tell a difference from luck"


# ---------------------------------------------------------------- the worlds of the catalog
def world_of(cat: dict, run_id: str) -> dict | None:
    return next((w for w in cat["worlds"].values() if run_id in w["runs"]), None)


def seed_runs(cat: dict, world: dict, runs_dir) -> list[dict]:
    """The world's runs with a digest: [{run, seed}] by seed."""
    out = []
    for rid in world["runs"]:
        r = cat["runs"][rid]
        if has_digest(Path(runs_dir) / r["id"]):
            out.append({"run": rid, "seed": r.get("seed")})
    return out


def compare_list(cat: dict, world: dict | None, runs_dir) -> list[dict]:
    """Worlds the current one can be compared with: same model version, not scratch, at least one
    digested run; the other worlds of its experiment first."""
    if world is None:
        return []
    first = [w for e in cat["experiments"] if world["id"] in e["worlds"] for w in e["worlds"]]
    order = list(dict.fromkeys(first + list(cat["worlds"])))
    out = []
    for wid in order:
        w = cat["worlds"][wid]
        if wid == world["id"] or w["scratch"] or w["version"] != world["version"]:
            continue
        n = len(seed_runs(cat, w, runs_dir))
        if n:
            out.append({"id": wid, "label": w["label"], "n_seeds": n, "years": w["years"]})
    return out


def burn_of(world: dict, settings: dict) -> float:
    from summary import burn_years
    return burn_years(float(world.get("years") or 0), settings["summary"])


# ---------------------------------------------------------------- the boards follow the seeds (B8)
def _main_line(run_dir, sid: str, age_cuts) -> tuple[list[int], list]:
    from . import years
    b = years.series(run_dir, sid, "none", age_cuts)
    return b["x"], b["series"][0]["y"]


def world_lines(cat: dict, world: dict, sid: str, runs_dir, age_cuts) -> list[dict]:
    """[{run, seed, x, y}] the main line of the series in each digested seed of the world."""
    out = []
    for s in seed_runs(cat, world, runs_dir):
        try:
            x, y = _main_line(Path(runs_dir) / cat["runs"][s["run"]]["id"], sid, age_cuts)
        except (KeyError, LookupError, OSError):
            continue
        out.append(s | {"x": x, "y": y})
    return out


def on_years(lines: list[dict], years: list[int]) -> np.ndarray:
    """The lines as a (seeds × years) array on the given years (NaN where a seed has no value)."""
    M = np.full((len(lines), len(years)), np.nan)
    at = {y: j for j, y in enumerate(years)}
    for i, ln in enumerate(lines):
        for x, v in zip(ln["x"], ln["y"]):
            if x in at and v is not None:
                M[i, at[x]] = v
    return M


def after_burn(line: dict, burn: float) -> float:
    v = [y for x, y in zip(line["x"], line["y"]) if x >= burn and y is not None]
    return float(np.mean(v)) if v else float("nan")


def follow(board: dict, cat: dict, run_id: str, runs_dir, settings: dict, seeds: bool, compare: str | None) -> dict:
    """Add to a series board the seeds of its world (role "seed", world "this"), `seed_band` = the world's mean ± sd
    when it has min_seeds seeds, the compared world's mean (role "other", dashed, with its seeds when shown, world "other") and
    `diff` = Welch's d of the two worlds, or why it cannot be told."""
    world = world_of(cat, run_id)
    if world is None:
        return board
    min_seeds = int(settings["compare"]["min_seeds"])
    age_cuts = settings["digest"]["age_groups"]
    years = board["x"]
    mine = world_lines(cat, world, board["id"], runs_dir, age_cuts)
    burn = burn_of(world, settings)
    if seeds:
        for ln in mine:
            board["series"].append({"label": f"seed {ln['seed']}", "y": N.clean(on_years([ln], years)[0]),
                                    "role": "seed", "world": "this", "world_id": world["id"], "run": ln["run"]})
        if len(mine) >= min_seeds:
            M = on_years(mine, years)
            m, sd = np.nanmean(M, 0), np.nanstd(M, 0, ddof=1)
            board["seed_band"] = {"lo": N.clean(m - sd), "hi": N.clean(m + sd), "mean": N.clean(m),
                                  "label": f"the world's mean ± one sd over its {len(mine)} seeds"}
    board["seeds"] = {"world": world["id"], "n": len(mine), "shown": bool(seeds)}
    if compare:
        other = cat["worlds"].get(compare)
        if other is None:
            raise KeyError(compare)
        theirs = world_lines(cat, other, board["id"], runs_dir, age_cuts)
        if theirs:
            M = on_years(theirs, years)
            board["series"].append({"label": f"{other['label']} (mean of {len(theirs)} seeds)",
                                    "y": N.clean(np.nanmean(M, 0)), "role": "other", "world": "other",
                                    "world_id": other["id"]})
            if seeds:
                for ln in theirs:
                    board["series"].append({"label": f"{other['label']}, seed {ln['seed']}",
                                            "y": N.clean(on_years([ln], years)[0]), "role": "seed",
                                            "world": "other", "world_id": other["id"], "run": ln["run"]})
        a = [after_burn(ln, burn) for ln in mine]
        b = [after_burn(ln, burn_of(other, settings)) for ln in theirs]
        n_a, n_b = len(a), len(b)
        if min(n_a, n_b) >= min_seeds:
            d = welch(a, b)
            flag = float(settings["digest"]["z_flag"])
            board["diff"] = {"d": d, "n_a": n_a, "n_b": n_b, "mean_a": mean_sd(a)[0], "mean_b": mean_sd(b)[0],
                             "say": (f"d = {d:+.1f} seed spreads: " + ("a real difference" if d is not None and abs(d) >= flag
                                     else "no clearer than luck") + f" (|d| ≥ {flag:g} counts) between "
                                     f"{n_a} and {n_b} seeds, means after the burn-in") if d is not None else
                                    "The seeds do not vary: d cannot be computed."}
        else:
            board["diff"] = {"too_few": f"{min(n_a, n_b)} seeds", "n_a": n_a, "n_b": n_b, "say": too_few_say(n_a, n_b)}
        board["compare"] = {"world": other["id"], "label": other["label"], "n": len(theirs)}
    return board


# ---------------------------------------------------------------- the seeds table
def table_rows(cat: dict, world: dict) -> tuple[list[dict], list[dict]]:
    """The seeds of a world with a summary, and per numeric key of summary.json its value per seed, mean and sd."""
    runs = [cat["runs"][r] for r in world["runs"] if cat["runs"][r].get("summary")]
    seeds = [{"run": r["id"], "seed": r.get("seed")} for r in runs]
    keys = []
    for r in runs:
        for k, v in r["summary"].items():
            if k not in NOT_OBSERVABLE and isinstance(v, (int, float)) and not isinstance(v, bool) and k not in keys:
                keys.append(k)
    rows = []
    for k in keys:
        vals = [r["summary"].get(k) for r in runs]
        vals = [None if v is None or isinstance(v, bool) or not np.isfinite(float(v)) else float(v) for v in vals]
        m, sd = mean_sd(vals)
        rows.append({"key": k, "label": SUMMARY_LABELS.get(k, k.replace("_", " ")), "values": vals, "mean": m, "sd": sd})
    return seeds, rows


def table(cat: dict, run_id: str, settings: dict, compare: str | None = None) -> dict:
    """GET /api/seeds: {world, label, seeds, rows, other?, d: {key: d | null}, note}."""
    world = world_of(cat, run_id)
    if world is None:
        raise KeyError(run_id)
    seeds, rows = table_rows(cat, world)
    out = {"world": world["id"], "label": world["label"], "seeds": seeds, "rows": rows, "d": {}}
    min_seeds = int(settings["compare"]["min_seeds"])
    note = (f"One column per seed of this world (its summary.json: the burn-in is left out); mean and sd over the "
            f"seeds (sd with n − 1).")
    if compare:
        other = cat["worlds"].get(compare)
        if other is None:
            raise KeyError(compare)
        o_seeds, o_rows = table_rows(cat, other)
        out["other"] = {"world": other["id"], "label": other["label"], "seeds": o_seeds, "rows": o_rows}
        theirs = {r["key"]: r for r in o_rows}
        enough = min(len(seeds), len(o_seeds)) >= min_seeds
        for r in rows:
            o = theirs.get(r["key"])
            out["d"][r["key"]] = welch(r["values"], o["values"]) if enough and o else None
        note += (f" d is Welch's statistic between the two worlds' seeds (|d| ≥ {settings['digest']['z_flag']:g} counts)."
                 if enough else f" No d: {too_few_say(len(seeds), len(o_seeds))} (at least {min_seeds} each).")
    out["note"] = note
    return out
