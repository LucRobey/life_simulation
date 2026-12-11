"""M15, the Atlas (B9, docs/APP.md 9.5): means, spreads and span worked out by hand, never an older world,
nothing of a sealed world, and the luck of the range against a simulation."""
import json
from urllib.parse import urlencode

import numpy as np
import pytest

from app_fixtures import tiny_run  # noqa: I001 (puts analysis/ and src/ on the path first)
import atlas as A
from app.panels import atlas as AP
from app.server import ApiError, App
from settings import app_settings

V, E = "v-test", "skill.alpha · 10 years · N0 = 4"
GINI = {0.0: [0.36, 0.38, 0.40], 0.5: [0.42, 0.44, 0.46], 1.0: [0.48, 0.50, 0.52]}


def settings(**atlas):
    s = json.loads(json.dumps(app_settings()))
    s["bets"]["questions"] = []
    s["atlas"].update(atlas)
    return s


def add(runs, x, seeds=(1, 2, 3), version=V, name="a", shift=0.0, **more):
    for s in seeds:
        summary = {"gini_wealth": GINI[x][s - 1] + shift, "mean_H": 0.7, "seed": s, "edu_share": None}
        tiny_run(runs / f"{name}{x}_s{s}", version=version, seed=s, set={"skill.alpha": x} | more, summary=summary)


@pytest.fixture
def runs(tmp_path):
    for x in GINI:
        add(tmp_path, x)
    return tmp_path


def call(app, status=200, path="/api/atlas", **query):
    try:
        out = app.handle("GET", path + ("?" + urlencode(query) if query else ""), None)
    except ApiError as e:
        assert e.status == status, e
        return {"error": str(e)}
    assert status == out[0] == 200
    return json.loads(out[2])


def make(runs, **atlas):
    return App(runs, settings=settings(**atlas), version=V)


# ---------------------------------------------------------------- the math
def test_the_range_of_luck():
    assert A.mean_range(2) == pytest.approx(2 / np.sqrt(np.pi), abs=1e-6)          # known exactly
    x = np.random.default_rng(0).normal(size=(100_000, 5))
    assert A.mean_range(5) == pytest.approx(np.ptp(x, axis=1).mean(), abs=0.01)


def test_luck_alone_gives_the_luck_it_says():
    """Worlds where the knob does nothing: the mean span, with s known, is `luck`."""
    x = np.random.default_rng(1).normal(size=(50_000, 5, 3)).mean(2)
    assert A.moved([[0, 1, 2]] * 5, 3)["luck"] == pytest.approx(np.ptp(x, axis=1).mean(), abs=0.01)


def test_the_span_by_hand_leaves_out_a_world_with_few_seeds():
    m = A.moved([[0.36, 0.38, 0.40], [0.48, 0.50, 0.52], [9.0, 99.0]], 3)
    assert m["spread"] == pytest.approx(0.02) and m["span"] == pytest.approx(6.0)
    assert A.moved([[1, 1, 1], [2, 2, 2]], 3)["span"] is None                     # the seeds do not vary
    assert A.moved([[1, 2, 3]], 3)["span"] is None


def test_tips_need_enough_values_and_a_big_step():
    w = [[0, 1, 2], [1, 2, 3], [9, 10, 11]]                                        # s = 1; the steps are 1 and 8
    assert A.tips([0, 1, 2], w, 1.0, 3, 3, 3) == [[1, 2]]
    assert A.tips([0, 1, 2], w, 1.0, 3, 4, 3) == []                                # three values, four needed
    assert A.tips([0, 1, 2], w[:2] + [[9, 11]], 1.0, 3, 3, 3) == []                # two seeds say nothing


# ---------------------------------------------------------------- the room
def test_the_points_by_hand(runs):
    d = call(make(runs))
    assert (d["experiment"], d["knob"], d["outcome"], d["topic"]) == (E, "skill.alpha", "gini_wealth", "money")
    assert [p["x"] for p in d["points"]] == [0, 0.5, 1.0] and [p["default"] for p in d["points"]] == [True, False, False]
    assert [p["mean"] for p in d["points"]] == pytest.approx([0.38, 0.44, 0.50])
    assert [p["sd"] for p in d["points"]] == pytest.approx([0.02] * 3) and d["span"] == pytest.approx(6.0)
    assert [s["y"] for s in d["points"][1]["seeds"]] == GINI[0.5]
    assert [o["key"] for o in d["outcomes"]] == ["gini_wealth", "mean_H"]          # no seed, no null
    assert call(make(runs), experiment=E, outcome="mean_H")["span"] is None
    assert d["tips"] == [] and len(call(make(runs, tip_values=3, tip_spreads=2.5))["tips"]) == 2


def test_a_point_enters_its_own_world(runs):
    app = make(runs)
    d, cat = call(app), app.catalog()
    for p in d["points"]:
        w = cat["worlds"][p["world"]]
        assert p["typical"] in w["runs"] and w["diff"].get("skill.alpha", 0.0) == p["x"]
        assert p["headline"][1]["mean"] == pytest.approx(np.mean(GINI[p["x"]]))     # pop_mean, gini_wealth, ...


def test_an_older_or_broken_run_is_never_a_point(runs):
    add(runs, 0.5, version="v-old", name="old", shift=5)
    add(runs, 0.5, name="_scratch", shift=5)
    add(runs, 0.5, name="two", shift=5, **{"family.tau": 0.3})
    tiny_run(runs / "broken", version=V, seed=4, set={"skill.alpha": 0.5}, summary={"gini_wealth": 5.0})
    (runs / "broken" / "failed.json").write_text("{}", encoding="utf-8")
    d = call(make(runs))
    assert [p["mean"] for p in d["points"]] == pytest.approx([0.38, 0.44, 0.50]) and len(d["experiments"]) == 1


def test_few_seeds_are_marked(runs):
    (runs / "a1.0_s3" / "summary.json").unlink()
    d = call(make(runs))
    assert [p["few"] for p in d["points"]] == [False, False, True] and d["points"][2]["n"] == 2
    assert d["span"] == pytest.approx(3.0)                                          # between the two worlds with three


def test_a_sealed_world_gives_no_number(runs):
    s = settings()
    s["bets"]["questions"] = [{"knob": "skill.alpha", "values": [0.5, 1.0], "years": 10, "n0": 4}]
    app = App(runs, settings=s, version=V)
    d = call(app)
    assert [p["sealed"] for p in d["points"]] == [False, True, True] and d["span"] is None
    assert all(p["mean"] is None and p["seeds"] == [] and p["typical"] is None and p["headline"] == [] for p in d["points"][1:])
    assert "0.44" not in json.dumps(d) and "0.5200" not in json.dumps(d)


def test_bad_questions(runs, tmp_path_factory):
    app = make(runs)
    call(app, 404, experiment="nope")
    call(app, 404, outcome="nope")
    empty = make(tmp_path_factory.mktemp("empty"))
    call(empty, 409)
    assert AP.telescope(empty.catalog()) is None


def test_a_knob_in_words_is_not_an_experiment_of_the_atlas(tmp_path):
    add(tmp_path, 0.0)
    add(tmp_path, 0.0, name="young", **{"founders.mode": "young"})
    call(make(tmp_path), 409)


def test_the_telescope_stands_on_the_shore(runs):
    sc = make(runs).worlds_scene()
    o = next(o for o in sc["objects"] if o["id"] == "atlas")
    assert o["opens"]["depth"] == "room"
    assert any(it["open"] == "atlas" for g in sc["lists"] for it in g["items"])
