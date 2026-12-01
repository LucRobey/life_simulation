"""Children as a decision, family need, care fatigue (MODEL.md A12)."""
import numpy as np

from conftest import make_cfg, make_world
from lifesim.state import T
from lifesim.systems.births import annuity, birth_probability, birth_utility
from lifesim.systems.care import split_for_couples
from lifesim.systems.labor import effort_utilities
from lifesim.systems.weights import family_satisfaction, need_weights


def test_family_satisfaction_shape():
    cfg = make_cfg()
    s = family_satisfaction(cfg, np.array([0, 1, 2, 3, 10]))
    assert abs(s[0] - cfg.family.s_f0) < 1e-12
    assert (np.diff(s) > 0).all()                       # more children, more satisfied...
    assert (np.diff(np.diff(s[:4])) < 0).all()          # ...with diminishing joy
    assert s[-1] < 1.0


def test_family_need_only_for_adults_and_normalized():
    cfg = make_cfg()
    tr = np.full((2, 7), 0.5)
    om = need_weights(cfg, tr, delta=np.array([0.8, 0.8]), adult=np.array([True, False]))
    assert om["fam"][0] > 0 and om["fam"][1] == 0
    total = sum(om[k] for k in ("h", "F", "c", "s", "fam"))
    np.testing.assert_allclose(total, 1.0)


def test_care_crowds_out_effort():
    """With a care load t the highest allowed effort is r_rest/(f_work k) - t."""
    cfg = make_cfg()
    tr = np.full((1, 7), 0.5)
    k = cfg.needs.k0 * (1.5 - 0.5)
    e_grid = np.linspace(0, 1, 11)
    for t in (0.0, 0.3, 0.6):
        U = effort_utilities(cfg, np.array([0.1]), np.array([0.5]), tr, np.array([30.0]), e_grid,
                             care=np.array([t]))[0]
        e_max = e_grid[np.isfinite(U)].max()
        bound = cfg.needs.r_rest / (cfg.needs.f_work * k) - t
        assert e_max <= bound + 1e-9 and e_max > bound - 0.1 - 1e-9


def test_care_split_goes_to_the_retired_partner():
    """A worker and a retiree: the retiree has no paid work to lose, so takes (almost) all the care."""
    cfg = make_cfg()
    tr = np.full((2, 7), 0.5)
    t_work, t_ret = split_for_couples(cfg, np.array([0.6]), np.array([0.1, 0.1]), np.array([0.5, 0.5]),
                                      tr, np.array([40.0, 70.0]), np.array([0.5, 0.5]))
    assert t_ret[0] >= 0.5
    np.testing.assert_allclose(t_work + t_ret, 0.6)


def test_care_split_is_a_valid_partition():
    cfg = make_cfg()
    rng = np.random.default_rng(0)
    n = 50
    tr = rng.uniform(0, 1, (2 * n, 7))
    C = rng.uniform(0, 0.9, n)
    t1, t2 = split_for_couples(cfg, C, rng.uniform(0.02, 0.3, 2 * n), rng.uniform(0, 1, 2 * n), tr,
                               rng.uniform(20, 60, 2 * n), rng.uniform(0, 1, 2 * n))
    np.testing.assert_allclose(t1 + t2, C)
    assert (t1 >= -1e-12).all() and (t2 >= -1e-12).all()


def _couple(cfg, lam=0.05, n_children=0, care=0.0, delta=0.5, P=0.5):
    tr = np.full((2, 1, 7), 0.5)
    tr[:, :, T["P"]] = P
    return birth_utility(cfg, np.array([lam]), 1.0, np.full((2, 1), n_children), np.full((2, 1), delta),
                         tr, np.full((2, 1), 0.5), np.full((2, 1), 28.0), np.full((2, 1), care))[0]


def test_birth_utility_responds_to_means_desire_and_care():
    cfg = make_cfg()
    base = _couple(cfg)
    assert _couple(cfg, lam=0.3) < base                     # dearer money/food -> fewer births
    assert _couple(cfg, delta=0.9) > base                   # stronger desire -> more births
    assert _couple(cfg, n_children=1, care=0.15) < base     # a small child at home -> spacing
    assert _couple(cfg, P=0.9) > _couple(cfg, P=0.1)         # patient parents weigh the long joy more
    assert birth_probability(cfg, 50.0) <= cfg.family.p_max / 365 + 1e-15


def test_annuity():
    assert abs(annuity(0.9, 1) - 1.0) < 1e-12
    assert abs(annuity(0.5, 1e6) - 2.0) < 1e-9


def test_world_with_decided_births_runs_and_logs_care():
    cfg = make_cfg(sim__n0=300)
    w = make_world(cfg, seed=4)
    w.run(6)
    assert w.log.yearly["care_mean"] and any(c.max() > 0 for c in w.log.yearly["care_mean"])
    assert sum(w.log.daily["births"]) > 10
