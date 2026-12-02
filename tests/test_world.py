"""Integration: determinism, ledger + invariants over a long run, demography emerges."""
import functools

import numpy as np
import pytest

from conftest import make_cfg, make_world

STATE_FIELDS = ["alive", "sex", "birth_day", "death_day", "hh", "partner", "mother", "father",
                "traits", "h", "F", "S", "e", "H"]


@functools.lru_cache(maxsize=None)
def run_world(seed, years=2, n0=80):
    w = make_world(make_cfg(sim__n0=n0), seed=seed)
    w.run(years)
    return w


def test_same_seed_same_history():
    a = run_world(7)
    b = make_world(make_cfg(sim__n0=80), seed=7)
    b.run(2)
    assert a.st.p.n == b.st.p.n and a.st.hh.n == b.st.hh.n
    for f in STATE_FIELDS:
        np.testing.assert_array_equal(getattr(a.st.p, f)[: a.st.p.n], getattr(b.st.p, f)[: b.st.p.n], err_msg=f)
    for f in ("alive", "m", "K", "a", "lam"):
        np.testing.assert_array_equal(getattr(a.st.hh, f)[: a.st.hh.n], getattr(b.st.hh, f)[: b.st.hh.n], err_msg=f)
    assert a.log.events == b.log.events
    assert a.log.daily == b.log.daily
    assert len(a.log.events["day"]) > 0


def test_different_seed_different_history():
    a, b = run_world(7), run_world(8)
    assert not np.array_equal(a.st.p.traits[:80], b.st.p.traits[:80])
    assert a.st.hh.m[a.st.alive_households()].sum() != b.st.hh.m[b.st.alive_households()].sum()
    assert a.log.events != b.log.events


def test_seed_from_config_is_used():
    cfg = make_cfg(sim__n0=20, sim__seed=123)
    a = make_world(cfg)
    b = make_world(make_cfg(sim__n0=20), seed=123)
    np.testing.assert_array_equal(a.st.p.traits[:20], b.st.p.traits[:20])


def test_founders_start_equal():
    """The v1 start (founders.mode = young): equal single adults aged 18-40."""
    cfg = make_cfg(sim__n0=500, founders__mode="young")
    w = make_world(cfg, seed=1)
    p, hh = w.st.p, w.st.hh
    ids = w.st.alive_ids()
    assert ids.size == 500 and w.st.alive_households().size == 500
    assert np.unique(p.hh[ids]).size == 500                       # alone in a household
    assert (hh.m[p.hh[ids]] == cfg.economy.m0).all()             # same money
    ages = w.age(ids)
    assert ages.min() >= 18 and ages.max() <= 40
    assert (p.partner[ids] == -1).all() and (p.S[ids] == cfg.skill.S0).all()
    g = p.genome[ids, :7]                                         # trait genes ~ N(0, sigma_founder^2)
    np.testing.assert_allclose(g.mean(), 0.0, atol=0.03)
    np.testing.assert_allclose(g.var(), cfg.genetics.sigma_founder ** 2, atol=0.06)
    np.testing.assert_allclose(p.traits[ids], 1 / (1 + np.exp(-g)))   # trait = sigmoid(gene)


@pytest.fixture(scope="module")
def long_run():
    """25 years, 250 founders, default parameters, invariants checked every day. Any ledger or
    invariant failure raises inside w.run."""
    w = make_world(make_cfg(sim__n0=250, sim__invariants_every=1), seed=42)
    w.run(25)
    return w


def ev_of(w, type_):
    e = w.log.events
    idx = [i for i, t in enumerate(e["type"]) if t == type_]
    return {k: np.array([e[k][i] for i in idx]) for k in ("day", "person", "other", "value")}


def test_long_run_completes_with_population(long_run):
    w = long_run
    assert w.day == 25 * 365
    assert w.st.alive_ids().size > 0


def test_daily_log_satisfies_money_identity(long_run):
    """Delta total money = wages + pensions - food - comfort - tuition - estates lost, every day."""
    d = {k: np.asarray(v) for k, v in long_run.log.daily.items()}
    flows = (d["wages"] + d["pensions"] - d["food_spend"] - d["comfort_spend"] - d["tuition"]
             - d["estate_lost"])
    dm = np.diff(d["total_money"])
    np.testing.assert_allclose(dm, flows[1:], atol=1e-6 * (1 + d["total_money"].max()))


def test_demography_emerges(long_run):
    w = long_run
    p = w.st.p
    births, pairs, leaves = ev_of(w, "birth"), ev_of(w, "pair"), ev_of(w, "leave_home")
    assert births["day"].size > 20
    assert pairs["day"].size > 20
    assert leaves["day"].size > 0
    ids = w.st.alive_ids()
    assert ((p.partner[ids] >= 0).sum() // 2) > 10
    # leavers are 18 on the day they leave, or older if they were in higher education (A14)
    lp = leaves["person"]
    age_days = leaves["day"] - p.birth_day[lp]
    assert (age_days >= 18 * 365).all()
    late = set(lp[age_days > 18 * 365].tolist())
    higher = ev_of(w, "school_start")
    students = set(higher["person"][higher["value"] == 2].tolist())
    assert late <= students


def test_every_child_has_valid_parents(long_run):
    w = long_run
    p = w.st.p
    n0 = w.cfg.sim.n0
    kids = np.arange(n0, p.n)
    assert kids.size > 0
    assert (p.mother[:n0] == -1).all() and (p.father[:n0] == -1).all()
    mo, fa = p.mother[kids], p.father[kids]
    assert ((mo >= 0) & (mo < kids) & (fa >= 0) & (fa < kids)).all()
    assert (p.sex[mo] == 0).all() and (p.sex[fa] == 1).all()
    # mother alive and within fertile ages at the birth
    births = ev_of(w, "birth")
    np.testing.assert_array_equal(births["person"], kids)
    np.testing.assert_array_equal(births["other"], mo)
    np.testing.assert_array_equal(births["value"].astype(np.int64), fa)
    age_at_birth = (p.birth_day[kids] - p.birth_day[mo]) / 365
    fc = w.cfg.family
    assert (age_at_birth >= fc.birth_age_min).all() and (age_at_birth <= fc.birth_age_max + 1 / 365).all()
    dead_mo = p.death_day[mo]
    assert ((dead_mo < 0) | (dead_mo >= p.birth_day[kids])).all()


def test_death_events_match_state(long_run):
    w = long_run
    p = w.st.p
    deaths = ev_of(w, "death")
    dead = np.flatnonzero(~p.alive[: p.n])
    np.testing.assert_array_equal(np.sort(deaths["person"]), dead)
    np.testing.assert_array_equal(p.death_day[deaths["person"]], deaths["day"])
    n_daily = np.asarray(w.log.daily["deaths"]).sum()
    assert n_daily == dead.size
