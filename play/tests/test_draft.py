"""The Dynasty Race: the packed races are sound, the rules are the ones of DRAFT.md, the Statistician never saw his world."""
import json

import numpy as np
import pytest

from play import draft_data as D

DATA = json.loads(D.OUT.read_text(encoding="utf-8"))


def final(goal, r):
    """The result a player can recount from what the page shows."""
    dead = next((e[0] for e in r["ev"] if e[1] == "die"), None)
    if goal in ("gold", "climb") and dead is not None:
        return -1e9 + dead
    return r["m"][D.GOALS[goal]]


def test_the_pack_is_light_varied_and_complete():
    assert D.OUT.stat().st_size < 3e6
    assert len(DATA["rounds"]) >= 30 and {r["goal"] for r in DATA["rounds"]} == set(D.GOALS)
    assert len({r["world"] for r in DATA["rounds"]}) >= 6
    for r in DATA["rounds"]:
        assert len(r["runners"]) == D.CROP == len({x["n"] for x in r["runners"]}) and sorted(r["order"]) == list(range(D.CROP))
        for x in r["runners"]:
            assert len(x["guess"]) == len(x["cards"]) == 3 and x["ev"] == sorted(x["ev"], key=lambda e: e[0])


def test_the_finish_follows_from_the_recorded_lives():
    for r in DATA["rounds"]:
        f = [final(r["goal"], r["runners"][i]) for i in r["order"]]
        assert all(a >= b for a, b in zip(f, f[1:])), (r["goal"], r["world"], f)


def test_nobody_runs_twice_for_the_same_goal():
    for goal in D.GOALS:
        ids = [(r["world"], x["id"]) for r in DATA["rounds"] if r["goal"] == goal for x in r["runners"]]
        assert len(ids) == len(set(ids))


def test_the_statistician_moves_by_the_rule():
    e = np.array([5.0, 4, 1, 6, 2, 0, 0, 0])
    assert D.statistician_move([0, 1, 2], [3, 4], None, e, 18) == ("swap", 2, 3)          # +5 points: worth more than doubling now
    assert D.statistician_move([0, 1, 2], [4], None, e, 18) == ("double", 0, None)        # +1 point is not more than SWAP_18
    assert D.statistician_move([0, 1, 2], [3, 4], None, e, 30) == ("double", 0, None)     # last chance to double
    assert D.statistician_move([0, 1, 2], [3, 4], 2, e, 30) == ("swap", 1, 3)             # a doubled runner is never swapped
    assert D.statistician_move([0, 3, 1], [4, 5], 0, e, 30) == ("pass", None, None)


def test_points_of_a_round():
    pred = np.tile(np.arange(8, 0, -1.0), (3, 1))
    card = (pred, pred, D.POINTS.astype(float))
    first = lambda free, c: free[0]
    keep = lambda *a: ("pass", None, None)
    a, b = D.play("A", {"A": first, "B": first}, {"A": keep, "B": keep}, card, None)      # A B B A A B: places 1, 4, 5 against 2, 3, 6
    assert (a, b) == (10 + 2 + 1, 6 + 4 + 0)


@pytest.fixture(scope="module")
def lives(tmp_path_factory):
    out = tmp_path_factory.mktemp("worlds")
    D.record([1, 2], out, n0=100, years=48)
    return D.load(out)


def test_recorded_lives_and_out_of_sample_fit(lives):
    w = lives[0]
    e = w.eligible("gold")
    assert len(e) >= 8 and (w.by[e] >= D.FIRST_YEAR).all()
    assert np.allclose(w.measure("climb")[e, 0], 0)
    joy = w.measure("joy")[e]
    assert (np.diff(joy, axis=1) >= 0).all()                                              # happiness only adds up
    ids = D.crops(w, "gold")[0]
    order = ids[D.order_of(w, "gold", ids)]
    alive = [i for i in order if w.alive[i, 40]]
    assert list(order[:len(alive)]) == alive and (np.diff(w.w[alive, 40]) <= 0).all()     # the richest first, the dead last
    seen = {}
    real = D.Statistician
    try:
        D.Statistician = lambda worlds, g, k: seen.setdefault((g, k, tuple(v.seed for v in worlds)), 1)
        D.GOALS, keep = {"gold": 40}, D.GOALS
        D.fit(lives)
    finally:
        D.Statistician, D.GOALS = real, keep
    assert {s for _, _, s in seen} == {(2,), (1,)}                         # always the other worlds only
    s = D.Statistician(lives[1:], "gold", 0)
    p, gone = s.of(w, "gold", ids, 0)
    assert np.isfinite(p).all() and not gone.any()
    assert abs(s.expected(p, gone, np.random.default_rng(0)).sum() - D.POINTS.sum()) < 1e-9
