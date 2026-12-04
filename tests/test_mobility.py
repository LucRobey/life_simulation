"""M6: mobility per era (docs/ANALYSIS.md "Mobility per era", B5), written to digest/mobility.json."""
import json

import numpy as np
import pytest

from app_fixtures import tiny_run, write_table  # noqa: I001 (puts analysis/ and src/ on the path first)
import digest
import mobility
from load import Run
from settings import app_settings


def family_run(path, n_old=420, n_new=120, seed=0):
    """Children born in years 0-99 (n_old) and 100-199 (n_new), each seen at 10 with its parents'
    money and at 35-45 with its own, which follows the parents' with noise."""
    rng = np.random.default_rng(seed)
    rows = {k: [] for k in ("year", "id", "age", "mother", "father", "money_pc", "K_pc")}
    born = np.r_[rng.integers(0, 100, n_old), rng.integers(100, 200, n_new)]
    parents = rng.lognormal(2, 1, born.size)
    for i, (b, pm) in enumerate(zip(born, parents)):
        child = pm * rng.lognormal(0, 0.8)
        for age in [10, *range(35, 46)]:
            rows["year"].append(int(b + age)); rows["id"].append(i); rows["age"].append(float(age))
            rows["mother"].append(10_000 + i); rows["father"].append(-1)
            rows["money_pc"].append(pm if age == 10 else child * rng.lognormal(0, 0.1)); rows["K_pc"].append(0.0)
    path.mkdir(parents=True)
    write_table(path / "yearly.parquet", rows)
    return path


def settings(**kw):
    s = app_settings()
    s["mobility"] = {**s["mobility"], **kw}
    return s


@pytest.fixture(scope="module")
def run_dir(tmp_path_factory):
    return family_run(tmp_path_factory.mktemp("mob") / "f_s1")


def test_every_row_sums_to_one_and_eras_split_the_pairs(run_dir):
    m = mobility.compute(run_dir, settings(min_pairs=100))
    assert m["n_pairs"] == 540 and [e["from"] for e in m["eras"]] == [0, 100]
    assert [e["n_pairs"] for e in m["eras"]] == [420, 120]
    for block in [m["all"], *m["eras"]]:
        P = np.array(block["P"])
        assert P.shape == (5, 5) and np.allclose(P.sum(1), 1)
        assert np.array(block["counts"]).sum() == block["n_pairs"]
        assert 0 <= block["lambda2"] < 1 and block["memory"] == pytest.approx(-1 / np.log(block["lambda2"]))
        assert 0 < block["rank_slope"] < 1                      # the child's rank follows the parents'


def test_the_rank_slope_has_its_ols_standard_error():
    """y = 0.4 x + noise of sd 0.1 over n points: se = 0.1 / sqrt(Σ(x − x̄)²), and b, se match a direct fit."""
    rng = np.random.default_rng(5)
    x = rng.random(4000)
    y = 0.4 * x + rng.normal(0, 0.1, x.size)
    b, se = mobility.rank_slope(x, y)
    assert b == pytest.approx(0.4, abs=4 * se)
    assert se == pytest.approx(0.1 / np.sqrt(((x - x.mean()) ** 2).sum()), rel=0.05)
    _, cov = np.polyfit(x, y, 1, cov="unscaled")
    resid = y - np.polyval(np.polyfit(x, y, 1), x)
    assert se == pytest.approx(np.sqrt(cov[0, 0] * resid @ resid / (x.size - 2)))
    assert mobility.rank_slope(np.ones(9), y[:9]) == (None, None)


def test_every_era_reports_the_slope_se(run_dir):
    m = mobility.compute(run_dir, settings(min_pairs=100))
    for block in [m["all"], *m["eras"]]:
        assert 0 < block["rank_slope_se"] < block["rank_slope"]


def test_lambda2_is_the_reports(run_dir):
    """λ₂ equalled report.mobility_stats' (checked before report.py was retired, M10): its number stays."""
    m = mobility.compute(Run(run_dir), settings(min_pairs=100))["all"]
    assert m["lambda2"] == pytest.approx(0.6555787042127877)
    assert m["rank_slope"] == pytest.approx(0.7405047442137774)
    counts = np.array([[58, 28, 15, 6, 1], [33, 35, 24, 13, 3], [13, 23, 35, 21, 15], [3, 17, 23, 33, 32],
                       [1, 5, 11, 35, 57]])
    assert np.array_equal(m["counts"], counts)
    assert np.allclose(m["P"], counts / counts.sum(1, keepdims=True), atol=1e-6)


def test_an_era_with_too_few_pairs_says_so(run_dir):
    m = mobility.compute(run_dir, settings(min_pairs=200))
    old, new = m["eras"]
    assert not old["too_few"] and old["lambda2"] is not None
    assert new["too_few"] and "P" not in new and new["n_pairs"] == 120
    assert "too few families" in new["say"] and "200" in new["say"]


def test_the_digest_writes_mobility_json(tmp_path):
    run = tiny_run(tmp_path / "a_s1", years=3)
    out = digest.write(run)
    m = json.loads((out / "mobility.json").read_text(encoding="utf-8"))
    assert m["n_pairs"] == 0 and m["all"]["too_few"] and m["eras"] == []
    assert m["era_years"] == app_settings()["mobility"]["era_years"]


def test_the_ige_is_the_reports_and_the_curve_holds_every_pair(run_dir):
    """M10 B5: the IGE of the whole run equalled report.mobility_stats' elasticity (checked before
    report.py was deleted; the fixed numbers below were read from it and stay as the check)."""
    m = mobility.compute(Run(run_dir), settings(min_pairs=100))["all"]
    assert m["n_ige"] == 540
    assert m["ige"] == pytest.approx(0.9704801620361604) and m["ige_se"] == pytest.approx(0.03425887309239086)
    assert m["rank_slope"] == pytest.approx(0.7405047442137774)
    assert m["lambda2"] == pytest.approx(0.6555787042127877)
    assert sum(b["n"] for b in m["curve"]) == 540 and len(m["curve"]) == 10
    assert [abs(complex(*e)) for e in m["eigenvalues"]][1] == pytest.approx(m["lambda2"])


def test_the_ige_on_a_known_line():
    """ln c = 0.3 ln p + noise: the slope is 0.3 within its se, and pairs with a zero are left out."""
    rng = np.random.default_rng(2)
    p = rng.lognormal(0, 1, 3000)
    c = np.exp(0.3 * np.log(p) + rng.normal(0, 0.2, p.size))
    p[:10] = 0
    b, se, n = mobility.ige(p, c)
    assert n == 2990 and b == pytest.approx(0.3, abs=4 * se)
