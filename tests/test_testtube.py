"""M12, T6: the test tube (MODEL.md C8). The real engine on one household built by hand: the same
seed gives the same days, the invariants hold every day, the price is the frozen market's, nobody
pairs, and the daily money adds up."""
import numpy as np
import pytest

from lifesim import testtube
from lifesim.config import load
from lifesim.sim import World
from lifesim.state import T
from lifesim.systems import market

from app_fixtures import ROOT  # noqa: I001

CFG = load(ROOT / "config" / "default.yaml")
FAMILY = {"money": 200.0, "K": 600.0,
          "adults": [{"sex": 0, "age": 30, "traits": {"I": 0.8, "D": 0.6}, "S": 0.5, "E": 1},
                     {"sex": 1, "age": 33, "traits": {"D": 0.3, "G": 0.9}, "S": 0.7, "E": 0}],
          "kids": [{"sex": 1, "age": 13}, {"sex": 0, "age": 11}]}


@pytest.fixture(scope="module")
def year():
    return testtube.run(CFG, FAMILY, seed=3, years=1, n_market=1500)


def test_same_seed_same_days_and_another_seed_other_days(year):
    again = testtube.run(CFG, FAMILY, seed=3, years=1, n_market=1500)
    for d in (again, year):
        d.pop("runtime_s", None)
    assert again == year
    other = testtube.run(CFG, FAMILY, seed=4, years=1, n_market=1500)
    other.pop("runtime_s")
    assert other["people"] != year["people"]


def test_the_household_is_the_one_built():
    w = World(testtube.tube_config(CFG, FAMILY, 1500), seed=3)
    p, ids = w.st.p, w.st.alive_ids()
    assert ids.size == 4 and np.unique(p.hh[ids]).size == 1
    assert p.traits[0, T["I"]] == pytest.approx(0.8) and p.traits[1, T["G"]] == pytest.approx(0.9)
    assert p.traits[0, T["A"]] == pytest.approx(0.5)
    assert p.partner[0] == 1 and p.partner[1] == 0
    assert list(p.mother[2:4]) == [0, 0] and list(p.father[2:4]) == [1, 1] and p.home[2:4].all()
    assert p.S[1] == 0.7 and p.edu[0] == 1
    hid = p.hh[0]
    assert w.st.hh.m[hid] == 200.0 and w.st.hh.K[hid] == 600.0 and w.st.hh.a[hid] == 150.0
    assert w.age(ids)[2] == pytest.approx(13, abs=1e-2)


def test_one_parent_children_copy_that_parent():
    one = {**FAMILY, "adults": FAMILY["adults"][1:]}
    w = World(testtube.tube_config(CFG, one, 1500), seed=1)
    p = w.st.p
    assert p.partner[0] == -1 and list(p.father[1:3]) == [0, 0] and list(p.mother[1:3]) == [-1, -1]


def test_price_is_the_frozen_markets_and_a_normal_world_counts_the_living(year):
    p = CFG.prices.p_food * (1500 / CFG.malthus.N_ref) ** CFG.malthus.eta
    assert year["price"] == pytest.approx([p] * year["days"])
    assert market.market_population(CFG, 37) == 37
    assert market.market_population(testtube.tube_config(CFG, FAMILY, 1500), 4) == 1500
    flat = CFG.copy()
    flat.malthus["eta"] = 0.0
    assert set(testtube.run(flat, FAMILY, seed=3, years=0.1, n_market=1500)["price"]) == {CFG.prices.p_food}


def test_invariants_every_day_and_nobody_pairs():
    single = {**FAMILY, "adults": [{"sex": 0, "age": 25}], "kids": []}
    w = World(testtube.tube_config(CFG, single, 1500), seed=2)
    assert w.cfg.sim.invariants_every == 1
    d = testtube.run(CFG, single, seed=2, years=1, n_market=1500)
    assert d["days"] == 365 and not [e for e in d["events"] if e["type"] == "pair"]


def test_shape_and_money_adds_up(year):
    n = year["days"]
    assert n == 365 and year["stopped"] == ""
    assert set(year["hh"]) == {"m", "K", "a", "lam", "income", "food", "comfort"}
    assert all(len(v) == n for v in year["hh"].values())
    assert [m["role"] for m in year["members"]][:4] == ["adult", "adult", "child", "child"]
    for m in year["members"]:
        row = year["people"][str(m["id"])]
        assert set(row) == {"age", "h", "F", "e", "t", "wage", "H", "school"}
        assert all(len(v) == n for v in row.values())
        assert row["age"][m["first"]] is not None and row["age"][m["last"]] is not None
    hh = {k: np.array(v, float) for k, v in year["hh"].items()}
    # money tonight = money last night + the day's income - food - comfort (no school fees, no gifts here)
    dm = np.diff(hh["m"])
    flow = hh["income"][1:] - hh["food"][1:] - hh["comfort"][1:]
    assert np.allclose(dm, flow, atol=2e-4)
    adults = [year["people"][str(i)] for i in (0, 1)]
    wages = np.nansum([np.array(a["wage"], float) for a in adults], axis=0)
    assert np.allclose(hh["income"], wages, atol=2e-4)
