"""Catching up (docs/ANALYSIS.md "Catching up", findings/F-011)."""
import math

import numpy as np
import pytest

from app_fixtures import DEFAULT_CFG  # noqa: F401,I001 (puts analysis/ and src/ on the path first)
import catchup as K
from lifesim.config import Cfg
from lifesim.systems import labor

CFG = Cfg(DEFAULT_CFG)


# ---------------------------------------------------------------- how often
def test_the_chance_and_its_se_by_hand():
    # x = 1, 3 against y = 2, 3: x1 beats none, x2 beats 2 and ties 3 -> u = (0, .75), C = .375
    # y1 is beaten by x2 only (.5), y2 tied by x2 only (.25): v = (.5, .25)
    c = K.chance([1, 3], [2, 3], [10, 11], [12, 13])
    assert c["C"] == pytest.approx(0.375) and (c["nx"], c["ny"]) == (2, 2)
    var = (0.375 / 2) ** 2 * 2 + (0.125 / 2) ** 2 * 2
    assert c["se"] == pytest.approx(math.sqrt(var))


def test_siblings_add_their_errors_before_squaring():
    # x2 (+.375/2) and y1 (+.125/2) are one family: their errors add, then are squared
    c = K.chance([1, 3], [2, 3], [10, 11], [11, 13])
    var = (0.375 / 2) ** 2 + (0.375 / 2 + 0.125 / 2) ** 2 + (0.125 / 2) ** 2
    assert c["se"] == pytest.approx(math.sqrt(var))


def test_swapping_the_groups_gives_one_minus():
    rng = np.random.default_rng(0)
    x, y = rng.integers(0, 9, 40), rng.integers(2, 12, 55)
    fx, fy = rng.integers(0, 30, 40), rng.integers(0, 30, 55)
    a, b = K.chance(x, y, fx, fy), K.chance(y, x, fy, fx)
    assert a["C"] == pytest.approx(1 - b["C"]) and a["se"] == pytest.approx(b["se"])


def test_the_se_of_the_chance_is_calibrated_with_families():
    rng, z = np.random.default_rng(1), []
    for _ in range(300):                       # 60 families of 3 per group, half of the variance shared by siblings
        fx, fy = np.repeat(np.arange(60), 3), np.repeat(np.arange(60, 120), 3)
        x, y = (rng.normal(size=60)[f % 60] + rng.normal(size=180) for f in (fx, fy))
        c = K.chance(x, y, fx, fy)
        z.append((c["C"] - 0.5) / c["se"])
    assert np.std(z) == pytest.approx(1.0, abs=0.13) and abs(np.mean(z)) < 0.2


def test_the_first_age_at_even_odds():
    assert K.first_even([16, 18, 19, 20], [0.1, 0.3, 0.5, 0.4]) == 19
    assert K.first_even([16, 18], [0.1, 0.3]) is None


# ---------------------------------------------------------------- the head start
def world(rng, h, d=0.1, fams=500, kids=3, shared=0.15):
    n = fams * kids
    fam = np.repeat(np.arange(fams), kids)
    o = rng.uniform(size=fams)[fam]
    traits = {t: rng.uniform(0.05, 0.95, n) for t in K.TRAITS}
    traits["D"] = np.clip(traits["D"] * 0.7 + 0.3 * o, 0, 1)            # rich homes raise disciplined children
    z = (traits["D"] - traits["D"].mean()) / traits["D"].std()
    R = 0.3 + h * o + d * z + shared * rng.normal(size=fams)[fam] + 0.1 * rng.normal(size=n)
    return R, o, traits, fam


def test_a_planted_head_start_comes_back_and_none_gives_z_of_spread_one():
    rng, z0, zp = np.random.default_rng(2), [], []
    for _ in range(150):
        r = K.head_start(*world(rng, 0.0))
        z0.append(r["h"] / r["se"])
        zp += [r["t"][K.TRAITS.index(t)] for t in K.PLACEBOS]
    assert np.std(z0) == pytest.approx(1.0, abs=0.18) and abs(np.mean(z0)) < 0.25   # D's effect does not leak into h
    assert np.std(zp) == pytest.approx(1.0, abs=0.15)
    r = K.head_start(*world(rng, 0.4))
    assert abs(r["h"] - 0.4) < 4 * r["se"] and r["b"][K.TRAITS.index("D")] == pytest.approx(0.1, abs=0.02)


