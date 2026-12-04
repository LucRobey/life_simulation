"""Customs that change over generations (docs/ANALYSIS.md "P7", panel P7, digest v6) and the
"by generation" board (ANALYSIS.md "By generation").

Windows W_k = [k L, (k + 1) L) of the event's year, L = digest.gen_years. One observation per unit
and window (a couple, a mother, a child leaving home, an heir: MODEL C5.6 "Independence"); a
window with fewer than digest.min_cohort units is skipped. Per window the value v_k and its se;
then the trend over generations by weighted least squares (weights 1/se_k²): slope s, se_s, z.

  digest/customs.parquet   one row per (custom, window): custom, k, from, to, n, value, se
                           (slope, se_slope, z NaN), and one row per custom with k = -1: n = units in
                           all its windows, slope, se_slope, z (from, to, value, se NaN).

    python analysis/customs.py runs/<run_id>      -> prints each custom's windows and trend
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from load import Run, rank01, read_table  # noqa: E402
from settings import app_settings  # noqa: E402

# id: (title, unit of the value, topic, the unit counted, what the value is)
CUSTOMS = {
    "assortative_wealth": ("Rich marry rich", "Spearman ρ", "family", "couples",
                           "rank correlation of the partners' wealth when they pair"),
    "age_gap": ("Age gap of new couples", "years", "family", "couples",
                "mean |age difference| of the couples formed"),
    "birth_spacing": ("Years between two children", "years", "family", "mothers",
                      "mean interval between a mother's consecutive births (the second one in the window)"),
    "first_birth_age": ("Mother's age at her first child", "years", "family", "mothers",
                        "mother's age at her first birth"),
    "care_lower_wage": ("Care by the lower-paid partner", "share of the couple's care", "family", "couples",
                        "share of a couple's care of young children carried by the partner with the lower wage"),
    "care_women": ("Care by the woman", "share of the couple's care", "family", "couples",
                   "share of a couple's care of young children carried by the woman"),
    "leaving_gift": ("Gift at leaving home", "× the year's median wealth per member", "money", "children leaving home",
                     "money + goods given to a child leaving home, against the year's median wealth per member"),
    "bequest": ("Inheritance received", "× the year's median wealth per member", "money", "heirs",
                "estate received per heir, against the year's median wealth per member"),
}
CENSORED = ("birth_spacing", "first_birth_age")     # windows ending after end - customs.fertile_years are dropped
COLUMNS = ("custom", "k", "from", "to", "n", "value", "se", "slope", "se_slope", "z")


# ---------------------------------------------------------------- pure functions
def unit_means(units, windows, values, how: str = "mean") -> tuple[np.ndarray, np.ndarray]:
    """One value per (unit, window): the mean (or the sum) of the unit's values in the window.
    -> (window of each pair, its value)."""
    units, windows = np.asarray(units), np.asarray(windows, dtype=np.int64)
    values = np.asarray(values, float)
    ok = np.isfinite(values)
    units, windows, values = units[ok], windows[ok], values[ok]
    if values.size == 0:
        return np.zeros(0, np.int64), np.zeros(0)
    key = np.stack([windows, np.unique(units, return_inverse=True)[1]], axis=1)
    u, inv = np.unique(key, axis=0, return_inverse=True)
    inv = np.asarray(inv).ravel()
    s = np.bincount(inv, weights=values, minlength=len(u))
    if how == "mean":
        s = s / np.bincount(inv, minlength=len(u))
    return u[:, 0], s


def mean_se(v) -> tuple[float, float, int]:
    """(mean, sd/√n, n) of one window's values (sd with n − 1)."""
    v = np.asarray(v, float)
    n = v.size
    if n == 0:
        return np.nan, np.nan, 0
    return float(v.mean()), float(v.std(ddof=1) / np.sqrt(n)) if n > 1 else np.nan, n


