"""Lenses: three islands per measure (docs/ANALYSIS.md "Lenses", app panel B10, milestone M7b).

A lens cuts the people alive in year t into three classes by one value v(i, t) with two lines
c1 < c2 fixed for the whole run:  k = 0 if v < c1,  2 if v >= c2,  1 otherwise  (the hunger lens
closes its first class: k = 0 if v <= c1, "no hunger at all"). A lens may count only an age band.

    compute(yearly, settings)  -> {"counts": table, "lines": {lens: (c1, c2, lo, hi)}}
    sample(yearly, settings)   -> {"members": table, "homes": table, "people": table}
    write(run, out_dir, settings)   digest/lenses.parquet, lenses_members.parquet,
                                    lenses_homes.parquet, lenses_people.parquet

digest/lenses.parquet: one row per (lens, year, class k), over EVERYONE (not the sample):
    lens, year, k, n, arrivals, departures, to_0, to_1, to_2, c1, c2, age_lo, age_hi
    to_l = M_kl(t): people in class k in t - 1 and in class l in t (both years inside the lens);
    arrivals a_k(t): in class k in t, not inside the lens in t - 1 (born, came of age, entered the band);
    departures d_k(t): in class k in t - 1, not inside in t (died, left the band). The first year is
    all arrivals. Two identities are asserted for every lens and year:
        n_l(t) = sum_k M_kl(t) + a_l(t),      n_k(t - 1) = sum_l M_kl(t) + d_k(t).
    age_lo / age_hi: the band (NaN = no bound).

The sample (the homes of The years): every person of the households whose id is a multiple of
lenses.sample_every, year by year, so a household is followed for its whole life.
    lenses_members.parquet  year, hh, id, age, ratio, H, hunger, edu, kids, wage, k_<lens> (-1 = outside)
    lenses_homes.parquet    year, hh, ratio, smoke, k_money, k_happiness, k_hunger
        ratio = (money_pc + K_pc) / that year's median over everyone; smoke = every member's mean
        hunger of the year is 0; a home's class: money by its wealth per member, happiness by its
        members' mean H, hunger by its hungriest member (ANALYSIS.md "Homes in a lens").
    lenses_people.parquet   id, sex, birth, I..G (traits), last (last year alive anywhere; -1 = alive at the end)
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

TRAITS = ["I", "D", "A", "W", "P", "C", "G"]
HOME_LENSES = ("money", "happiness", "hunger")
LENSES = ("money", "happiness", "hunger", *(f"gene_{g}" for g in TRAITS), "education", "age", "family", "wage")
SOURCE = {"happiness": "H_mean", "hunger": "hunger_mean", "education": "edu", "family": "n_children",
          "wage": "wage_mean", **{f"gene_{g}": g for g in TRAITS}}


def classes(v, c1, c2, closed=False) -> np.ndarray:
    """0 below c1 (or at c1 when closed), 2 from c2, 1 between."""
    v = np.asarray(v, dtype=float)
    low = v <= c1 if closed else v < c1
    return np.where(low, 0, np.where(v >= c2, 2, 1)).astype(np.int8)


def wealth_ratio(y: dict) -> np.ndarray:
    """(money_pc + K_pc) / the year's median over everyone (NaN when the median is not positive)."""
    w = np.asarray(y["money_pc"], dtype=float) + np.asarray(y.get("K_pc", 0.0), dtype=float)
    years = np.asarray(y["year"]).astype(int)
    out = np.full(len(w), np.nan)
    for yr in np.unique(years):
        m = years == yr
        med = np.median(w[m])
        if med > 0:
            out[m] = w[m] / med
    return out


def thirds(v, m) -> tuple[float, float]:
    """The founders' thirds: q1/3 and q2/3 of v over the rows m (the first year)."""
    v = np.asarray(v, dtype=float)[m]
    v = v[np.isfinite(v)]
    if not v.size:
        return (np.nan, np.nan)
    a, b = np.quantile(v, [1 / 3, 2 / 3])
    return float(a), float(b)


