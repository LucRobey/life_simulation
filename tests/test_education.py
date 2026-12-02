"""Education bought by parents (MODEL.md A14)."""
import numpy as np

from conftest import make_cfg, make_world
from lifesim.systems.education import enrol_utility, pass_probability
from lifesim.systems.labor import effort_utilities


def test_enrolment_utility_depends_on_means_and_altruism():
    cfg = make_cfg()
    base = enrol_utility(cfg, 1, lam=np.array([0.05]), lam_bar=0.1, alpha_bar=np.array([0.5]),
                         gamma_bar=np.array([0.95]))[0]
    poorer = enrol_utility(cfg, 1, np.array([0.3]), 0.1, np.array([0.5]), np.array([0.95]))[0]
    selfish = enrol_utility(cfg, 1, np.array([0.05]), 0.1, np.array([0.0]), np.array([0.95]))[0]
    assert poorer < base                 # tuition costs the poor more (their own lambda)
    assert selfish < 0 < base or selfish < base
    assert selfish < 0                   # without altruism, school is a pure cost to parents
    higher = enrol_utility(cfg, 2, np.array([0.05]), 0.1, np.array([0.5]), np.array([0.95]))[0]
    assert higher < base                 # dearer and the child stops earning for 4 years


def test_pass_probability_rises_with_intelligence():
    cfg = make_cfg()
    p = pass_probability(cfg, np.array([0.0, 0.2, 0.5, 0.9]))
    assert (np.diff(p) > 0).all() and abs(p[1] - 0.5) < 1e-12


def test_diploma_raises_the_value_of_work():
    cfg = make_cfg()
    tr = np.full((2, 7), 0.5)
    e = np.linspace(0, 1, 11)
    U = effort_utilities(cfg, np.full(2, 0.1), np.full(2, 0.5), tr, np.full(2, 30.0), e,
                         edu=np.array([0, 2]))
    ok = np.isfinite(U[0]) & np.isfinite(U[1]) & (e > 0)
    assert ok.any()
    assert (U[1, ok] - U[1, 0] > U[0, ok] - U[0, 0]).all()   # working pays more with a diploma


def test_school_in_a_running_world():
    """Students exist, study at home past 18 without working, tuition leaves the world, the ledger
    (checked every step) holds; with education disabled nobody studies."""
    for enabled in (True, False):
        cfg = make_cfg(sim__n0=300, education__enabled=enabled)
        w = make_world(cfg, seed=6)
        w.run(22)
        types = set(w.log.events["type"])
        assert ("school_start" in types) == enabled
        assert (sum(w.log.daily["tuition"]) > 0) == enabled
        p = w.st.p
        ids = w.st.alive_ids()
        students = ids[p.school[ids] > 0]
        assert (p.wage[students] == 0).all()
        adult_students = students[w.age(students) >= 18]
        assert p.home[adult_students].all()
