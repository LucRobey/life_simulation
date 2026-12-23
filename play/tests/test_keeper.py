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


def test_a_rule_that_moves_nobody_gives_the_same_island_twice():
    """What lets "let them be" live only one of the two islands, and gives every difference to the card."""
    g = K.Game(3, "glad")
    a, b = g.now.twin(), g.now.twin()
    assert a.year() == b.year()


def test_letting_them_be_is_no_bet_and_one_world(short):
    g = K.Game(3, "glad")
    purse = g.purse
    g.play(None, 1, 3)
    assert g.now is g.ghost and g.purse == purse + K.PASS
    g.year("ghost")
    r = g.result()
    assert r["delta"] == 0 and r["won"] == r["back"] == r["stake"] == 0 and not r["right"]
    assert g.now is not g.ghost and len(g.wild_years) == 1                 # the untouched island goes on by itself


def test_a_stake_comes_back_double_or_not_at_all(short):
    for right in (True, False):
        g = K.Game(9, "equal")
        card = min(g.hand, key=lambda c: K.CARDS[c][2])
        purse = g.purse - K.CARDS[card][2]
        with pytest.raises(ValueError):
            g.play(card, 0, K.STAKE + 1)
        g.year("ghost"), g.year("now", card)
        k = g.ask(card)
        truth = K.side(K.gap(K.shown(g.ahead[card].sums()), K.shown(g.ghost.sums()), k), K.NUMBERS[k][4])
        g.play(card, truth if right else (truth + 2) % 3 - 1, 2)
        assert g.purse == purse - 2
        assert g.result()["purse"] == purse + (2 if right else -2)


def test_thinking_ahead_changes_nothing(short):
    def play(ahead):
        g = K.Game(9, "equal")
        hand = [c for c in g.hand if K.CARDS[c][2] <= g.purse]
        if ahead:
            first = g.year("now", hand[1], 0)
            assert g.year("now", hand[1], 0) is first                      # asked twice, lived once
            g.year("now", hand[0], 0)
        why = g.play(hand[0], 1, 1)["why"]
        g.year("ghost")
        return g.year("now", hand[0], 0), why, g.result()
    assert play(True) == play(False)


def test_no_number_is_asked_again_while_the_card_has_another():
    g = K.Game.__new__(K.Game)
    g.seed, g.mission, g.season, g.played = 1, "full", 1, []
    for card in K.CARDS:
        assert set(K.questions(card)) <= set(K.QUESTIONS) and set(K.TESTS[card]) == set(K.questions(card))
        g.played, seen = [], []
        for _ in K.questions(card):
            seen.append(g.ask(card))
            g.played.append({"key": seen[-1], "card": card})
        assert len(set(seen)) == len(seen)


def test_a_closed_game_comes_back(short):
    """From the server's memory, and from the seed and the choices alone (the twin's numbers are kept by the page)."""
    o = K.call("new", {"seed": 5, "mission": "glad", "id": "a"})
    card = next(c for c in o["table"]["cards"] if c["can"])["id"]
    K.call("play", {"id": "a", "card": card, "guess": 1, "stake": 1})
    K.call("year", {"id": "a", "who": "ghost"})
    y = K.call("year", {"id": "a", "who": "now"})
    mid = strict(K.call("resume", {"id": "a"}))
    assert mid["card"] == card and mid["stake"] == 1 and mid["now"] == [strict(y)]
    r = K.call("result", {"id": "a"})
    K.call("new", {"seed": 5, "mission": "glad", "id": "b"})
    K.call("play", {"id": "b", "card": card, "guess": 1, "stake": 1})
    K.call("year", {"id": "b", "who": "now"})
    K.call("result", {"id": "b", "twin": strict(r["sums"])})
    a, b = (strict(K.call("resume", {"id": i})) for i in "ab")
    assert a["table"].pop("wild_left") == 1 and b["table"].pop("wild_left") == 2        # the untouched island must live its years again
    assert a == b and a["card"] is None
    assert K.call("resume", {"id": "nobody"}) is None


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
    assert e["wild"] is not None and e["total"] == e["mission"]["points"] + e["points"] + e["left"]


def test_a_difference_is_the_one_between_the_numbers_on_the_page():
    """0.774 against 0.726 reads 0.77 against 0.73: 0.04 dearer, never 0.05."""
    zero = {k: 0.0 for k in K.NUMBERS}
    a, b = K.shown({**zero, "bread": .774, "purse": 7.04}), K.shown({**zero, "bread": .726, "purse": 7.01})
    assert K.gap(a, b, "bread") == .04 and K.gap(a, b, "purse") == 0


def test_the_end_says_what_each_card_did_to_the_wish(short):
    g = K.Game(5, "full")
    results = []
    for card in (next(c for c in g.hand if K.CARDS[c][2] <= g.purse), None):
        g.play(card, 0)
        g.year("ghost")
        if card:
            g.year("now")
        results.append(g.result())
    g.year("wild")
    e = strict(g.end())
    assert [p["wish"] for p in e["played"]] == [r["all"]["people"][0] - r["all"]["people"][1] for r in results]
    assert e["played"][1]["wish"] == 0 and e["marks"]["added"] == sum(p["wish"] for p in e["played"])
    assert e["marks"]["gap"] == e["mission"]["value"] - e["wild"]["value"]


def test_never_playing_ends_as_the_untouched_island(short):
    g = K.Game(5, "glad")
    for _ in range(2):
        g.play(None, 0)
        g.year("ghost")
        g.result()
    g.year("wild")
    e = g.end()
    assert e["mission"]["value"] == e["wild"]["value"] and e["marks"]["gap"] == e["marks"]["added"] == 0 and e["marks"]["best"] is None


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
    g.season = K.SEASONS
    for m, (_, _, key, way, lines, zero) in K.MISSIONS.items():
        g.mission = m
        assert zero != lines[2]
        def at(v):
            hist = [{**{k: 0.0 for k in K.NUMBERS}, "happy": 90.0} for _ in range(K.SEASONS)]
            hist[-1][key] = v
            return g.progress(hist)
        assert at(zero)["points"] == 0 and at(lines[2])["points"] == 100 and at(lines[2])["stars"] == 3
        assert at((zero + lines[2]) / 2)["points"] == 50 and at(zero)["stars"] == 0
    g.mission = "full"
    crowded = g.progress([{**{k: 0.0 for k in K.NUMBERS}, "people": 300.0, "happy": K.WARM - 1.0}])
    assert crowded["stars"] == 0 and crowded["points"] == 0


def test_a_disaster_in_the_first_forty_years_can_be_made_good():
    g = K.Game.__new__(K.Game)
    g.mission, g.season = "fed", 3
    bad, good = ({**{k: 0.0 for k in K.NUMBERS}, "starved": v} for v in (30.0, 0.0))
    first = g.progress([bad, good, good])
    assert first["value"] == 30 and not first["counts"]
    g.season = K.SEASONS
    last = g.progress([bad] * 4 + [good] * 4)
    assert last["counts"] and last["stars"] == 3 and last["points"] == 100


def test_the_price_of_bread_in_why_is_the_engines():
    g = K.Game(4, "glad")
    old = g.now.w.cfg.copy()
    K.apply(g.now.w.cfg, "land", 2)
    line = K.maths(g.now, old, "land")["lines"][1]
    n = g.now.w.st.alive_ids().size
    assert float(line["before"]) == pytest.approx((n / 110) ** K.ETA, abs=.006) and float(line["after"]) == pytest.approx((n / 150) ** K.ETA, abs=.006)
