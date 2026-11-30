"""Mortality (MODEL.md A7).

Daily hazard mu = a e^{b age}/365 + mu_starve [h >= h_starve]; death probability 1 - e^{-mu}.
Without starvation, survival from age x0 to x is
    S(x | x0) = exp( -(a/b) (e^{b x} - e^{b x0}) ).
"""
import numpy as np

from conftest import make_cfg, make_world
from lifesim.systems import mortality


def test_hazard_formula():
    cfg = make_cfg()
    mc = cfg.mortality
    age = np.array([0.0, 20.0, 50.0, 80.0, 100.0])
    h = np.zeros(5)
    np.testing.assert_allclose(mortality.hazard(cfg, age, h), mc.a_G * np.exp(mc.b_G * age) / 365, rtol=1e-14)
    # starvation adds mu_starve at and above the threshold only
    hs = cfg.needs.h_starve
    h2 = np.array([hs - 1e-9, hs, 1.0, 0.0, 0.5])
    extra = mortality.hazard(cfg, age, h2) - mortality.hazard(cfg, age, h)
    np.testing.assert_allclose(extra, [0, mc.mu_starve, mc.mu_starve, 0, 0], atol=1e-15)
    # doubling time of the Gompertz term: ln 2 / b years
    t2 = np.log(2) / mc.b_G
    np.testing.assert_allclose(mortality.hazard(cfg, np.array([40 + t2]), np.zeros(1)),
                               2 * mortality.hazard(cfg, np.array([40.0]), np.zeros(1)), rtol=1e-12)


def test_median_lifespan_from_birth():
    """MODEL.md A7: median age at death from birth ~ 75 years with default a, b."""
    cfg = make_cfg()
    a, b = cfg.mortality.a_G, cfg.mortality.b_G
    median = np.log(1 + b * np.log(2) / a) / b
    assert 74 < median < 76


def test_gompertz_survival_matches_analytic():
    """3000 founders all aged 20, only the mortality system on (hunger never rises, so no
    starvation; no births, no pairing, no economy). Compare survival with S(x | 20)."""
    n0 = 3000
    cfg = make_cfg(sim__n0=n0, sim__invariants_every=73)
    w = make_world(cfg, seed=2024, only={"mortality"})
    ids = w.st.alive_ids()
    x0 = 20
    w.st.p.birth_day[ids] = -x0 * 365
    a, b = cfg.mortality.a_G, cfg.mortality.b_G

    checkpoints = [50, 65, 75, 85, 90]
    observed = {}
    for year in range(1, 71):
        w.run(1)
        x = x0 + year
        if x in checkpoints:
            observed[x] = w.st.alive_ids().size / n0
    zs = []
    for x in checkpoints:
        S = np.exp(-(a / b) * (np.exp(b * x) - np.exp(b * x0)))
        se = np.sqrt(S * (1 - S) / n0)
        z = (observed[x] - S) / se
        zs.append(z)
        assert abs(z) < 4, f"age {x}: observed {observed[x]:.4f}, predicted {S:.4f} (z = {z:.2f})"
    # nobody starved, and the death events agree with the state
    ev = w.log.events
    deaths = [i for i, t in enumerate(ev["type"]) if t == "death"]
    assert len(deaths) == n0 - w.st.alive_ids().size
    assert all(ev["info"][i] == "old_age" for i in deaths)
    dead = np.flatnonzero(~w.st.p.alive[:n0])
    assert (w.st.p.death_day[dead] >= 0).all()
    # ages recorded at death are consistent with the birth day
    ages = np.array([ev["value"][i] for i in deaths])
    persons = np.array([ev["person"][i] for i in deaths])
    np.testing.assert_allclose(ages, (w.st.p.death_day[persons] - w.st.p.birth_day[persons]) / 365)


def test_starvation_kills_at_rate_mu_starve():
    """Young people (Gompertz negligible) held at h = 1: survival after t days ~ e^{-mu t}."""
    n0 = 2000
    cfg = make_cfg(sim__n0=n0, sim__invariants_every=0)
    w = make_world(cfg, seed=9, only={"mortality"})
    ids = w.st.alive_ids()
    w.st.p.birth_day[ids] = -20 * 365
    w.st.p.h[ids] = 1.0
    days = 30
    for _ in range(days):
        w.step()
    mu = cfg.mortality.mu_starve + cfg.mortality.a_G * np.exp(cfg.mortality.b_G * 20) / 365
    S = np.exp(-mu * days)
    obs = w.st.alive_ids().size / n0
    assert abs(obs - S) < 4 * np.sqrt(S * (1 - S) / n0)
    assert w.log.events["info"].count("starvation") == n0 - w.st.alive_ids().size