# ---------------------------------------------------------------- leaving home
def test_years_since_leaving_on_each_side_of_the_day():
    # the row of year y is written at the end of its day 365 (y + 1) - 1; leaving on day 3700 is in year 10 (3650-4014)
    assert K.years_since([8, 9, 10, 11], [3700] * 4).tolist() == [-2, -1, 0, 1]
    assert K.years_since([9, 10], [3650] * 2).tolist() == [-1, 0]       # first day of year 10
    assert K.years_since([9, 10], [3649] * 2).tolist() == [0, 1]        # last day of year 9: that year's row is after
    assert K.years_since([10], [-1]).tolist() == [K.NEVER]              # never left


def test_a_gift_is_its_money_plus_its_goods():
    assert K.gift_values([5.5, 0.0], ["goods=237.1", "goods=3.0"]).tolist() == [242.6, 3.0]


# ---------------------------------------------------------------- the wage lead
def test_the_wage_split_adds_up_and_finds_the_one_thing_that_differs():
    n = 50
    mk = lambda S, E, e: {"S": np.full(n, S), "E": np.full(n, E), "e": np.full(n, e),           # noqa: E731
                          "w": np.asarray(labor.wage(CFG, np.full(n, S), np.full(n, E), np.full(n, e)))}
    base = mk(0.5, 1.0, 0.8)
    for key, other in (("skill", mk(0.7, 1.0, 0.8)), ("diploma", mk(0.5, 2.0, 0.8)), ("effort", mk(0.5, 1.0, 1.0))):
        s = K.wage_split(CFG, other, base)
        assert s[key] == pytest.approx(s["total"]) and s["total"] > 0
        assert all(abs(s[k]) < 1e-12 for k in ("skill", "diploma", "effort", "rest") if k != key)
    a, b = mk(0.8, 0.0, 0.9), mk(0.4, 2.0, 0.6)
    s, r = K.wage_split(CFG, a, b), K.wage_split(CFG, b, a)
    assert s["skill"] + s["diploma"] + s["effort"] == pytest.approx(s["total"]) and s["rest"] == pytest.approx(0, abs=1e-12)
    assert all(s[k] == pytest.approx(-r[k]) for k in ("skill", "diploma", "effort", "total"))
    # by hand: B goes from 1 + .4 + .6 = 2 to 1.8; skill first: ln(2.4/2), skill last: ln(1.8/1.4)
    assert s["skill"] == pytest.approx((math.log(2.4 / 2) + math.log(1.8 / 1.4)) / 2)


# ---------------------------------------------------------------- who
def test_the_children_of_a_run_their_origin_and_the_groups():
    # ten children aged 12 in year 5 (wealth 0..9), one adult, and a child who was 12 before the burn-in
    n = 10
    row = {"year": [5] * n + [5, 2], "id": list(range(n)) + [50, 51], "age": [12] * n + [40, 12],
           "mother": [100, 100] + list(range(102, 102 + n - 2)) + [-1, 100],
           "money_pc": [0.0] * (n + 2), "K_pc": list(range(n)) + [3.5, 1.0]}
    y = {k: np.asarray(v) for k, v in row.items()}
    y |= {t: np.full(n + 2, 0.5) for t in K.TRAITS}
    y["D"] = np.array([.9, .1] + [.5] * 6 + [.1, .9] + [.5, .5])
    y["I"] = np.array([.9] + [.5] * 9 + [.5, .5])
    y["rank"] = K.wealth_rank(y)
    kids = K.children(y, burn=3, origin_age=12)
    assert kids["id"].tolist() == list(range(n)) and kids["fam"][0] == kids["fam"][1] != kids["fam"][2]
    assert kids["o"] == pytest.approx((np.arange(n) + 0.5) / n)          # among the children only: the adult is out
    poor, rich = K.groups(kids, 0.2)
    assert kids["id"][poor].tolist() == [0] and kids["id"][rich].tolist() == [8]


