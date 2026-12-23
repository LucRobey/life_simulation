"""The Keeper: a card changes its numbers and nothing else, the twin is a true twin, bets and missions count as KEEPER.md says."""
import json

import pytest

from play import keeper as K


@pytest.fixture
def short(monkeypatch):
    monkeypatch.setattr(K, "YEARS", 1)
    monkeypatch.setattr(K, "SEASONS", 2)


def flat(cfg):
    return {f"{s}.{k}": v for s, sec in cfg.to_dict().items() for k, v in sec.items()}


def strict(x):
    return json.loads(json.dumps(x, allow_nan=False))


def test_every_card_moves_only_its_own_numbers_and_says_so():
    base = K.config(K.N0)
    for card, (ladder, step, cost, title, what, words, asks, chain) in K.CARDS.items():
        cfg = base.copy()
        i = K.place(K.START, card)
        assert i is not None, f"{card} cannot be played on a new island"
        K.apply(cfg, ladder, i)
        a, b = flat(base), flat(cfg)
        assert {k for k in a if a[k] != b[k]} == set(K.LADDERS[ladder][i]), card
        head, before, after, tail = K.say_setting(card, K.START[ladder], i)
        assert before != after and cost != 0
        assert set(asks) <= {c[0] for c in chain} <= set(K.NUMBERS), "the bet's number is always explained"


def test_letting_them_be_gives_the_same_island_twice(short):
    g = K.Game(3, "glad")
    g.play(None, 1)
    now, ghost = g.year("now"), g.year("ghost")
    assert now == ghost
    r = g.result()
    assert r["delta"] == 0 and r["won"] == 0 and not r["right"]            # no bet, no points


def test_a_game_from_the_first_card_to_the_stars(short):
    o = strict(K.call("new", {"seed": 5, "mission": "fed", "id": "t"}))
    for s in range(2):
        g = K.GAMES["t"]
        hand = o["table"]["cards"] if s == 0 else r["table"]["cards"]
        assert len(hand) == K.HAND and len({c["ladder"] for c in hand}) == K.HAND and any(c["can"] for c in hand)
        card = next(c for c in hand if c["can"])
        purse = g.purse
        with pytest.raises(ValueError):
            K.call("year", {"id": "t", "who": "now"})                       # the card first
        why = strict(K.call("play", {"id": "t", "card": card["id"], "guess": 0}))["why"]
        assert why["lines"] and g.purse == purse - card["cost"]
        strict(K.call("year", {"id": "t", "who": "ghost"}))
        y = strict(K.call("year", {"id": "t", "who": "now"}))
        homes = {h[0] for h in y["homes"]}
        assert all(p[1] in homes for p in y["people"]) and len(y["people"]) == y["numbers"]["people"]
        r = strict(K.call("result", {"id": "t"}))
        assert r["won"] == (K.GUESS_POINTS if r["truth"] == 0 else 0)
        assert r["mine"] - r["twin"] == pytest.approx(r["delta"])
    assert r["last"] and "table" not in r
    K.call("year", {"id": "t", "who": "wild"})
    e = strict(K.call("end", {"id": "t"}))
    assert e["wild"] is not None and e["total"] == e["mission"]["points"] + e["points"]


def test_three_other_cards_once_a_season_for_two_favours():
    g = K.Game(6, "full")
    first, purse = list(g.hand), g.purse
    t = g.others()
    assert g.purse == purse - K.OTHERS and t["others"] is None and not set(first) & set(g.hand)
    with pytest.raises(ValueError):
        g.others()


def test_the_same_seed_and_choices_give_the_same_game(short):
    def play():
        g = K.Game(9, "equal")
        g.play(next(c for c in g.hand if K.CARDS[c][2] <= g.purse), 1)
        g.year("ghost")
        return g.year("now"), g.result()
    assert play() == play()


def test_mission_points_are_a_straight_line_from_nothing_to_the_third_star():
    g = K.Game.__new__(K.Game)
    for m, (_, _, key, way, lines, zero) in K.MISSIONS.items():
        g.mission = m
        def at(v):
            return g.progress([{**{k: 0.0 for k in K.NUMBERS}, "happy": 90.0, key: v}])
        assert at(zero)["points"] == 0 and at(lines[2])["points"] == 100 and at(lines[2])["stars"] == 3
        assert at((zero + lines[2]) / 2)["points"] == 50 and at(zero)["stars"] == 0
    g.mission = "full"
    crowded = g.progress([{**{k: 0.0 for k in K.NUMBERS}, "people": 300.0, "happy": K.WARM - 1.0}])
    assert crowded["stars"] == 0 and crowded["points"] == 0


def test_the_price_of_bread_in_why_is_the_engines():
    g = K.Game(4, "glad")
    old = g.now.w.cfg.copy()
    K.apply(g.now.w.cfg, "land", 2)
    line = K.maths(g.now, old, "land")["lines"][1]
    n = g.now.w.st.alive_ids().size
    assert float(line["before"]) == pytest.approx((n / 110) ** K.ETA, abs=.006) and float(line["after"]) == pytest.approx((n / 150) ** K.ETA, abs=.006)
