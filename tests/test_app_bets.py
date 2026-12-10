"""M13, the Betting Book (G1, docs/APP.md 9.6): the score worked out by hand, a locked bet never changes,
no route gives a sealed world's result, and a reveal waits for every run."""
import json
import math

import pytest

from app_fixtures import ROOT, tiny_run  # noqa: F401,I001 (puts analysis/ and src/ on the path first)
import bets as B
from app.panels import bets as BP
from app.server import ApiError, App
from settings import app_settings

V, Q = "v-test", "skill.alpha · 10 years · N0 = 4"
SECRET = 0.98765                                                  # the sealed worlds' Gini: must never leak
GINI = {0.0: [0.36, 0.38, 0.40], 0.5: [0.42, 0.44, 0.46], 1.0: [SECRET - 0.02, SECRET, SECRET + 0.02]}


def settings():
    s = json.loads(json.dumps(app_settings()))
    s["bets"]["questions"] = [{"knob": "skill.alpha", "values": [0.5, 1.0], "years": 10, "n0": 4, "say": "?"}]
    return s


def add(runs, x, seeds=(1, 2, 3)):
    for s in seeds:
        g = GINI[x][s - 1]
        tiny_run(runs / f"a{x}_s{s}", version=V, seed=s, set={"skill.alpha": x},
                 summary={k: g for k in ("gini_wealth", "mean_H", "pop_mean", "lambda2")})


@pytest.fixture
def app(tmp_path):
    add(tmp_path, 0.0)
    return App(tmp_path, settings=settings(), version=V)


def call(app, method, path, body=None, status=200):
    try:
        out = app.handle(method, path, json.dumps(body).encode() if body is not None else None)
    except ApiError as e:
        assert e.status == status, e
        return {"error": str(e)}
    assert status == out[0] == 200
    return json.loads(out[2])


URL = "/api/bets?question=" + Q.replace(" ", "%20").replace("=", "%3D")
BET = {"question": Q, "outcome": "gini_wealth", "guess": [0.4, 0.5], "why": "skill piles up"}


# ---------------------------------------------------------------- the math
def test_the_score_by_hand():
    # spreads: 0.02 in both worlds -> s = 0.02; misses |0.40 - 0.44| and |0.50 - 0.50|
    r = B.judge([0.40, 0.50], [[0.36, 0.38, 0.40], [0.42, 0.44, 0.46], [0.48, 0.50, 0.52]])
    assert r["spread"] == pytest.approx(0.02)
    assert r["score"] == pytest.approx((0.04 + 0.0) / 2 / 0.02)
    assert r["nothing"] == pytest.approx((0.06 + 0.12) / 2 / 0.02)
    assert r["mean"] == pytest.approx([0.38, 0.44, 0.50]) and r["n"] == [3, 3, 3]
    assert r["floor"] == pytest.approx(math.sqrt(2 / (3 * math.pi)))


def test_the_spread_is_pooled_by_degrees_of_freedom():
    assert B.pooled_sd([[0, 2], [0, 0, 3], [5]]) == pytest.approx(math.sqrt((2 + 6) / 3))
    assert B.pooled_sd([[1.0], [2.0]]) is None and B.pooled_sd([[1, 1], [2, 2]]) is None
    assert B.judge([1.0], [[1, 1], [2, 2]])["score"] is None


def test_the_floor_is_what_the_truth_scores():
    import numpy as np
    rng = np.random.default_rng(0)
    m = rng.normal(0, 1, (200_000, 3)).mean(1)
    assert B.floor([3]) == pytest.approx(np.abs(m).mean(), abs=0.01)


# ---------------------------------------------------------------- the book
def test_a_question_exists_before_its_worlds(app):
    q = call(app, "GET", URL)
    assert q["xs"] == [0.5, 1.0] and q["start_x"] == 0 and q["sealed"]
    assert (q["done"], q["need"], q["missing"]) == (0, 6, [0.5, 1.0])
    assert next(o for o in q["outcomes"] if o["key"] == "gini_wealth")["start"] == pytest.approx(0.38)