# ---------------------------------------------------------------- a whole run, planted
def planted_run(path, seed=5, n=600, years=100):
    """n children born in year 30, wealth = their home's until their own leaving day (18, or 22 for a third of them),
    then luck alone. Gift = 10 x origin in money and 20 x origin in goods. Events are written in a shuffled order."""
    import json

    import yaml
    from app_fixtures import write_table
    path.mkdir()
    rng = np.random.default_rng(seed)
    ids = rng.permutation(np.arange(1000, 1000 + n))
    born = 365 * 30 + rng.integers(0, 365, n)
    o, late = (rng.permutation(n) + 0.5) / n, rng.random(n) < 1 / 3        # evenly spread, so o is its own rank
    leave = born + 365 * np.where(late, 22, 18)
    traits = {t: rng.uniform(0.05, 0.95, n) for t in K.TRAITS}
    rows = {k: [] for k in K.YEARLY}
    for y in range(30, years):
        end = 365 * (y + 1) - 1
        home = end < leave
        row = {"year": np.full(n, y), "id": ids, "age": (end + 1 - born) / 365, "mother": np.arange(n) // 2,
               "n_hh": np.full(n, 2), "money_pc": np.zeros(n), "K_pc": np.where(home, o, rng.uniform(size=n)),
               "wage_mean": np.where(home, 0.0, 2.0), "effort_mean": np.full(n, 0.8), "skill": np.full(n, 0.5),
               "edu": np.zeros(n), **traits}
        for k in rows:
            rows[k].append(row[k])
    write_table(path / "yearly.parquet", {k: np.concatenate(v) for k, v in rows.items()})
    ev = [(d, t, i, v, info) for t, day, val, inf in (("birth", born, born * 0.0, None), ("leave_home", leave, born * 0.0, None),
                                                      ("gift", leave, 10 * o, 20 * o))
          for d, i, v, info in zip(day, ids, val, [""] * n if inf is None else [f"goods={x}" for x in inf])]
    ev = [ev[i] for i in rng.permutation(len(ev))]
    write_table(path / "events.parquet", {
        "day": np.array([e[0] for e in ev]), "type": np.array([e[1] for e in ev]), "person": np.array([e[2] for e in ev]),
        "other": np.full(len(ev), -1), "value": np.array([float(e[3]) for e in ev]), "info": np.array([e[4] for e in ev]),
        "year": np.array([e[0] / 365 for e in ev])})
    (path / "config.yaml").write_text(yaml.safe_dump(DEFAULT_CFG), encoding="utf-8")
    (path / "meta.json").write_text(json.dumps({"years": years}), encoding="utf-8")
    return path


def test_a_planted_run_loses_the_head_start_on_each_persons_own_day(tmp_path):
    from settings import app_settings
    s = K.study(planted_run(tmp_path / "planted"), app_settings())
    assert s["n"] == 600
    h = {t: e["h"] for t, e in zip(s["taus"], s["event"])}
    assert h[-1] > 0.6 and abs(h[0]) < 0.2 and abs(h[3]) < 0.2          # some neighbours still home: h(-1) is below 1
    at = lambda k, a: s[k][s["split_ages"].index(a)]["h"]               # noqa: E731
    assert at("early", 17) > 0.6 and abs(at("early", 20)) < 0.2         # 18 for these
    assert at("late", 20) > 0.6 and abs(at("late", 23)) < 0.25          # 22 for those
    assert s["home"]["h"] > 0.6 and abs(s["gone"]["h"]) < 0.2
    assert s["gift"]["b"] == pytest.approx(30, rel=1e-6)                # 30 x origin, whatever the order of the events
    assert s["wealth"][0]["C"] < 0.02 and s["wage"]["C"] == pytest.approx(0.5)      # all wages equal: ties count half
