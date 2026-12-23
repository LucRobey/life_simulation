"""One life (play/LIFE.md): the twin is the untouched engine, a hand changes one person's choices, a game can be played."""
import json

import numpy as np
import pytest

from play import life                                     # first: it finds the engine (src/lifesim)
from play.engine import config, world
from lifesim.systems import births, education, pairing, spending, work

SEED, ME = 22, 14                                             # she leaves home at 18 and never studies


def same(a, b):
    """Every array of two worlds, bit for bit."""
    for ta, tb in ((a.st.p, b.st.p), (a.st.hh, b.st.hh)):
        assert ta.n == tb.n
        for name in ta._fields:
            assert np.array_equal(getattr(ta, name)[: ta.n], getattr(tb, name)[: tb.n]), name
    assert a.day == b.day and a.p_food == b.p_food


@pytest.fixture(scope="module")
def born():
    return life.to_eighteen(life.found(SEED), ME)


def start(w, hand=None):
    L = life.Life(w, ME, hand).copy()
    L.names, L.story, L.exes, L.journal, L.years, L.flags = life.Names(SEED), [], (), [], [], {}
    return L


def test_twin_is_the_plain_engine_and_an_empty_hand_changes_nothing(born):
    twin, idle = start(born), start(born, life.Hand(ME))
    plain = world(config(life.N0), SEED)
    days = born.day + 900
    while plain.day < days:
        plain.step()
    while twin.w.day < days:
        twin.step()
        idle.step()
    same(plain, twin.w)
    same(plain, idle.w)


def test_choices_change_the_life_and_only_through_the_hand(born):
    real = (work.softmax_pick, births.birth_utility, births.rested, spending.household_terms, education.enrol_utility, pairing.choose_with)
    hands = []
    for effort, purse in ((0, "model"), (10, "model"), (10, "save")):
        L = start(born, life.Hand(ME))
        L.hand.effort, L.hand.purse, L.hand.love, L.hand.child = effort, purse, False, False
        for _ in range(500):
            L.step()
        p = L.w.st.p
        assert p.partner[ME] < 0                              # nobody was let in
        hands.append((float(p.S[ME]), float(L.w.st.hh.m[p.hh[ME]]), int(round(10 * p.e[ME]))))
    assert hands[0][2] == 0 and hands[1][2] >= 5
    assert hands[1][0] > hands[0][0] and hands[2][1] > hands[1][1]          # work teaches, saving saves
    assert real == (work.softmax_pick, births.birth_utility, births.rested, spending.household_terms, education.enrol_utility, pairing.choose_with)


def bot(a):
    """A simple player: works at 5, says yes to the first who agrees, one child, schools everybody."""
    if a["kind"] == "love":
        return next((c["id"] for c in a["cands"] if c["yes"]), None)
    return True


def test_a_game_from_the_cards_to_a_wedding_or_forty():
    cards = life.call("deal", {"deal": 3})["cards"]
    assert len(cards) == 3 and len({c["seed"] for c in cards}) == 3
    g = life.call("new", {"seed": SEED, "me": ME})["game"]
    while not life.call("grow", {"game": g})["ready"]:
        pass
    tick, args, kinds = 0, {}, set()
    for _ in range(25):
        out = life.call("go", {"game": g, "tick": tick, "hand": {"effort": 5, "child": True}, **args})
        json.dumps(out, allow_nan=False)
        again = life.call("go", {"game": g, "tick": tick, "hand": {"effort": 5, "child": True}, **args})
        assert out == again                                   # the same evening and the same choice: the same year
        tick, args, ask = out["tick"], {}, out["ask"]
        json.dumps(life.call("twin", {"game": g}), allow_nan=False)
        if ask:
            kinds.add(ask["kind"])
            args = {"crossroads": True} if ask["kind"] == "path" else {"answers": {ask["key"]: bot(ask)}}
        if out["dead"] or out["me"].get("mate"):
            break
    assert "path" in kinds
    assert life.call("journal", {"game": g})["journal"]