def test_place_wait_and_reveal(app, tmp_path):
    b = call(app, "POST", "/api/bets", BET)["bets"][0]
    assert b["id"] == "B-001" and not b["ready"] and b["revealed"] is None and not b["worlds_open"]
    add(tmp_path, 0.5)
    add(tmp_path, 1.0, (1, 2))
    assert "1" in call(app, "POST", "/api/bets/reveal", {"id": "B-001"}, 409)["error"]
    assert BP.read(app.bets_file)[0]["revealed"] is None
    add(tmp_path, 1.0)
    assert call(app, "GET", URL)["bets"][0]["ready"]
    r = call(app, "POST", "/api/bets/reveal", {"id": "B-001"})["bets"][0]["revealed"]
    assert r["mean"] == pytest.approx([0.38, 0.44, SECRET])
    assert r["score"] == pytest.approx((abs(0.4 - 0.44) + abs(0.5 - SECRET)) / 2 / 0.02)
    assert not call(app, "GET", URL)["sealed"]


def test_a_locked_bet_never_changes(app, tmp_path):
    call(app, "POST", "/api/bets", BET)
    first = BP.read(app.bets_file)[0]
    assert "waiting" in call(app, "POST", "/api/bets", BET | {"guess": [0.1, 0.1]}, 409)["error"]
    call(app, "POST", "/api/bets", BET | {"outcome": "mean_H"})
    add(tmp_path, 0.5)
    add(tmp_path, 1.0)
    call(app, "POST", "/api/bets/reveal", {"id": "B-001"})
    told = BP.read(app.bets_file)[0]
    assert told | {"revealed": None} == first
    for f in (tmp_path / "a1.0_s1").glob("summary.json"):          # a second reveal does not judge again
        f.write_text(json.dumps({"gini_wealth": 0.1, "mean_H": 0.1}), encoding="utf-8")
    call(app, "POST", "/api/bets/reveal", {"id": "B-001"})
    assert BP.read(app.bets_file)[0] == told
    call(app, "POST", "/api/bets/reveal", {"id": "B-002"})
    call(app, "POST", "/api/bets", BET)                             # a new entry, said to be after the worlds opened
    assert [(b["id"], b["worlds_open"]) for b in BP.read(app.bets_file)] == [("B-001", False), ("B-002", False), ("B-003", True)]


def test_the_book_round_trips(app):
    call(app, "POST", "/api/bets", BET | {"why": 'λ₂: "up"\n# not a comment'})
    bets = BP.read(app.bets_file)
    assert bets[0]["why"] == 'λ₂: "up"\n# not a comment' and bets[0]["guess"] == [0.4, 0.5]
    BP.write(app.bets_file, bets)
    assert BP.read(app.bets_file) == bets


def test_bad_bets_are_refused(app):
    for bad in ({"guess": [0.4]}, {"guess": [0.4, 1.2]}, {"guess": [0.4, None]}, {"guess": [0.4, True]}, {"guess": "x"},
                {"outcome": "seed"}, {"why": 3}):
        call(app, "POST", "/api/bets", BET | bad, 400)
    call(app, "POST", "/api/bets", {}, 400)
    call(app, "POST", "/api/bets", [1], 400)
    call(app, "POST", "/api/bets/reveal", {"id": "B-009"}, 400)
    call(app, "GET", "/api/bets?question=no", status=404)
    assert not app.bets_file.exists()


def test_a_bet_of_an_older_model_is_not_judged(app, tmp_path):
    call(app, "POST", "/api/bets", BET)
    bets = BP.read(app.bets_file)
    BP.write(app.bets_file, [bets[0] | {"version": "v0"}])
    add(tmp_path, 0.5)
    add(tmp_path, 1.0)
    assert "v0" in call(app, "POST", "/api/bets/reveal", {"id": "B-001"}, 409)["error"]


def test_the_real_book_is_only_for_the_real_runs(tmp_path):
    assert BP.default_file(ROOT / "runs") == ROOT / "findings" / "bets.yaml"
    assert BP.default_file(tmp_path).parent == tmp_path.resolve()