def spearman_se(a, b) -> tuple[float, float, int]:
    """(ρ, se, n): Spearman's ρ of two samples; se = Fisher's 1/√(n − 3) on z(ρ) = atanh ρ carried back
    to ρ's scale, (1 − ρ²)/√(n − 3) (APP.md 9.9 P7)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    ok = np.isfinite(a) & np.isfinite(b)
    a, b = a[ok], b[ok]
    n = a.size
    if n < 4:
        return np.nan, np.nan, n
    ra, rb = rank01(a), rank01(b)
    if ra.std() == 0 or rb.std() == 0:
        return np.nan, np.nan, n
    rho = float(np.corrcoef(ra, rb)[0, 1])
    return rho, float((1 - rho ** 2) / np.sqrt(n - 3)), n


def wls_trend(mid, value, se) -> tuple[float, float, float]:
    """Weighted least squares of v_k on m_k with w_k = 1/se_k²: slope s = Σ w (m − m̄_w)(v − v̄_w) /
    Σ w (m − m̄_w)², se_s = 1/√Σ w (m − m̄_w)², z = s / se_s (ANALYSIS.md P7). Fewer than 2 usable
    windows -> NaN."""
    m, v, se = (np.asarray(x, float) for x in (mid, value, se))
    ok = np.isfinite(m) & np.isfinite(v) & np.isfinite(se) & (se > 0)
    m, v, w = m[ok], v[ok], 1 / se[ok] ** 2
    if m.size < 2:
        return np.nan, np.nan, np.nan
    mb, vb = (w * m).sum() / w.sum(), (w * v).sum() / w.sum()
    sxx = float((w * (m - mb) ** 2).sum())
    if sxx <= 0:
        return np.nan, np.nan, np.nan
    s = float((w * (m - mb) * (v - vb)).sum() / sxx)
    se_s = float(1 / np.sqrt(sxx))
    return s, se_s, s / se_s


def windows_table(custom: str, win, value_or_pairs, L: float, min_n: int, keep=None, spearman: bool = False) -> dict:
    """The rows of one custom: per window k (keep(k) true) with at least min_n units, its value and se,
    then the trend row. value_or_pairs = the values (or, for spearman, a tuple (a, b))."""
    out = {c: [] for c in COLUMNS}
    win = np.asarray(win, dtype=np.int64)
    mids, vals, ses, total = [], [], [], 0
    for k in np.unique(win):
        if keep is not None and not keep(int(k)):
            continue
        m = win == k
        if spearman:
            a, b = value_or_pairs
            v, se, n = spearman_se(np.asarray(a)[m], np.asarray(b)[m])
        else:
            v, se, n = mean_se(np.asarray(value_or_pairs, float)[m])
        if n < min_n:
            continue
        for c, x in zip(COLUMNS, (custom, int(k), k * L, (k + 1) * L, n, v, se, np.nan, np.nan, np.nan)):
            out[c].append(x)
        mids.append((k + 0.5)), vals.append(v), ses.append(se)
        total += n
    s, se_s, z = wls_trend(mids, vals, ses)
    for c, x in zip(COLUMNS, (custom, -1, np.nan, np.nan, total, np.nan, np.nan, s, se_s, z)):
        out[c].append(x)
    return out


# ---------------------------------------------------------------- the customs of a run
def year_medians(y: dict) -> dict[int, float]:
    """Each year's median wealth per member (money_pc + K_pc) over everyone alive."""
    yr = np.asarray(y["year"]).astype(int)
    w = np.asarray(y["money_pc"], float) + np.asarray(y.get("K_pc", np.zeros(yr.size)), float)
    order = np.argsort(yr, kind="mergesort")
    cut = np.flatnonzero(np.diff(yr[order])) + 1
    return {int(yr[r[0]]): float(np.median(w[r])) for r in np.split(order, cut) if r.size}


def against_median(values, years, med: dict) -> np.ndarray:
    m = np.array([med.get(int(np.floor(t)), np.nan) for t in years], float)
    return np.where(m > 0, np.asarray(values, float) / np.where(m > 0, m, 1), np.nan)


