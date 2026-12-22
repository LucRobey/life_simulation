"""M7: one card per prediction (analysis/detectors/hypotheses.py), read from a hypotheses table whose
results are chosen by hand."""
import numpy as np
import pytest

from app_fixtures import ROOT  # noqa: F401,I001 (puts analysis/ and src/ on the path first)
import detectors
import hypotheses as H
from detectors import hypotheses as D
from detectors.cards import CARD_KEYS, VERDICTS
from settings import app_settings


def results(**chosen):
    res = {rid: H.untestable(0, "too few people") for tid, *_ in H.PREDICTIONS for rid in H.PARTS.get(tid, (tid,))}
    for rid, r in chosen.items():
        res[rid.replace("_", ".")] = r
    return res


def cards_of(res):
    s = app_settings()
    return {c["data"]["test"]: c for c in D.detect({"hypotheses": H.table(res, s)}, s)}, s


def test_one_card_per_prediction_with_every_key():
    cards, s = cards_of(results())
    assert list(cards) == [p[0] for p in H.PREDICTIONS]
    for c in cards.values():
        assert set(c) == set(CARD_KEYS) and c["verdict"] in VERDICTS and c["lens"] == "P6"
        assert c["title"] and c["text"] and c["why"] and c["links"] == [{"panel": "P6", "args": {"test": c["data"]["test"]}}]
        assert c["verdict"] == "not testable yet" and c["score"] == 0 and c["shape"] is None
    assert "two worlds" in cards["C5.3"]["text"] and "M8" in cards["C5.1"]["text"]


def test_the_verdict_word_score_and_z_of_a_card():
    flag = float(app_settings()["digest"]["z_flag"])
    cards, _ = cards_of(results(
        C5_6b=H.result(0.02, 0.004, 900, H_couple=0.6, H_single=0.58),            # z = 5: supported
        C5_6c=H.result(-0.1, 0.05, 300, share=0.4),                                  # z = -2: undecided
        AN_1a=H.result(-0.2, 0.02, 600, b=0.2, r2=0.1, x_mean=0.5),                 # z = -10: refuted
        AN_1b=H.result(0.09, 0.002, 580, d_all=0.04, n_all=600, share_free=0.6, half_years=2),   # z = 45: supported
        C5_1a=H.pooled_z(4.0, 6) | {"gene": "altruism"}, C5_1b=H.pooled_z(3.5, 6) | {"gene": "d_child"},
        A11_4a=H.pooled_z(1.0, 6) | {"gene": "b_wealth"}, A11_4b=H.pooled_z(-2.0, 6) | {"gene": "b_wage"},
        A11_5a=H.pooled_z(0.5, 6) | {"gene": "b_happy"}, A11_5b=H.pooled_z(-5.0, 6) | {"gene": "b_similar"}))
    b = cards["C5.6b"]
    assert b["verdict"] == "supported" and b["data"]["z"] == pytest.approx(5) and b["score"] == pytest.approx(min(1, 5 / (2 * flag)))
    assert b["shape"] == "zBars" and b["data"]["parts"][0]["z"] == pytest.approx(5)
    assert cards["C5.6c"]["verdict"] == "undecided" and cards["C5.6c"]["score"] == pytest.approx(2 / (2 * flag))
    an1 = cards["AN.1"]                                     # one part refuted: the test is, with that part's z
    assert an1["verdict"] == "refuted" and an1["score"] == 1.0 and an1["data"]["z"] == pytest.approx(-10)
    assert [p["label"] for p in an1["data"]["parts"]] == ["a · by wealth", "b · by need"]
    assert "character" in an1["text"] and "no child to care for" in an1["text"] and "all their years" in an1["text"]
    c51 = cards["C5.1"]                                     # both parts supported: the weaker part's z
    assert c51["verdict"] == "supported" and c51["data"]["z"] == pytest.approx(3.5) and c51["data"]["gene"] == "altruism"
    assert [p["label"] for p in c51["data"]["parts"]] == ["α", "δ"]
    a4, a5 = cards["A11.4"], cards["A11.5"]
    assert a4["verdict"] == "supported" and a4["data"]["word"] == "within drift" and a4["data"]["z"] == pytest.approx(-2)
    assert a5["verdict"] == "refuted" and a5["data"]["word"] == "refuted" and a5["data"]["z"] == pytest.approx(-5)
    assert "within drift" in a4["text"] and "Z =" in a4["text"]


def test_rich_but_unhappy_is_one_card_with_two_parts_and_says_what_it_leaves_out():
    cards, _ = cards_of(results(AN_6a=H.result(0.12, 0.02, 2800, b=0.12, traits=7), AN_6b=H.result(0.10, 0.02, 2800, b=-0.10, traits=7)))
    c = cards["AN.6"]
    assert c["verdict"] == "supported" and c["data"]["z"] == pytest.approx(5) and c["shape"] == "zBars"
    assert [p["label"] for p in c["data"]["parts"]] == ["a · rich", "b · unhappy"]
    assert "not tested" in c["text"] and "warm" in c["text"]
    cards, _ = cards_of(results(AN_6a=H.result(0.12, 0.02, 2800, b=0.12, traits=7), AN_6b=H.result(-0.10, 0.02, 2800, b=0.10, traits=7)))
    assert cards["AN.6"]["verdict"] == "refuted" and cards["AN.6"]["data"]["z"] == pytest.approx(-5)   # rich and happy
    cards, _ = cards_of(results(AN_6a=H.result(0.12, 0.02, 600, b=0.12, traits=7), AN_6b=H.result(0.04, 0.02, 600, b=-0.04, traits=7)))
    assert cards["AN.6"]["verdict"] == "undecided"
    assert "not tested" in cards_of(results())[0]["AN.6"]["text"]


def test_a_part_left_untestable_keeps_the_test_open():
    cards, _ = cards_of(results(C5_4b=H.result(0.2, 0.05, 900, eras=[{"from": 0, "to": 100, "n": 400, "slope": 0.1, "se": 0.03},
                                                                     {"from": 200, "to": 300, "n": 500, "slope": 0.3, "se": 0.04}])))
    assert cards["C5.4"]["verdict"] == "undecided" and cards["C5.4"]["data"]["z"] == pytest.approx(4)


def test_the_detector_is_registered_and_old_digests_give_no_card():
    assert D in detectors.DETECTORS and D.NAME == "hypotheses"
    assert D.detect({}, app_settings()) == [] and D.detect({"hypotheses": H.empty()}, app_settings()) == []
    assert np.isnan(H.untestable()["z"])