# ---------------------------------------------------------------- the seal
def every_answer(app):
    """The text of every route that answers about runs, worlds or bets."""
    w = "skill.alpha%20%3D%201.0%20·%2010%20years%20·%20N0%20%3D%204"
    out = []
    ids = list(app.catalog(fresh=True)["worlds"])
    from urllib.parse import quote
    paths = ["/api/catalog", "/api/chapters", "/api/scene/worlds", "/api/scene/bets", "/api/scene/rules", URL,
             "/api/seeds?run=a0.0_s1", "/api/jobs", "/api/params", "/api/seeds?run=a0.0_s1&compare=" + w]
    for wid in ids:
        paths += [f"/api/seeds?run=a0.0_s1&compare={quote(wid)}", f"/api/relation?run=a0.0_s1&x=age&y=H_mean&compare={quote(wid)}",
                  f"/api/series/pop?run=a0.0_s1&compare={quote(wid)}"]
    for rid in ("a1.0_s1", "a1.0_s2"):
        paths += [f"/api/seeds?run={rid}", f"/api/scene/years?run={rid}", f"/api/scene/cover?run={rid}", f"/api/runs/{rid}/casting",
                  f"/api/runs/{rid}/newborns", f"/api/rules/mortality/theory?run={rid}", f"/api/series/pop?run={rid}"]
    for p in paths:
        try:
            out.append(app.handle("GET", p)[2].decode())
        except ApiError as e:
            out.append(str(e))
    for p in ("summarise", "digest"):
        with pytest.raises(ApiError) as e:
            app.handle("POST", f"/api/runs/a1.0_s1/{p}")
        assert e.value.status == 423
    return out


@pytest.mark.parametrize("bet", [False, True])
def test_no_route_gives_a_sealed_result(app, tmp_path, bet):
    add(tmp_path, 0.5)
    add(tmp_path, 1.0)
    if bet:
        call(app, "POST", "/api/bets", BET)
    texts = every_answer(app)
    assert not any("0.987" in t or "0.967" in t or "1.007" in t for t in texts)
    for rid in ("a1.0_s1", "a0.5_s3"):
        call(app, "GET", f"/api/scene/years?run={rid}", status=423)
        call(app, "GET", f"/api/runs/{rid}/casting", status=423)
    assert app.default_run(app.catalog(fresh=True)).startswith("a0.0")
    assert any("sealed" in t for t in texts)


def test_the_seal_opens_at_the_reveal(app, tmp_path):
    add(tmp_path, 0.5)
    add(tmp_path, 1.0)
    call(app, "POST", "/api/bets", BET)
    call(app, "POST", "/api/bets/reveal", {"id": "B-001"})
    assert "0.987" in app.handle("GET", "/api/catalog")[2].decode()
    assert "0.987" in app.handle("GET", "/api/seeds?run=a1.0_s1")[2].decode()


def test_an_open_experiment_is_sealed_again_while_a_bet_waits(app, tmp_path):
    for x in (0.1, 0.2):
        for s in (1, 2, 3):
            tiny_run(tmp_path / f"t{x}_s{s}", version=V, seed=s, set={"family.tau": x}, summary={"gini_wealth": 0.5 + x})
    q = "family.tau · 10 years · N0 = 4"
    assert not app.catalog(fresh=True)["runs"]["t0.1_s1"].get("sealed")
    call(app, "POST", "/api/bets", BET | {"question": q})
    assert app.catalog(fresh=True)["runs"]["t0.1_s1"]["sealed"]
    assert BP.read(app.bets_file)[0]["worlds_open"]
    call(app, "POST", "/api/bets/reveal", {"id": "B-001"})
    assert not app.catalog(fresh=True)["runs"]["t0.1_s1"].get("sealed")


def test_the_island(app):
    sc = call(app, "GET", "/api/scene/bets")
    assert [o["kind"] for o in sc["objects"]] == ["easel", "board"] and sc["status"] == "place your bet"
    call(app, "POST", "/api/bets", BET)
    sc = call(app, "GET", "/api/scene/bets")
    assert sc["objects"][0]["state"] == "your bet is in · 0 of 6 runs" and sc["status"] == "1 bet"
