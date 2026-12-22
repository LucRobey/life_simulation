"""A household's year (MODEL.md A9.1): where the money of one home went, by hand and in whole worlds."""
import numpy as np
import pytest

from conftest import make_cfg, make_world
from lifesim import genetics
from lifesim import households as Hh
from lifesim import invariants
from lifesim.state import GI


def yearly(w, year=-1):
    return {k: v[year] for k, v in w.log.yearly.items()}


def add_child(w, age, hid, mother, father):
    p = w.st.p
    i = int(p.add(1)[0])
    p.alive[i], p.home[i], p.hh[i] = True, True, hid
    p.birth_day[i] = w.day - int(round(age * 365))
    p.mother[i], p.father[i] = mother, father
    return i


def family(only, money=1000.0, **cfg):
    """Household 0: persons 0 and 1, both 40; person 2 lives alone in household 2."""
    w = make_world(make_cfg(sim__n0=3, mortality__a_G=0.0, **cfg), seed=0, only=only)
    p, hh = w.st.p, w.st.hh
    p.birth_day[:3] = -40 * 365
    p.partner[[0, 1]] = [1, 0]
    p.hh[1] = 0
    hh.m[:3] = [money, 0.0, 50.0]
    Hh.dissolve(w.st, 1)
    hh.m_start[: hh.n] = hh.m[: hh.n]
    return w


def test_a_couple_a_student_and_a_leaver_by_hand():
    w = family({"education", "lifecycle"}, prices__p_food=2.0)
    p, hh, ed = w.st.p, w.st.hh, w.cfg.education
    w.p_food = 2.0
    p.genome[[0, 1], GI["altruism"]] = [0.0, 0.0]                    # alpha = 1/2 for both parents
    assert genetics.altruism(p.genome[[0]])[0] == 0.5
    student = add_child(w, 15.5, 0, 0, 1)
    p.school[student], p.school_day[student] = 1, w.day
    leaver = add_child(w, 18, 0, 0, 1)
    fee = ed.c1 * 2.0
    w.step()                                       # day 0: the fee is paid, then the leaver goes
    gift = 0.5 * (1000.0 - fee) / 4                # alpha x money per member, four in the home
    new = p.hh[leaver]
    assert hh.acc_tuition[0] == pytest.approx(fee) and hh.acc_given[0] == pytest.approx(gift)
    assert hh.acc_brought[new] == pytest.approx(gift) and hh.m_start[new] == 0.0
    assert hh.m[0] == pytest.approx(1000.0 - fee - gift)
    gap, came = invariants.household_balance(hh, w.st.alive_households())
    assert np.abs(gap).max() < 1e-9 and came[0] == 1000.0


def test_the_minors_food_is_what_the_minors_ate():
    w = family({"spending"}, money=1e6)
    p, hh = w.st.p, w.st.hh
    w.p_food = 3.0
    kid = add_child(w, 5, 0, 0, 1)
    p.h[[0, 1, kid]] = [0.2, 0.3, 0.4]
    before = p.h[[0, 1, kid]].copy()
    w.step()
    units = (before - p.h[[0, 1, kid]]) / w.cfg.needs.r_h              # hunger removed, in units of food
    assert units[2] > 0
    assert hh.acc_food[0] == pytest.approx(3.0 * units.sum())
    assert hh.acc_food_minors[0] == pytest.approx(3.0 * units[2])


def test_an_estate_and_its_tax_are_inherited():
    w = family({"mortality"}, family__tau=0.2, mortality__mu_starve=1e9)
    p, hh = w.st.p, w.st.hh
    p.mother[2] = 0
    p.h[[0, 1]] = 1.0
    w.step()
    assert not hh.alive[0] and hh.m[2] == pytest.approx(50.0 + 1000.0)      # 800 as the heir, 200 of tax: the only home left
    assert hh.acc_inherited[2] == pytest.approx(1000.0)


def test_a_partner_brings_their_money():
    w = family(set())
    Hh.merge(w.st, 0, 2)
    assert w.st.hh.acc_brought[0] == 50.0
    assert invariants.household_balance(w.st.hh, w.st.alive_households())[0].tolist() == [0.0]


def test_every_year_balances_and_the_next_starts_with_what_is_left():
    cfg = make_cfg(sim__n0=150, founders__mode="stable", family__tau=0.3)
    w = make_world(cfg, seed=5)
    w.run(6)
    rows = [yearly(w, k) for k in range(6)]
    for y in rows:
        came = y["hh_start_year"] + y["hh_income_year"] + y["hh_inherited_year"] + y["hh_brought_year"]
        went = y["hh_food_year"] + y["hh_comfort_year"] + y["hh_tuition_year"] + y["hh_given_year"]
        assert np.abs(came - went - y["money_hh"]).max() < 1e-7
        assert (y["hh_food_minors_year"] <= y["hh_food_year"] + 1e-9).all()
        assert ((y["hh_minors"] >= 0) & (y["hh_minors"] <= y["n_hh"])).all()
        for h in np.unique(y["hh"]):
            assert (y["age"][y["hh"] == h] < 18).sum() == y["hh_minors"][y["hh"] == h][0]
    for a, b in zip(rows, rows[1:]):
        left = dict(zip(a["hh"].tolist(), a["money_hh"].tolist()))
        assert all(s == left.get(h, 0.0) for h, s in zip(b["hh"].tolist(), b["hh_start_year"].tolist()))
    for k in ("hh_tuition_year", "hh_given_year", "hh_brought_year", "hh_inherited_year", "hh_food_minors_year"):
        assert max(y[k].max() for y in rows) > 0, k                  # every flow did happen


@pytest.mark.parametrize("flow", ["acc_tuition", "acc_given", "acc_brought", "acc_inherited", "m_start", "acc_food"])
def test_a_flow_that_is_not_counted_is_caught(flow):
    w = make_world(make_cfg(sim__n0=20), seed=1)
    invariants.check_household_year(w)
    getattr(w.st.hh, flow)[3] += 1.0
    with pytest.raises(invariants.InvariantError, match="household 3 does not balance"):
        invariants.check_household_year(w)