def goods_of(info) -> np.ndarray:
    """The goods of a gift event, read from its info ("goods=76.1"); 0 when absent."""
    out = np.zeros(len(info))
    for i, s in enumerate(info):
        s = str(s)
        if s.startswith("goods="):
            try:
                out[i] = float(s[6:])
            except ValueError:
                pass
    return out


def couple_years(y: dict) -> dict[str, np.ndarray]:
    """One row per couple and year (the partner with the smaller id first): ids, year, care, wage, sex."""
    year, pid, partner = (np.asarray(y[c]).astype(np.int64) for c in ("year", "id", "partner"))
    first = (partner >= 0) & (pid < partner)
    key = year * (pid.max() + 2) + pid
    order = np.argsort(key)
    want = year[first] * (pid.max() + 2) + partner[first]
    j = np.searchsorted(key[order], want)
    j = np.clip(j, 0, len(order) - 1)
    found = key[order][j] == want
    a = np.flatnonzero(first)[found]
    b = order[j[found]]
    out = {"year": year[a], "a": pid[a], "b": pid[b]}
    for c in ("care_mean", "wage_mean", "sex"):
        if c in y:
            out[c + "_a"], out[c + "_b"] = np.asarray(y[c], float)[a], np.asarray(y[c], float)[b]
    return out


def compute(run, settings: dict | None = None) -> dict[str, np.ndarray]:
    """Every custom of CUSTOMS that the run's logs allow -> the columns of digest/customs.parquet."""
    st = settings or app_settings()
    L, min_n = float(st["digest"]["gen_years"]), int(st["digest"]["min_cohort"])
    fertile = float(st["customs"]["fertile_years"])
    run = run if isinstance(run, Run) else Run(run)
    end = float(run.daily["year"][-1])
    y = run.yearly
    parts = []

    def win_of(t):
        return np.floor(np.asarray(t, float) / L).astype(np.int64)

    def add(custom, win, values, keep=None, spearman=False):
        parts.append(windows_table(custom, win, values, L, min_n, keep, spearman))

    pairs_path = os.path.join(run.path, "pairs.parquet")
    if os.path.exists(pairs_path):
        p = read_table(pairs_path)
        if len(p.get("day", [])):
            t = np.asarray(p["day"], float) / 365.0
            add("assortative_wealth", win_of(t), (p["wealth_a"], p["wealth_b"]), spearman=True)
            add("age_gap", win_of(t), np.abs(np.asarray(p["age_a"], float) - np.asarray(p["age_b"], float)))
    censored = lambda k: (k + 1) * L <= end - fertile  # noqa: E731
    ev = run.events if os.path.exists(os.path.join(run.path, "events.parquet")) else {}
    if ev and len(ev.get("type", [])):
        births = run.birth_year
        kids = [(m, births[c]) for c, (m, _) in run.parents.items() if m >= 0 and c in births]
        if kids:
            # every known child of each mother: the birth events and the children alive at the start
            # (born before year 0), so an interval ending in the first window is not cut at year 0
            mother = np.array([m for m, _ in kids], np.int64)
            t = np.array([b for _, b in kids], float)
            o = np.lexsort((t, mother))
            mo, tt = mother[o], t[o]
            same = mo[1:] == mo[:-1]
            sel = same & (tt[1:] >= 0)
            w, v = unit_means(mo[1:][sel], win_of(tt[1:][sel]), np.diff(tt)[sel])
            add("birth_spacing", w, v, keep=censored)
            firsts = np.r_[True, ~same]
            fm, ft = mo[firsts], tt[firsts]
            ok = (ft >= 0) & np.array([m in births for m in fm.tolist()], bool)   # first child born in the run
            age = ft[ok] - np.array([births[m] for m in fm[ok].tolist()])
            w, v = unit_means(fm[ok], win_of(ft[ok]), age)
            add("first_birth_age", w, v, keep=censored)
        med = year_medians(y)
        lv, g = run.ev("leave_home"), run.ev("gift")
        if len(lv.get("person", [])):
            gift = {}
            for pid, day, val, info in zip(g.get("person", []), g.get("day", []), g.get("value", []),
                                           goods_of(g.get("info", []))):
                gift[(int(pid), int(day))] = float(val) + float(info)
            amount = np.array([gift.get((int(a), int(d)), 0.0) for a, d in zip(lv["person"], lv["day"])])
            w, v = unit_means(lv["person"], win_of(lv["year"]), against_median(amount, lv["year"], med))
            add("leaving_gift", w, v)
        inh = run.ev("inherit")
        if len(inh.get("person", [])):
            w, v = unit_means(inh["person"], win_of(inh["year"]), against_median(inh["value"], inh["year"], med), how="sum")
            add("bequest", w, v)
    if all(c in y for c in ("partner", "care_mean", "wage_mean")):
        cy = couple_years(y)
        tot = cy["care_mean_a"] + cy["care_mean_b"]
        has = tot > 0
        unit = cy["a"] * (int(cy["b"].max(initial=0)) + 1) + cy["b"]
        diff = cy["wage_mean_a"] != cy["wage_mean_b"]
        lower = np.where(cy["wage_mean_a"] < cy["wage_mean_b"], cy["care_mean_a"], cy["care_mean_b"])
        m = has & diff
        w, v = unit_means(unit[m], win_of(cy["year"][m]), lower[m] / tot[m])
        add("care_lower_wage", w, v)
        if "sex_a" in cy:
            m = has & (cy["sex_a"] != cy["sex_b"])
            woman = np.where(cy["sex_a"] == 0, cy["care_mean_a"], cy["care_mean_b"])
            w, v = unit_means(unit[m], win_of(cy["year"][m]), woman[m] / tot[m])
            add("care_women", w, v)
    out = {c: [] for c in COLUMNS}
    for part in parts:
        for c in COLUMNS:
            out[c] += part[c]
    return {c: np.asarray(v, dtype=str if c == "custom" else (np.int64 if c in ("k", "n") else float))
            for c, v in out.items()}