def lens_values(y: dict, settings: dict) -> dict:
    """{lens: (value per row, c1, c2, age_lo, age_hi, closed)} for every lens the table can make."""
    L, sm = settings["lenses"], settings["summary"]
    adult, retire = float(sm["adult_age"]), float(sm["retire_age"])
    years = np.asarray(y["year"]).astype(int)
    first = years == years.min()
    age = np.asarray(y["age"], dtype=float)
    out = {}
    if "money_pc" in y:
        out["money"] = (wealth_ratio(y), *map(float, L["money"]), None, None, False)
    if "H_mean" in y:
        out["happiness"] = (np.asarray(y["H_mean"], float), *map(float, L["happiness"]), None, None, False)
    if "hunger_mean" in y:
        out["hunger"] = (np.asarray(y["hunger_mean"], float), *map(float, L["hunger"]), None, None, True)
    for g in TRAITS:
        if g in y:
            out[f"gene_{g}"] = (np.asarray(y[g], float), *thirds(y[g], first), None, None, False)
    if "edu" in y:
        out["education"] = (np.asarray(y["edu"], float), 1.0, 2.0, adult, None, False)
    out["age"] = (age, adult, retire, None, None, False)
    if "n_children" in y:
        out["family"] = (np.asarray(y["n_children"], float), *map(float, L["family"]), adult, None, False)
    if "wage_mean" in y:
        working = first & (age >= adult) & (age < retire)
        out["wage"] = (np.asarray(y["wage_mean"], float), *thirds(y["wage_mean"], working), adult, retire, False)
    return out


def inside_band(age, lo, hi) -> np.ndarray:
    m = np.ones(len(age), bool)
    if lo is not None:
        m &= age >= lo
    if hi is not None:
        m &= age < hi
    return m


def count(years, ids, k, inside) -> dict[str, np.ndarray]:
    """n, moves M (year x 3 x 3), arrivals and departures per year and class (module doc).
    years, ids: one row per person and year; k: class of the row; inside: the row counts."""
    years, ids = np.asarray(years).astype(np.int64), np.asarray(ids).astype(np.int64)
    k, inside = np.asarray(k).astype(np.int64), np.asarray(inside, bool)
    ys = np.unique(years)
    y0, ny = int(ys.min()), int(ys.max() - ys.min() + 1)
    order = np.lexsort((years, ids))
    yy, ii, kk, inn = years[order] - y0, ids[order], k[order], inside[order]
    # link each row to the same person's row of the year before (sorted by person, then year)
    prev = np.zeros(len(yy), bool)
    prev[1:] = (ii[1:] == ii[:-1]) & (yy[1:] == yy[:-1] + 1)
    nxt = np.zeros(len(yy), bool)
    nxt[:-1] = prev[1:]
    was_in = np.zeros(len(yy), bool)
    was_in[1:] = prev[1:] & inn[:-1]
    stays_in = np.zeros(len(yy), bool)
    stays_in[:-1] = nxt[:-1] & inn[1:]
    n = np.zeros((ny, 3), np.int64)
    np.add.at(n, (yy[inn], kk[inn]), 1)
    M = np.zeros((ny, 3, 3), np.int64)
    mv = np.flatnonzero(inn & was_in)
    np.add.at(M, (yy[mv], kk[mv - 1], kk[mv]), 1)
    arr = np.zeros((ny, 3), np.int64)
    a = inn & ~was_in
    np.add.at(arr, (yy[a], kk[a]), 1)
    dep = np.zeros((ny, 3), np.int64)
    d = inn & ~stays_in & (yy + 1 < ny)                        # gone the next year (the last year has no next)
    np.add.at(dep, (yy[d] + 1, kk[d]), 1)
    return {"years": np.arange(y0, y0 + ny), "n": n, "M": M, "arrivals": arr, "departures": dep}


def check(c: dict, lens: str = "") -> None:
    """The two identities of every year (ANALYSIS.md): a broken one is a bug."""
    n, M, a, d = c["n"], c["M"], c["arrivals"], c["departures"]
    assert np.array_equal(n, M.sum(axis=1) + a), f"lens {lens}: n_l(t) != sum_k M_kl(t) + a_l(t)"
    before = np.vstack([np.zeros((1, 3), np.int64), n[:-1]])
    assert np.array_equal(before, M.sum(axis=2) + d), f"lens {lens}: n_k(t-1) != sum_l M_kl(t) + d_k(t)"


