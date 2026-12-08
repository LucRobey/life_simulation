"""M12, T7: theory against the runs (docs/MODEL.md C6, docs/APP.md 9.10). The predictions follow
their formulas, and the JSON is exactly what the schoolroom reads."""
import json

import numpy as np
import pytest

from app_fixtures import ROOT, tiny_run, write_table  # noqa: I001 (puts analysis/ and src/ on the path first)
from app import notions as N
from app import rules, theory
from app.server import ApiError, App
from lifesim.config import load
from settings import app_settings

SETTINGS = app_settings()
CFG = load(ROOT / "config" / "default.yaml")
GENS = 4
NE = [400.0, 500.0, 800.0, 1000.0]


def digested(path, seed, pop0):
    """A tiny run with events and the digest files T7 reads (genes, yearly totals)."""
    tiny_run(path, seed=seed, years=10, events=True)
    d = path / "digest"
    d.mkdir()
    write_table(d / "yearly_quantiles.parquet", {"year": np.arange(10), "q": np.zeros(10)})
    rows = {k: [] for k in ("gen", "gene", "V", "Ne")}
    for gene, V0 in (("I", 1.0), ("W", 0.9 + 0.01 * seed), ("C", 1.1)):
        for k in range(GENS):
            for c, v in zip(rows, (k, gene, V0 - 0.01 * k, NE[k])):
                rows[c].append(v)
    write_table(d / "genes.parquet", rows)
    write_table(d / "yearly_totals.parquet", {"year": np.arange(10), "pop": pop0 + 10.0 * np.arange(10)})
    return path


@pytest.fixture
def world(tmp_path):
    runs = tmp_path / "runs"
    a = digested(runs / "w_s1", 1, 1000.0)
    b = digested(runs / "w_s2", 2, 1200.0)
    return runs, [(1, a), (2, b)]


def test_variance_path_is_the_recursion_and_v_star_the_harmonic_mean():
    path = theory.variance_path(1.0, [100.0, 200.0], 0.02, 0.2)
    assert path[0] == 1.0
    assert path[1] == pytest.approx(1.0 * (1 - 1 / 100) + 0.02 * 0.04)
    assert path[2] == pytest.approx(path[1] * (1 - 1 / 200) + 0.02 * 0.04)
    assert theory.v_star([100.0, 300.0], 0.02, 0.2) == pytest.approx(150.0 * 0.02 * 0.04)
    # the fixed point does not move
    vs = theory.v_star([500.0], 0.02, 0.2)
    assert theory.variance_path(vs, [500.0] * 5, 0.02, 0.2) == pytest.approx([vs] * 6)


def test_genes_prediction_draws_the_neutral_genes_of_each_seed(world):
    _, runs = world
    b = theory.genes_prediction(CFG, runs, SETTINGS)
    assert b["x"] == [0.0, 1.0, 2.0, 3.0] and b["seeds"] == [1, 2]
    main, *seeds = b["series"]
    assert main["role"] == "main"
    V0 = np.mean([0.91, 1.1, 0.92, 1.1])                       # W and C of both seeds at generation 0
    assert main["y"] == pytest.approx(theory.variance_path(V0, NE[:-1], CFG.genetics.mu, CFG.genetics.sigma_mut))
    assert [s["label"] for s in seeds] == ["seed 1, gene W", "seed 1, gene C", "seed 2, gene W", "seed 2, gene C"]
    assert all(s["role"] == "seed" and s["x"] == b["x"] for s in seeds)
    assert seeds[0]["y"] == pytest.approx([0.91, 0.90, 0.89, 0.88])
    assert b["lines"][0]["y"] == pytest.approx(theory.v_star(NE, CFG.genetics.mu, CFG.genetics.sigma_mut))
    assert b["say"] and b["legend"]


def test_malthus_band_and_no_band_without_the_limit(world):
    _, runs = world
    b = theory.food_price_prediction(CFG, runs, SETTINGS)
    lo, hi = (CFG.malthus.N_ref * r ** (1 / CFG.malthus.eta) for r in SETTINGS["theory"]["p_ratio"])
    assert b["band"]["lo"] == [pytest.approx(lo)] * 10 and b["band"]["hi"] == [pytest.approx(hi)] * 10
    assert b["series"][0]["role"] == "main" and b["series"][0]["y"][0] == pytest.approx(1100.0)
    assert [s["seed"] for s in b["series"][1:]] == [1, 2]
    flat = N.cfg_with({"malthus.eta": 0.0})
    b0 = theory.food_price_prediction(flat, runs, SETTINGS)
    assert "band" not in b0 and "no Malthusian limit" in b0["say"]


def test_survival_is_gompertz_and_the_runs_are_the_ages_of_the_dead(world):
    _, runs = world
    b = theory.mortality_prediction(CFG, runs, SETTINGS)
    ages = np.array(b["x"])
    S = np.exp(-(CFG.mortality.a_G / CFG.mortality.b_G) * (np.exp(CFG.mortality.b_G * ages) - 1))
    assert b["series"][0]["y"] == pytest.approx(S)
    # tiny runs: one death a year at age 60 + year (year + 0.5); burn-in = 0.4 x 10 = 4 years
    dead = 60 + np.arange(10)[np.arange(10) + 0.5 >= 4]
    seed1 = np.array(b["series"][1]["y"])
    assert seed1[int(ages.tolist().index(63))] == pytest.approx((dead >= 63).mean())
    assert seed1[0] == 1.0


def test_theory_route_shape_and_rules_without_a_prediction(world):
    runs, _ = world
    app = App(runs)
    assert rules.rule("genes", runs / "w_s1")["prediction"] is True
    assert rules.rule("wage", runs / "w_s1")["prediction"] is False
    _, _, body = app.handle("GET", "/api/rules/genes/theory?run=w_s1")
    d = json.loads(body)
    assert {"x", "xlabel", "ylabel", "series", "lines", "say", "legend", "seeds", "view"} <= set(d)
    assert d["view"] == "theory" and sorted(d["seeds"]) == [1, 2]
    for s in d["series"]:
        assert {"label", "y", "role"} <= set(s) and len(s["y"]) == len(s.get("x", d["x"]))
    with pytest.raises(ApiError) as e:
        app.handle("GET", "/api/rules/wage/theory?run=w_s1")
    assert e.value.status == 409
    assert {n.id for n in N.NOTIONS if n.prediction} == {"genes", "food_price", "mortality"}
