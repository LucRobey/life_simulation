"""Death of the last adult of a household and inheritance (MODEL.md A8, A9).

Small worlds built by hand. Only the mortality system runs; aging is switched off (a_G = 0) and
the people we want dead are put at h = 1 with an enormous starvation hazard, so exactly they
die on the next step. w.step() runs the ledger check and the invariants, so every scenario also
checks that money is accounted for.
"""
import numpy as np

from conftest import make_cfg, make_world
from lifesim import households as Hh


def small_world(n0, money, tau=0.0):
    cfg = make_cfg(sim__n0=n0, mortality__a_G=0.0, mortality__mu_starve=1e9, family__tau=tau)
    w = make_world(cfg, seed=0, only={"mortality"})
    p, hh = w.st.p, w.st.hh
    p.birth_day[:n0] = -30 * 365
    hh.m[:n0] = money
    return w


def add_person(w, age, hid, mother=-1, father=-1):
    p = w.st.p
    i = int(p.add(1)[0])
    p.alive[i] = True
    p.birth_day[i] = w.day - int(round(age * 365))
    p.hh[i] = hid
    p.mother[i] = mother
    p.father[i] = father
    return i


def kill(w, *people):
    w.st.p.h[list(people)] = 1.0
    alive_before = w.st.alive_ids()
    total_before = w.st.hh.m[w.st.alive_households()].sum()
    w.step()
    for d in people:
        assert not w.st.p.alive[d]
    assert w.st.alive_ids().size == alive_before.size - len(people)
    return total_before, w.st.hh.m[w.st.alive_households()].sum()


def events(w, type_):
    e = w.log.events
    return [dict(person=e["person"][i], other=e["other"][i], value=e["value"][i])
            for i, t in enumerate(e["type"]) if t == type_]


def test_estate_split_equally_among_adult_children():
    w = small_world(4, [100.0, 10.0, 20.0, 30.0])
    p, hh = w.st.p, w.st.hh
    p.mother[[1, 2]] = 0
    before, after = kill(w, 0)
    assert not hh.alive[0] and hh.m[0] == 0.0
    np.testing.assert_allclose(hh.m[[1, 2, 3]], [60.0, 70.0, 30.0])
    np.testing.assert_allclose(after, before)           # a transfer inside the world
    assert w.ledger.today["estate_lost"] == 0.0
    inh = events(w, "inherit")
    assert sorted(e["person"] for e in inh) == [1, 2]
    assert all(e["value"] == 50.0 and e["other"] == 0 for e in inh)


def test_minor_goes_to_oldest_adult_sibling_with_share():
    w = small_world(4, [100.0, 10.0, 20.0, 30.0])
    p, hh = w.st.p, w.st.hh
    p.birth_day[1] = -35 * 365       # older sibling
    p.birth_day[2] = -25 * 365
    p.mother[[1, 2]] = 0
    c = add_person(w, 10, hid=0, mother=0)
    before, after = kill(w, 0)
    assert p.hh[c] == 1, "minor moves to the oldest adult sibling's household"
    assert hh.alive[p.hh[c]]
    np.testing.assert_allclose(hh.m[[1, 2, 3]], [10 + 2 * 100 / 3, 20 + 100 / 3, 30.0])
    np.testing.assert_allclose(after, before)
    moved = events(w, "orphan_moved")
    assert len(moved) == 1 and moved[0]["person"] == c and moved[0]["value"] == 1
    assert len(events(w, "inherit")) == 3


def test_only_child_minor_goes_to_a_foster_household_with_an_adult():
    w = small_world(4, [100.0, 10.0, 20.0, 30.0])
    p, hh = w.st.p, w.st.hh
    c1 = add_person(w, 10, hid=0, mother=0)
    c2 = add_person(w, 5, hid=0, mother=0)
    before, after = kill(w, 0)
    for c in (c1, c2):
        h = p.hh[c]
        assert h in (1, 2, 3) and hh.alive[h]
        mem = Hh.members(w.st, h)
        assert (w.age(mem) >= 18).any(), "foster household has an adult"
    np.testing.assert_allclose(after, before)
    gained = hh.m[[1, 2, 3]] - np.array([10.0, 20.0, 30.0])
    np.testing.assert_allclose(gained.sum(), 100.0)
    for c in (c1, c2):                                    # each share travels with its child
        assert gained[p.hh[c] - 1] >= 50.0 - 1e-9


def test_no_children_estate_lost():
    w = small_world(3, [100.0, 10.0, 20.0])
    hh = w.st.hh
    before, after = kill(w, 0)
    np.testing.assert_allclose(before - after, 100.0)
    assert w.ledger.today["estate_lost"] == -100.0
    lost = events(w, "estate_lost")
    assert len(lost) == 1 and lost[0]["person"] == 0 and lost[0]["value"] == 100.0
    np.testing.assert_allclose(hh.m[[1, 2]], [10.0, 20.0])
    assert not hh.alive[0]