def compute(y: dict, settings: dict) -> dict:
    """The lens counts over everyone (module doc) and each lens's lines, both identities checked."""
    years, ids = np.asarray(y["year"]).astype(int), np.asarray(y["id"]).astype(int)
    age = np.asarray(y["age"], dtype=float)
    rows = {k: [] for k in ("lens", "year", "k", "n", "arrivals", "departures", "to_0", "to_1", "to_2",
                            "c1", "c2", "age_lo", "age_hi")}
    lines, klass = {}, {}
    for name, (v, c1, c2, lo, hi, closed) in lens_values(y, settings).items():
        k = classes(v, c1, c2, closed)
        inside = inside_band(age, lo, hi)
        c = count(years, ids, k, inside)
        check(c, name)
        lines[name] = (c1, c2, lo, hi)
        klass[name] = np.where(inside, k, -1).astype(np.int8)
        for t, yr in enumerate(c["years"]):
            for kk in range(3):
                for key, val in (("lens", name), ("year", int(yr)), ("k", kk), ("n", c["n"][t, kk]),
                                 ("arrivals", c["arrivals"][t, kk]), ("departures", c["departures"][t, kk]),
                                 ("to_0", c["M"][t, kk, 0]), ("to_1", c["M"][t, kk, 1]), ("to_2", c["M"][t, kk, 2]),
                                 ("c1", c1), ("c2", c2), ("age_lo", np.nan if lo is None else lo),
                                 ("age_hi", np.nan if hi is None else hi)):
                    rows[key].append(val)
    table = {k: np.asarray(v) for k, v in rows.items()}
    for key in ("n", "arrivals", "departures", "to_0", "to_1", "to_2", "year", "k"):
        table[key] = table[key].astype(np.int64)
    return {"counts": table, "lines": lines, "classes": klass}


def sample(y: dict, settings: dict, klass: dict) -> dict:
    """The followed households (module doc): members, homes and people tables."""
    L = settings["lenses"]
    every = int(L["sample_every"])
    years, ids, hh = (np.asarray(y[c]).astype(np.int64) for c in ("year", "id", "hh"))
    ratio = wealth_ratio(y)
    get = lambda c, fill=0.0: np.asarray(y[c], float) if c in y else np.full(len(years), fill)  # noqa: E731
    H, hunger = get("H_mean", np.nan), get("hunger_mean")
    m = np.flatnonzero(hh % every == 0)
    members = {"year": years[m], "hh": hh[m], "id": ids[m], "age": np.asarray(y["age"], float)[m],
               "ratio": ratio[m], "H": H[m], "hunger": hunger[m], "edu": get("edu")[m].astype(np.int64),
               "kids": get("n_children")[m].astype(np.int64), "wage": get("wage_mean")[m]}
    for name, k in klass.items():
        members[f"k_{name}"] = k[m]
    # the homes: one row per (year, household)
    key = years[m] * (int(hh.max()) + 1) + hh[m]
    u, first, inv = np.unique(key, return_index=True, return_inverse=True)
    hm = {"year": years[m][first], "hh": hh[m][first], "ratio": ratio[m][first]}
    hungriest = np.full(len(u), -np.inf)
    np.maximum.at(hungriest, inv, hunger[m])
    meanH = np.bincount(inv, weights=np.nan_to_num(H[m])) / np.bincount(inv)
    hm["smoke"] = hungriest <= 0
    c = lambda lens: tuple(map(float, L[lens]))  # noqa: E731
    hm["k_money"] = classes(hm["ratio"], *c("money"))
    hm["k_happiness"] = classes(meanH, *c("happiness"))
    hm["k_hunger"] = classes(hungriest, *c("hunger"), closed=True)
    # the people of the sample: sex, birth year, traits, last year alive anywhere
    order = np.lexsort((years, ids))
    last_row = np.r_[ids[order][1:] != ids[order][:-1], True]
    last = dict(zip(ids[order][last_row].tolist(), years[order][last_row].tolist()))
    end = int(years.max())
    pid, at = np.unique(ids[m], return_index=True)
    rows = m[at]
    people = {"id": pid, "sex": get("sex")[rows].astype(np.int64),
              "birth": np.round(years[rows] - np.asarray(y.get("age_exact", y["age"]), float)[rows]).astype(np.int64),
              "last": np.array([-1 if last[int(p)] == end else last[int(p)] for p in pid], np.int64)}
    for g in TRAITS:
        people[g] = get(g, np.nan)[rows]
    return {"members": members, "homes": hm, "people": people}


PARTS = ("lenses", "lenses_members", "lenses_homes", "lenses_people")


def write(y: dict, out_dir, settings: dict) -> None:
    """digest/lenses.parquet and the sample's three tables (module doc)."""
    out_dir = Path(out_dir)
    c = compute(y, settings)
    s = sample(y, settings, c["classes"])
    for name, table in zip(PARTS, (c["counts"], s["members"], s["homes"], s["people"])):
        pq.write_table(pa.table(table), out_dir / f"{name}.parquet")
