"""M13, Adopt a newborn (G2, docs/ANALYSIS.md): every baby is dealt equally often, a hand-made world
gives the expected winners, luck's score is the exact chance, and the deal never knows the future."""
import json
from collections import Counter

import numpy as np
import pytest

from app_fixtures import ROOT  # noqa: F401,I001 (puts analysis/ and src/ on the path first)
import fake_run
import newborns as NB
from app.panels import newborns as NP
from app.server import ApiError, App
from settings import app_settings


# ---------------------------------------------------------------- the deals
@pytest.mark.parametrize("n", [8, 9, 13, 22, 40])
def test_every_baby_is_in_exactly_eight_deals(n):
    rng = np.random.default_rng(n)
    ids = np.arange(100, 100 + n)
    d = NB.deals(ids, rng.random(n), rng.random(n), 8)
    assert d.shape == (n, 8)
    assert all(len(set(r)) == 8 for r in d.tolist())
    assert Counter(d.ravel().tolist()) == {i: 8 for i in ids.tolist()}


def test_a_deal_covers_the_wealth_quarters_and_a_small_cohort_has_none():
    n = 40
    for hand in NB.deals(np.arange(n), np.arange(n), np.random.default_rng(0).random(n), 8).tolist():
        assert Counter(i * 4 // n for i in hand) == {0: 2, 1: 2, 2: 2, 3: 2}
    assert len(NB.deals(np.arange(7), np.zeros(7), np.zeros(7), 8)) == 0


# ---------------------------------------------------------------- a hand-made world
def table(rows):
    """rows of (year, id, age, money, H)."""
    c = list(zip(*rows))
    return {"year": np.array(c[0]), "id": np.array(c[1]), "age": np.array(c[2], float), "money_pc": np.array(c[3], float),
            "K_pc": np.zeros(len(rows)), "H_mean": np.array(c[4], float)}


def world():
    """1, 2, 3 are born in year 0: 1 ends rich, 2 poor, 3 dies at 20. Six rich people of 80 live all along."""
    rows = []
    for t in range(0, 61):
        rows += [(t, 1, t, 100, 0.2), (t, 2, t, 1, 0.8)]
        if t <= 20:
            rows.append((t, 3, t, 500, 0.5))
        rows += [(t, 10 + k, t + 1, 10 + k, 0.5) for k in range(4)]      # age-peers, money 10..13
        rows += [(t, 90 + k, 80, 1000, 0.5) for k in range(6)]
    return NB.Outcomes(table(rows), {})


def test_rich_is_the_rank_among_age_peers_at_50():
    o = world()
    assert o.rich(1) == pytest.approx(5.5 / 6)        # richest of 6 peers: the rich old people do not count
    assert o.rich(2) == pytest.approx(0.5 / 6)
    assert np.isnan(o.rich(3))                        # died at 20
    assert NB.wins("rich", [o.rich(i) for i in (1, 2, 3)], []).tolist() == [True, False, False]


def test_rich_is_read_at_the_first_snapshot_in_completed_years():
    rows = [(t, 1, t + 0.4, 1, 0.5) for t in range(55)]
    o = NB.Outcomes(table(rows), {})
    assert rows[o.row_at_age(1)][0] == 50


def test_happy_is_the_lifetime_mean_against_the_cohort_median():
    o = world()
    assert [o.happy(i) for i in (1, 2, 3)] == pytest.approx([0.2, 0.8, 0.5])
    assert NB.wins("happy", [0.2, 0.8, 0.5], [0.2, 0.8, 0.5]).tolist() == [False, True, False]


def test_lineage_counts_living_descendants_once_and_ties_win():
    rows = [(t, i, t, 1, 0.5) for t in range(3) for i in (1, 2, 3)]
    rows += [(1, 21, 0, 1, 0.5), (2, 22, 0, 1, 0.5), (2, 23, 0, 1, 0.5)]
    # 2's child 21 died in year 2, child 20 was never in a snapshot; 22 descends from 2 through both: counted once
    o = NB.Outcomes(table(rows), {2: [20, 21], 20: [22], 21: [22], 3: [23]})
    assert [o.lineage(i) for i in (1, 2, 3)] == [0, 1, 1]
    assert o.descendants(2) == {20, 21, 22}
    assert o.path("lineage", 2, [0, 1, 2]) == [0, 1, 1]
    assert NB.wins("lineage", [0, 1, 1], []).tolist() == [False, True, True]
    assert not NB.wins("lineage", [0, 0], []).any()


def test_a_strategy_shares_its_ties():
    assert NB.score([1, 3, 2], [False, True, False]) == 1
    assert NB.score([3, 3, 2], [False, True, True]) == 0.5


def test_the_years_offered_leave_time_to_turn_fifty():
    assert NB.year_range(299, 100, 50) == (100, 248)
    assert NB.year_range(60, 24, 50) is None


# ---------------------------------------------------------------- the routes, on a synthetic run
@pytest.fixture(scope="module")
def app(tmp_path_factory):
    runs = tmp_path_factory.mktemp("runs")
    f = fake_run.Fake(300, 130, 7)
    f.run()
    fake_run.write(str(runs / "fake_s7"), f, 300, 130, 7)
    a = App(runs, settings=app_settings())
    a.quiet = True
    return a


def call(app, method, path, body=None, status=200):
    try:
        st, _, out = app.handle(method, path, json.dumps(body).encode() if body is not None else None)
    except ApiError as e:
        st, out = e.status, json.dumps({"error": str(e)})
    assert st == status, out
    return json.loads(out)


URL = "/api/runs/fake_s7/newborns"


def game(app):
    return NP.game(app.runs_dir / "fake_s7", app.settings)


def a_year(app):
    return game(app).years()[0]


def test_a_deal_is_reproducible_and_says_nothing_of_the_future(app):
    t = a_year(app)
    d = call(app, "GET", f"{URL}?year={t}&draw=3")
    assert d == call(app, "GET", f"{URL}?year={t}&draw=3")
    assert d["year"] == t and len({b["id"] for b in d["babies"]}) == 8
    for b in d["babies"]:
        assert set(b) == {"id", "name", "sex", "parents", "rank", "fifth", "siblings", "n_hh", "traits"}
    assert set(d) == {"run", "year", "draw", "n", "range", "babies", "questions", "traits", "last", "age", "years_per_second"}


def test_the_deals_do_not_change_when_the_future_is_cut_off(app):
    """Delete every row after the birth year: the same babies are dealt."""
    g, t = game(app), a_year(app)
    y = g.b.run.yearly
    past = {k: v[y["year"] <= t] for k, v in y.items()}
    p = NB.Pool(past)
    ids = p.cohort(t).tolist()
    w = past["money_pc"] + past.get("K_pc", 0.0)
    cut = NB.deals(ids, [w[p.row_of[i]] for i in ids], [past["I"][p.row_of[i]] for i in ids], 8)
    assert len(cut) and np.array_equal(cut, g.deals(t))


def test_successive_draws_go_through_every_deal(app):
    g, t = game(app), a_year(app)
    assert {frozenset(g.hand(t, k)) for k in range(len(g.deals(t)))} == {frozenset(r) for r in g.deals(t).tolist()}


@pytest.mark.parametrize("question", NB.QUESTIONS)
def test_the_reveal_agrees_with_the_outcomes(app, question):
    g, t = game(app), a_year(app)
    hand = [b["id"] for b in call(app, "GET", f"{URL}?year={t}&draw=1")["babies"]]
    body = {"year": t, "draw": 1, "question": question, "pick": hand[0]}
    r = call(app, "POST", f"{URL}/reveal", body)
    assert r == call(app, "POST", f"{URL}/reveal", body)
    assert [b["id"] for b in r["babies"]] == hand
    _, w = g.won(question, hand, t)
    assert [b["won"] for b in r["babies"]] == w.tolist() and r["won"] == w[0]
    assert r["luck"] == pytest.approx(w.mean())
    for b in r["babies"]:
        assert len(b["path"]) == len(b["H"]) == len(b["age"]) == len(r["years"])
        if question == "lineage":
            assert b["path"][-1] == b["value"]
        elif question == "happy":
            assert [p for p in b["path"] if p is not None][-1] == b["value"]
        elif b["value"] is None:
            assert "died" in b["says"] and not b["won"]
        else:
            assert b["path"][next(k for k, a in enumerate(b["age"]) if a is not None and a >= 50)] == b["value"]


@pytest.mark.parametrize("question", NB.QUESTIONS)
def test_luck_is_the_exact_chance_of_winning(app, question):
    """Random = the share of winners over all deals. For the two questions that do not depend on the
    deal this is the plain share of winning babies, each baby being dealt equally often."""
    g = game(app)
    rows, n = g.strategies(question)
    luck = next(r["score"] for r in rows if r["luck"])
    picks = [float(x) for t in g.years() for k in range(len(g.deals(t))) for x in g.won(question, g.hand(t, k), t)[1]]
    assert n == len(picks) / 8
    assert luck == pytest.approx(np.mean(picks))
    if question != "lineage":
        babies = [float(x) for t in g.years() for x in g.won(question, g.pool.cohort(t).tolist(), t)[1]]
        assert luck == pytest.approx(np.mean(babies))


def test_wrong_adoptions_are_refused(app):
    t = a_year(app)
    hand = [b["id"] for b in call(app, "GET", f"{URL}?year={t}&draw=0")["babies"]]
    ok = {"year": t, "draw": 0, "question": "rich", "pick": hand[0]}
    for bad in ({"pick": 0}, {"question": "tall"}, {"question": []}, {"year": 5}, {"draw": -1}, {"pick": "x"}, {"pick": None}):
        call(app, "POST", f"{URL}/reveal", ok | bad, 400)
    call(app, "POST", f"{URL}/reveal", {}, 400)
    call(app, "POST", f"{URL}/reveal", [1], 400)
    call(app, "GET", f"{URL}?draw=-1", status=400)
    call(app, "GET", f"{URL}/reveal", status=404)
    call(app, "GET", "/api/runs/nobody/newborns", status=404)


def test_a_short_run_says_so(tmp_path):
    f = fake_run.Fake(60, 30, 1)
    f.run()
    fake_run.write(str(tmp_path / "short_s1"), f, 60, 30, 1)
    a = App(tmp_path, settings=app_settings())
    assert "too short" in call(a, "GET", "/api/runs/short_s1/newborns", status=409)["error"]
