"""M10 P4, the relation explorer (ANALYSIS.md P4): clustered bins and slope by hand, and the routes."""
import json

import numpy as np
import pandas as pd
import pytest

from app_fixtures import tiny_run  # noqa: I001 (puts analysis/ and src/ on the path first)
import digest
import fake_run
import relations as R
from app.panels import relations as RL
from app.server import ApiError, App
from settings import app_settings


def test_the_clustered_se_of_one_bin_by_hand():
    """y = 1, 3 (person a), 2, 6 (person b): ȳ = 3; per person Σ(y − ȳ) = −2 and +2; G = 2, n = 4:
    se² = 2/1 · (4 + 4) / 16 = 1."""
    m, se, n, G = R.clustered_se([1, 3, 2, 6], ["a", "a", "b", "b"])
    assert (m, n, G) == (3, 4, 2) and se == pytest.approx(1.0)
    # one observation per cluster: the usual se times √(G/(G−1)) with the 1/n variance
    y = np.array([1.0, 2, 4, 7])
    _, se, _, _ = R.clustered_se(y, [1, 2, 3, 4])
    assert se == pytest.approx(np.sqrt(4 / 3 * ((y - y.mean()) ** 2).sum() / 16))


def test_the_clustered_slope_by_hand():
    """u = 0, 1, 2, 3, y = 0, 1, 1, 3 -> b = Σũy / Σũ² = 4.5 / 5 = 0.9; two people of two observations."""
    x, y, g = np.array([0.0, 1, 2, 3]), np.array([0.0, 1, 1, 3]), np.array([1, 1, 2, 2])
    s = R.slope(x, y, g)
    ut = x - x.mean()
    b = (ut @ y) / (ut @ ut)
    e = y - y.mean() - b * ut
    per = np.array([(ut * e)[:2].sum(), (ut * e)[2:].sum()])
    assert s["b"] == pytest.approx(0.9) == pytest.approx(b)
    assert s["se"] == pytest.approx(np.sqrt(2 * (per ** 2).sum()) / (ut @ ut)) and s["G"] == 2
    lg = R.slope(np.exp(x), y, g, log=True)                  # on a log axis u = ln x: the same numbers
    assert lg["b"] == pytest.approx(s["b"]) and lg["se"] == pytest.approx(s["se"])


def test_equal_count_bins_and_the_log_rule():
    b = R.equal_count_bins(np.arange(30.0), 3)
    assert np.bincount(b).tolist() == [10, 10, 10]
    rng = np.random.default_rng(0)
    assert R.log_axis(rng.lognormal(0, 2, 5000)) and not R.log_axis(rng.uniform(0.001, 1, 5000))
    assert not R.log_axis(np.r_[-1.0, rng.lognormal(0, 2, 100)])


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    runs = tmp_path_factory.mktemp("runs")
    f = fake_run.Fake(200, 60, 7)
    f.run()
    fake_run.write(str(runs / "fake_s7"), f, 200, 60, 7)
    s = app_settings()
    digest.write(runs / "fake_s7", s)
    a = App(runs, settings=s, version="fake-0")
    a.quiet = True
    return a


def get(app, path, status=200):
    try:
        st, _, body = app.handle("GET", path)
    except ApiError as e:
        st, body = e.status, json.dumps({"error": str(e)})
    assert st == status, body
    return json.loads(body)


def test_the_columns_by_topic_with_the_derived_ones_and_presets(app):
    c = get(app, "/api/relation/columns")
    ids = {x["id"]: x for t in c["topics"] for x in t["columns"]}
    assert {"money_pc", "H_mean", "food_share", "income_pc", "wealth_rank"} <= set(ids)
    assert ids["food_share"]["household"] and not ids["H_mean"]["household"] and ids["food_share"]["derived"]
    assert [p["id"] for p in c["presets"]] == ["engel", "money_happiness", "effort_lambda", "effort_rank"]
    assert {g["id"] for g in c["groups"]} >= {"everyone", "adults", "wealth_1", "women"}


def test_a_curve_is_the_hand_computation_on_the_logs(app):
    d = get(app, "/api/relation?x=age&y=H_mean&group=adults&years=all")
    y = pd.read_parquet(app.runs_dir / "fake_s7" / "yearly.parquet")
    y = y[(y.age >= 18) & (y.age < 65)].dropna(subset=["age", "H_mean"])
    edges = np.quantile(y.age, np.linspace(0, 1, 16))
    y = y.assign(b=np.clip(np.searchsorted(edges[1:-1], y.age, side="right"), 0, 14))
    assert not d["xlog"] and len(d["x"]) == 15
    for k, grp in y.groupby("b"):
        m = grp.H_mean.mean()
        dev = (grp.H_mean - m).groupby(grp.id).sum()
        G, n = len(dev), len(grp)
        se = np.sqrt(G / (G - 1) * (dev ** 2).sum() / n ** 2)
        assert d["y"][k] == pytest.approx(m) and d["n"][k] == n and d["people"][k] == G
        assert d["hi"][k] - d["y"][k] == pytest.approx(1.96 * se)
    assert d["slope"]["say"].startswith("Each unit of age adds")


def test_household_columns_count_each_household_year_once(app):
    d = get(app, "/api/relation?x=income_pc&y=food_share&years=all")
    y = pd.read_parquet(app.runs_dir / "fake_s7" / "yearly.parquet")
    hh = y.drop_duplicates(["year", "hh"])
    share = hh.hh_food_year / (hh.hh_food_year + hh.hh_comfort_year)
    assert sum(d["n"]) == int(np.isfinite(share).sum())
    assert "household-years" in d["note"]


def test_bad_choices_are_refused(app):
    get(app, "/api/relation?x=nothing&y=H_mean", 404)
    get(app, "/api/relation?x=age&y=H_mean&group=elves", 400)
    get(app, "/api/relation?x=age&y=H_mean&years=someday", 400)
    get(app, "/api/relation?x=age&y=H_mean&compare=nowhere", 404)


def test_compare_adds_the_other_worlds_curve(tmp_path):
    for seed, knob in ((1, None), (2, {"family.tau": 0.3})):
        digest.write(tiny_run(tmp_path / "runs" / f"w{seed}_s1", seed=1, years=12, set=knob, events=True))
    a = App(tmp_path / "runs", version="v-test")
    a.quiet = True
    other = next(w for w in a.catalog()["worlds"].values() if "w2_s1" in w["runs"])["id"]
    d = get(a, f"/api/relation?run=w1_s1&x=age&y=H_mean&years=all&compare={other}")
    assert d["other"]["y"] == pytest.approx(d["y"])                  # the same tiny people in both worlds