def test_surviving_partner_keeps_everything():
    w = small_world(3, [100.0, 50.0, 20.0])
    p, hh = w.st.p, w.st.hh
    Hh.merge(w.st, 0, 1)
    p.partner[0], p.partner[1] = 1, 0
    kid = add_person(w, 30, hid=2, mother=0)   # an adult child elsewhere gets nothing yet
    before, after = kill(w, 0)
    assert hh.alive[0] and hh.m[0] == 150.0 and p.partner[1] == -1
    assert hh.m[2] == 20.0 and not events(w, "inherit")
    np.testing.assert_allclose(after, before)
    assert p.hh[kid] == 2


def test_couple_dies_same_day_child_inherits_once():
    w = small_world(3, [100.0, 50.0, 20.0])
    p, hh = w.st.p, w.st.hh
    Hh.merge(w.st, 0, 1)
    p.partner[0], p.partner[1] = 1, 0
    p.mother[2], p.father[2] = 0, 1
    before, after = kill(w, 0, 1)
    np.testing.assert_allclose(hh.m[2], 170.0)
    np.testing.assert_allclose(after, before)
    assert len(events(w, "inherit")) == 1


def test_inheritance_tax_redistributed_to_all_other_households():
    tau = 0.2
    w = small_world(4, [100.0, 10.0, 20.0, 30.0], tau=tau)
    p, hh = w.st.p, w.st.hh
    p.mother[1] = 0
    before, after = kill(w, 0)
    tax_each = tau * 100 / 3
    np.testing.assert_allclose(hh.m[[1, 2, 3]], [10 + tax_each + 80.0, 20 + tax_each, 30 + tax_each])
    np.testing.assert_allclose(after, before)


def test_possessions_split_among_heirs():
    """A8: possessions K are split like money among the living children (a minor's share goes
    with them to the foster household); K is outside the ledger, so money is unaffected."""
    w = small_world(4, [100.0, 10.0, 20.0, 30.0])
    p, hh = w.st.p, w.st.hh
    hh.K[:4] = [90.0, 1.0, 2.0, 3.0]
    p.birth_day[1] = -35 * 365
    p.mother[[1, 2]] = 0
    c = add_person(w, 10, hid=0, mother=0)
    total_K = hh.K[:4].sum()
    before, after = kill(w, 0)
    assert p.hh[c] == 1
    np.testing.assert_allclose(hh.K[[1, 2, 3]], [1 + 2 * 30.0, 2 + 30.0, 3.0])
    assert hh.K[0] == 0.0 and not hh.alive[0]
    np.testing.assert_allclose(hh.K[w.st.alive_households()].sum(), total_K)
    np.testing.assert_allclose(after, before)


def test_possessions_lost_without_heirs_and_kept_by_partner():
    w = small_world(4, [100.0, 50.0, 20.0, 30.0])
    p, hh = w.st.p, w.st.hh
    hh.K[:4] = [40.0, 10.0, 5.0, 7.0]
    Hh.merge(w.st, 0, 1)                      # couple 0 + 1 in household 0, K = 50
    p.partner[0], p.partner[1] = 1, 0
    kill(w, 0)                                # partner survives: keeps the possessions
    assert hh.alive[0] and hh.K[0] == 50.0
    kill(w, 2)                                # single, no children: possessions vanish
    assert hh.K[2] == 0.0 and not hh.alive[2]
    np.testing.assert_allclose(hh.K[[0, 3]], [50.0, 7.0])


def test_possessions_not_taxed():
    """Inheritance tax tau applies to money only (mortality.settle_household; A8 does not say)."""
    w = small_world(3, [100.0, 10.0, 20.0], tau=0.5)
    p, hh = w.st.p, w.st.hh
    hh.K[:3] = [60.0, 0.0, 0.0]
    p.mother[1] = 0
    kill(w, 0)
    np.testing.assert_allclose(hh.K[[1, 2]], [60.0, 0.0])
    np.testing.assert_allclose(hh.m[[1, 2]], [10 + 25 + 50, 20 + 25])


def test_inheritance_in_a_running_world_keeps_the_ledger():
    """Full world with high old-age mortality and fast family formation, run year by year until
    deaths, births and an inheritance have happened (at most 20 years); the ledger and the
    invariants are checked inside every step."""
    cfg = make_cfg(sim__n0=100, mortality__a_G=0.004, family__p_pair=3.0, family__p_b=1.0, malthus__eta=0.0)
    w = make_world(cfg, seed=1)
    for _ in range(20):
        w.run(1)
        if {"death", "inherit", "birth"} <= set(w.log.events["type"]):
            break
    assert {"death", "inherit", "birth"} <= set(w.log.events["type"])
