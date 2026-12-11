"""The gap between a mother's births (MODEL.md A12, D-021): the four checks agreed with the owner.
(2), G = 0 is v1.7 bit for bit, is in test_model_regression.py."""
import numpy as np
from conftest import DEFAULT, make_cfg, make_world

from lifesim import config as config_mod


def gaps(w, first=None):
    """Days between successive births of each mother, from the events."""
    out, last, n = [], {}, {}
    e = w.log.events
    for day, type_, m in zip(e["day"], e["type"], e["other"]):
        if type_ == "birth":
            n[m] = n.get(m, 0) + 1
            if m in last and (first is None or n[m] <= first + 1):
                out.append(day - last[m])
            last[m] = day
    return np.array(out)


def couples(gap, p_b, years, n=200, each_day=None):
    """Only births run, at the constant rate p_b a year: n/2 couples whose women stay 20 to 42."""
    w = make_world(make_cfg(sim__n0=n, sim__invariants_every=0, family__birth_mode="random", family__p_b=p_b,
                            family__birth_gap=gap), seed=3, only={"births"})
    p = w.st.p
    p.sex[:n] = np.arange(n) % 2
    p.birth_day[:n] = -20 * 365
    p.partner[:n] = np.arange(n) ^ 1
    for _ in range(years * 365):
        w.step()
        if each_day:
            each_day(w)
    return w


# ---- (1) never closer, in a whole world
def test_no_births_closer_than_the_gap():
    def world(gap):
        cfg = config_mod.load(DEFAULT, [f"family.birth_gap={gap}", "sim.n0=300"])
        w = make_world(cfg, seed=5)
        w.run(8)
        return gaps(w)
    assert (world(0) < 270).any()                     # the fault is there without the gap
    g = world(270)
    assert g.size > 20 and g.min() >= 270


def test_the_children_of_the_founding_count():
    cfg = make_cfg(sim__n0=2, sim__invariants_every=0, family__birth_mode="random", family__p_b=365.0, family__birth_gap=270)
    w = make_world(cfg, seed=1, only={"births"})
    p = w.st.p
    p.sex[:2], p.birth_day[:2], p.partner[:2] = [0, 1], -25 * 365, [1, 0]
    kid = p.add(1)
    p.alive[kid], p.birth_day[kid], p.mother[kid], p.father[kid], p.hh[kid] = True, -100, 0, 1, p.hh[0]
    w.luck.born(kid, np.array([0]))
    w.run(1)
    births = [d for d, t in zip(w.log.events["day"], w.log.events["type"]) if t == "birth"]
    assert births == [170]                            # 270 days after day -100; the next one would be day 440


# ---- (3) the mean gap at a constant rate
def test_the_mean_gap_is_the_gap_plus_the_wait():
    p_day = 2.0 / 365.0
    w = couples(270, 2.0, 14)
    g = gaps(w, first=5)
    assert g.size > 400 and g.min() >= 270
    wait = 1.0 / p_day - 1.0                          # days of a geometric wait whose first day is t_last + G
    sd = np.sqrt(1.0 - p_day) / p_day
    assert abs(g.mean() - (270 + wait)) < 4 * sd / np.sqrt(g.size)


def test_a_certain_birth_comes_exactly_at_the_gap():
    g = gaps(couples(270, 365.0, 4, n=10))
    assert g.size > 0 and set(g.tolist()) == {270}


# ---- (4) even if the baby dies
def test_the_gap_holds_if_the_baby_dies():
    def kill(w):
        w.st.p.alive[10:w.st.p.n] = False
    g = gaps(couples(270, 365.0, 3, n=10, each_day=kill))
    assert g.size > 0 and set(g.tolist()) == {270}


# ---- old configs
def test_a_config_without_the_key_has_no_gap():
    cfg = config_mod.load(DEFAULT, ["sim.n0=10"])
    del cfg["family"]["birth_gap"]
    w = make_world(cfg, seed=1)
    from lifesim.systems import births
    women = w.st.alive_ids()
    w.st.p.mother[women[1]] = women[0]
    w.st.p.birth_day[women[1]] = 0
    assert births.rested(w, women).all()
