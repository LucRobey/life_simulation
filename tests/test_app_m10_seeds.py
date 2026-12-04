"""M10 B8 (APP.md 9.9): the seeds of one world and two worlds compared, Welch's d by hand."""
import json

import numpy as np
import pyarrow.parquet as pq
import pytest

from app_fixtures import tiny_run, write_table  # noqa: I001 (puts analysis/ and src/ on the path first)
import digest
from app.panels import seeds as SD
from app.server import ApiError, App
from summary import burn_years

FACTOR = {("a", 1): 1.0, ("a", 2): 1.2, ("a", 3): 1.4, ("b", 1): 2.0, ("b", 2): 2.5, ("b", 3): 2.2, ("c", 1): 3.0}


def world(runs, name, seed, years=12):
    """A tiny run whose money is scaled by FACTOR (so seeds and worlds differ), digested, summarised."""
    knob = {"a": None, "b": {"family.tau": 0.3}, "c": {"family.tau": 0.6}}[name]
    path = tiny_run(runs / f"{name}_s{seed}", seed=seed, years=years, set=knob, events=True,
                    summary={"gini_wealth": 0.3 + 0.01 * seed + (0.1 if name == "b" else 0), "pop_mean": 4,
                             "mean_H": 0.5 + 0.02 * seed, "years": years, "seed": seed})
    t = pq.read_table(path / "yearly.parquet").to_pydict()
    t["money_pc"] = [m * FACTOR[(name, seed)] for m in t["money_pc"]]
    write_table(path / "yearly.parquet", t)
    digest.write(path)
    return path


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    runs = tmp_path_factory.mktemp("runs")
    for name, seed in FACTOR:
        world(runs, name, seed)
    a = App(runs, version="v-test")
    a.quiet = True
    return a


def get(app, path, status=200):
    try:
        st, _, body = app.handle("GET", path)
    except ApiError as e:
        st, body = e.status, json.dumps({"error": str(e)})
    assert st == status, body
    return json.loads(body)


def test_welch_by_hand():
    a, b = [1.0, 2.0, 3.0], [4.0, 6.0, 8.0, 10.0]
    va, vb = 1.0, np.var(b, ddof=1)                     # 1 and 6.667
    assert SD.welch(a, b) == pytest.approx((2 - 7) / np.sqrt(va / 3 + vb / 4))
    assert SD.welch([1.0], b) is None and SD.welch([1.0, 1.0], [2.0, 2.0]) is None
    assert SD.too_few_say(2, 2) == "2 seeds each: too few to tell a difference from luck"


def test_the_scene_lists_the_seeds_and_the_worlds_to_compare(app):
    sc = get(app, "/api/scene/years?run=a_s1")
    assert [s["run"] for s in sc["seeds"]] == ["a_s1", "a_s2", "a_s3"]
    ids = [c["id"] for c in sc["compare"]]
    assert len(ids) == 2 and all(c["n_seeds"] in (1, 3) for c in sc["compare"])
    manor = next(o for o in sc["objects"] if o["id"] == "manor")
    assert manor["sheet"]["also"] == ["B5"]
    board = next(o for o in sc["objects"] if o["id"] == "board")
    assert "rows" not in board["sheet"]   # the page draws "The seeds of this world" itself, from sc["seeds"]


def test_show_the_seeds_draws_each_seed_and_the_band_from_three(app):
    d = get(app, "/api/series/col:money_pc?run=a_s1&seeds=1")
    seeds = [s for s in d["series"] if s["role"] == "seed"]
    assert len(seeds) == 3
    q = digest.read_quantiles(app.runs_dir / "a_s2", "money_pc", "all")
    assert seeds[1]["y"] == pytest.approx(q["q50"].tolist())
    M = np.array([s["y"] for s in seeds])
    assert d["seed_band"]["hi"] == pytest.approx((M.mean(0) + M.std(0, ddof=1)).tolist())
    assert d["seed_band"]["mean"] == pytest.approx(M.mean(0).tolist()) and d["band"]["label"] == "middle 80 %"
    assert {s["world"] for s in seeds} == {"this"}


def test_compare_draws_the_other_world_and_its_d(app):
    cat = app.catalog()
    b = SD.world_of(cat, "b_s1")["id"]
    d = get(app, f"/api/series/col:money_pc?run=a_s1&compare={b}")
    other = [s for s in d["series"] if s["role"] == "other"]
    assert len(other) == 1 and other[0]["world"] == "other"
    burn = burn_years(12, app.settings["summary"])
    mine = [np.mean([v for x, v in zip(d["x"], s["y"]) if x >= burn]) for s in
            get(app, "/api/series/col:money_pc?run=a_s1&seeds=1")["series"] if s["role"] == "seed"]
    theirs = [np.mean([v for x, v in zip(d["x"], s["y"]) if x >= burn]) for s in
              get(app, f"/api/series/col:money_pc?run=b_s1&seeds=1")["series"] if s["role"] == "seed"]
    assert d["diff"]["d"] == pytest.approx(SD.welch(mine, theirs)) and d["diff"]["n_a"] == d["diff"]["n_b"] == 3
    assert d["diff"]["d"] < -3                                              # world b is twice as rich
    c = SD.world_of(cat, "c_s1")["id"]
    few = get(app, f"/api/series/col:money_pc?run=a_s1&compare={c}")["diff"]
    assert few["too_few"] == "1 seeds" and "too few to tell a difference from luck" in few["say"]
    get(app, "/api/series/col:money_pc?run=a_s1&compare=nowhere", 404)


def test_the_seeds_table_matches_the_catalog_headline(app):
    cat = app.catalog()
    b = SD.world_of(cat, "b_s1")["id"]
    t = get(app, f"/api/seeds?run=a_s2&compare={b}")
    assert [s["seed"] for s in t["seeds"]] == [1, 2, 3]
    rows = {r["key"]: r for r in t["rows"]}
    head = cat["worlds"][t["world"]]["headline"]
    for key in ("gini_wealth", "mean_H", "pop_mean"):
        assert rows[key]["mean"] == pytest.approx(head[key]["mean"])
        if head[key]["sd"]:
            assert rows[key]["sd"] == pytest.approx(head[key]["sd"])
    assert t["d"]["gini_wealth"] == pytest.approx(SD.welch(rows["gini_wealth"]["values"],
                                                           {r["key"]: r for r in t["other"]["rows"]}["gini_wealth"]["values"]))
    assert "seed" not in rows and "years" not in rows
