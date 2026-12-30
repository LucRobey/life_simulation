"""The Mayor: the vote counts as RULES.md says, the rival's village is a true twin, a kept game comes back, debts end the game."""
import json

import pytest

from mayor import game as M


@pytest.fixture
def short(monkeypatch):
    monkeypatch.setattr(M, "YEARS", 1)
    monkeypatch.setattr(M, "TERMS", 2)
    monkeypatch.setattr(M, "SILENT", 0)


def strict(x):
    return json.loads(json.dumps(x, allow_nan=False))


def person(H, age=40):
    return {"age": age, "sex": 0, "H": H, "days": 5.0, "work": .5, "home": 1}


def test_the_vote_by_hand():
    mine = {1: person(.71), 2: person(.60), 3: person(.70), 9: person(.99, age=12)}
    there = {1: person(.70), 2: person(.60), 4: person(.50), 9: person(.10, age=12)}
    r = M.election(mine, there, 1)
    want = (1 / (1 + 2.718281828 ** -1) + .5 + 1 + 0) / 4                  # a point happier, the same, alive only here, dead only here
    assert r["share"] == pytest.approx(100 * want, abs=.051) and r["won"]
    assert (r["better"], r["worse"], r["same"], r["saved"], r["lost"], r["voters"]) == (1, 0, 1, 1, 1, 3)
    assert {v["id"] for v in r["voices"]} == {1, 2, 3, 4}


def test_doing_nothing_is_exactly_half_and_loses(short):
    g = M.Game(2)
    y = g.year((0, 0, 0))
    assert y["numbers"] == g.shadow()["numbers"] and g.poll(0)["share"] == 50
    r = g.vote()
    assert r["share"] == 50 and not r["won"] and g.over == "voted"
    with pytest.raises(ValueError):
        g.year((0, 0, 0))


def test_the_rival_closes_the_hall_but_keeps_the_land(short):
    g = M.Game(2)
    g.year((10, 20, 5))
    assert g.now.w.hall.coins < 0
    t = g.now.rival()
    assert t.w.hall.coins == 0 and t.w.hall.land == g.now.w.hall.land > 0
    assert all(t.w.cfg.village[d] == 0 for d in M.DIALS) and g.now.w.cfg.village.tau == .1


def test_a_budget_outside_the_dials_is_refused(short):
    g = M.Game(2)
    for bad in ((41, 0, 0), (-1, 0, 0), (10, 5)):
        with pytest.raises(ValueError):
            g.year(bad)
    assert g.budgets == []


def test_a_debt_of_a_year_of_wages_ends_the_game(monkeypatch):
    monkeypatch.setattr(M, "YEARS", 4)
    g = M.Game(2)
    while not g.over:
        y = g.year((0, 40, 40))
    assert g.over == "bankrupt" == y["over"] and len(g.budgets) == 2
    with pytest.raises(ValueError):
        g.vote()


def test_a_kept_game_comes_back_the_same(short):
    """From the seed, the budgets and the elections already told, without living the first rival again."""
    M.call("new", {"id": "a", "seed": 5})
    M.call("year", {"id": "a", "budget": [0, 40, 0]})
    told = strict(M.call("vote", {"id": "a"}))
    assert told["won"], "land on credit is worth a year of votes here"
    M.call("year", {"id": "a", "budget": [10, 5, 5], "n": 0})
    M.call("new", {"id": "b", "seed": 5})
    M.call("year", {"id": "b", "budget": [0, 40, 0]})
    M.call("known", {"id": "b", "result": told["table"]["hist"][0]})
    M.call("year", {"id": "b", "budget": [10, 5, 5]})
    for i in "ab":
        M.call("shadow", {"id": i})
    assert strict(M.call("resume", {"id": "a"})) == strict(M.call("resume", {"id": "b"}))
    assert strict(M.call("vote", {"id": "a"})) == strict(M.call("vote", {"id": "b"}))
    assert M.call("resume", {"id": "nobody"}) is None
