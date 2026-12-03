"""M3: the notion registry (docs/APP.md 8.5): terms from the docs, paths from the code, curves
from the model's own functions."""
import re

import numpy as np
import pytest

from app_fixtures import ROOT  # noqa: F401  (puts analysis/ and src/ on the path)
from app import notions as N
from lifesim.config import load
from lifesim.systems import births, education, labor, market, mortality
from lifesim.systems.weights import security_satisfaction

CFG = load(ROOT / "config" / "default.yaml")


def test_seventeen_notions_in_six_topics():
    assert len(N.NOTIONS) == 17 and len(N.BY_ID) == 17
    assert {n.topic for n in N.NOTIONS} == set(N.TOPICS)
    assert sum(bool(n.curves) for n in N.NOTIONS) == 16
    for n in N.NOTIONS:
        assert (n.curves or n.board) and not n.later, n.id     # every rule has its board (M6)


@pytest.mark.parametrize("n", N.NOTIONS, ids=lambda n: n.id)
def test_every_term_has_its_sentence_in_the_docs(n):
    keys = set(re.findall(r"htmlData\{t=(\w+)\}", n.equation))
    assert keys == set(n.terms), n.id
    for key, term in N.terms(n).items():
        assert term["say"], f"{n.id}: no sentence for `{term['symbol']}` in {n.section[0]}"


def tokens(path, word):
    """The tokens of a system's READS or WRITES line, parentheses removed."""
    text = path.read_text(encoding="utf-8")
    m = re.search(rf"{word}: (.+?)(?:\s{{2,}}WRITES:|\n)", text)
    return {t.strip() for t in re.sub(r"\([^)]*\)", "", m.group(1)).split(",")} if m else set()


@pytest.mark.parametrize("n", [n for n in N.NOTIONS if n.systems], ids=lambda n: n.id)
def test_paths_match_the_systems_reads_and_writes(n):
    sysdir = ROOT / "src" / "lifesim" / "systems"
    reads = set().union(*(tokens(sysdir / f"{s}.py", "READS") for s in n.systems))
    writes = set().union(*(tokens(sysdir / f"{s}.py", "WRITES") for s in n.systems))
    for v in n.inputs:
        assert set(N.VARS[v]) & (reads | writes), f"{n.id} reads {v}, not in {n.systems}"
    for v in n.outputs:
        assert set(N.VARS[v]) & writes, f"{n.id} writes {v}, not in {n.systems}"


def test_edges_follow_the_variables():
    e = {(x["from"], x["to"]) for x in N.edges()}
    assert ("food_price", "spending") in e and ("mortality", "food_price") in e
    assert ("fatigue", "effort") in e and ("effort", "fatigue") in e
    assert all(a != b for a, b in e)


def y(n, values=None, view=None, series=0):
    return np.array(N.curve(N.BY_ID[n], view, values or {})["series"][series]["y"], dtype=float)


def test_curves_are_the_model_functions():
    e = np.linspace(0, 1, 101)
    assert np.allclose(y("fatigue", {"D": 0.2, "t": 0.3}), labor.fatigue_star(CFG, CFG.needs.k0 * 1.3, e, 0.3))
    N_ = np.linspace(0, 3000, 151)
    assert np.allclose(y("food_price", {"malthus.eta": 2}),
                       [market.food_price(N.cfg_with({"malthus.eta": 2}), int(k)) for k in N_])
    assert np.allclose(y("security"), security_satisfaction(CFG, np.linspace(0, 200, 201), 1.0))
    mu = mortality.hazard(CFG, np.arange(111.0), np.zeros(111))
    assert np.allclose(y("mortality"), 1 - np.exp(-365 * mu))
    assert np.allclose(y("school", view="pass"), education.pass_probability(CFG, np.linspace(0, 1, 101)))
    p = y("effort")
    assert p.sum() == pytest.approx(1) and np.isfinite(p).all()
    lam = np.logspace(-2.5, 0.5, 61)
    b = y("children")
    assert b[0] > b[-1] and b.max() <= CFG.family.p_max      # dearer money -> fewer births
    dU0 = births.birth_utility(CFG, lam[:1], 1.4, np.zeros((2, 1)), np.full((2, 1), 0.5),
                               np.stack([N.traits(1), N.traits(1)]), np.full((2, 1), 0.5),
                               np.array([[28.0], [30.0]]), np.zeros((2, 1)))
    assert b[0] == pytest.approx(births.birth_probability(CFG, dU0)[0] * 365)


def test_a_slider_changes_only_its_curve():
    assert not np.allclose(y("mortality"), y("mortality", {"mortality.b_G": 0.12}))
    assert np.allclose(y("comfort", {"a": 100})[[0, -1]], [1 / 102, 1001 / 1102])
    with pytest.raises(KeyError):
        N.curve(N.BY_ID["mobility"], None, {})


def test_sections_are_read_from_the_docs():
    for n in N.NOTIONS:
        assert N.section_text(n).startswith(n.section[1])