# ---------------------------------------------------------------- by generation
def generations(ids, mother, father) -> np.ndarray:
    """g = 0 for a founder (no known parent), else 1 + the larger of the parents' generations; a
    parent never seen counts as a founder (ANALYSIS.md "By generation")."""
    ids = np.asarray(ids, np.int64)
    pos = {int(i): k for k, i in enumerate(ids.tolist())}
    mi = np.array([pos.get(int(m), -1) for m in np.asarray(mother).tolist()])
    fi = np.array([pos.get(int(f), -1) for f in np.asarray(father).tolist()])
    has = (np.asarray(mother) >= 0) | (np.asarray(father) >= 0)
    g = np.zeros(ids.size, np.int64)
    for _ in range(ids.size + 1):
        gm = np.where(mi >= 0, g[np.maximum(mi, 0)], 0)
        gf = np.where(fi >= 0, g[np.maximum(fi, 0)], 0)
        new = np.where(has, 1 + np.maximum(gm, gf), 0)
        if np.array_equal(new, g):
            break
        g = new
    return g


def by_generation(person, value, gen_of: dict, min_n: int) -> list[dict]:
    """Per generation: the mean over its people of their lifetime mean of the value (the rows given
    are the adult years), its sd/√n and n; generations under min_n people are skipped."""
    from load import group_mean
    ids, life = group_mean(person, value)
    g = np.array([gen_of.get(int(i), -1) for i in ids.tolist()], np.int64)
    rows = []
    for k in np.unique(g[g >= 0]):
        v = life[g == k]
        m, se, n = mean_se(v)
        if n >= min_n:
            rows.append({"g": int(k), "mean": m, "se": se, "n": n})
    return rows


def main(argv=None):
    for p in (argv if argv is not None else sys.argv[1:]):
        t = compute(p)
        for c in CUSTOMS:
            m = t["custom"] == c
            if not m.any():
                continue
            w = m & (t["k"] >= 0)
            tr = m & (t["k"] == -1)
            vals = " ".join(f"{v:.3f}" for v in t["value"][w])
            print(f"{c:18s} {vals}  | slope {t['slope'][tr][0]:+.4f} z {t['z'][tr][0]:+.1f}")


if __name__ == "__main__":
    main()
