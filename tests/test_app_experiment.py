"""M20, the experiment room (docs/ANALYSIS.md "The experiment room", docs/APP.md 9.13): the four answers by hand, their rates by
simulation, no number while a pair is missing, and a small real experiment through the queue."""
import json
import math

import numpy as np
import pytest

from app_fixtures import tiny_run  # noqa: I001 (puts analysis/ and src/ on the path first)
import experiment as E
from app import launch
from app import subjects as SB
from app.panels import experiment as X
from app.server import ApiError, App
from settings import app_settings

V = "v-test"
KEYS = [o["key"] for o in app_settings()["experiment"]["outcomes"]]


# ---------------------------------------------------------------- the math
def test_the_errors_by_hand():
    r = E.judge([10, 10, 10, 10], [11, 13, 11, 13], m=1)                    # d = 1 3 1 3: mean 2, sd 2/sqrt(3), e 1/sqrt(3)
    assert r["mean"] == 2 and r["sd"] == pytest.approx(2 / math.sqrt(3)) and r["e"] == pytest.approx(1 / math.sqrt(3))
    assert (r["lo"], r["hi"]) == pytest.approx((2 - math.sqrt(3), 2 + math.sqrt(3)))
    assert r["answer"] == "moved" and r["need"] == 22                       # (4 * 1.1547 / 1)^2 = 21.3


@pytest.mark.parametrize("d, m, answer", [
    ([5, 6, 5, 6, 5], 2, "moved"), ([-5, -6, -5, -6, -5], 2, "moved"), ([5, 6, 5, 6, 5], 8, "little"),
    ([1, -1, 1, -1, 0], 2, "nothing"), ([1, -1, 1, -1, 0], 1, "unclear"), ([0, 0, 0], 1, "nothing"), ([2, 2, 2], 1, "moved")])
def test_the_four_answers(d, m, answer):
    r = E.judge([100] * len(d), [100 + x for x in d], m)
    assert r["answer"] == answer
    if answer == "nothing":
        assert abs(r["mean"]) + 3 * r["e"] == pytest.approx(r["most"]) and r["most"] < m


def test_the_false_alarms_and_the_rates_of_the_doc():
    for pairs, f in ((3, 0.0955), (5, 0.0399), (10, 0.0150), (20, 0.0074)):
        assert E.false_alarm(pairs) == pytest.approx(f, abs=1e-4)
    rng, n = np.random.default_rng(1), 4000
    m = 4 / math.sqrt(5)                                                     # m = 4e for a spread of 1 and 5 pairs
    def rate(true, words):
        return np.mean([E.judge(np.zeros(5), true + rng.normal(size=5), m)["answer"] in words for _ in range(n)])
    assert rate(0, ("moved", "little")) == pytest.approx(0.040, abs=0.012)
    assert rate(0, ("nothing",)) == pytest.approx(0.62, abs=0.03)
    assert rate(m, ("moved", "little")) == pytest.approx(0.80, abs=0.03)


def test_what_a_guess_is_worth():
    assert E.guess_word(5, 4, 8) == "allowed" and E.guess_word(9, 4, 8) == "big" and E.guess_word(1, 4, 8) == "small"
    assert E.guess_word(0, 4, 8) == "small" and E.guess_word(-5, 4, 8) == "direction" and E.guess_word(5, -8, -4) == "direction"
    assert E.guess_word(-9, -8, -4) == "big" and E.guess_word(3, -1, 1) == "big"


# ---------------------------------------------------------------- the settings
def test_every_subject_has_its_question():
    s, defaults = app_settings(), launch.default_flat()
    assert set(s["experiment"]["questions"]) == {x["id"] for x in SB.load()}
    for x in SB.load():
        q = s["experiment"]["questions"][x["id"]]
        assert q["outcome"] in KEYS and launch.coerce(q["knob"], q["value"], defaults) != defaults[q["knob"]]
        ks = X.knobs(x, s)
        assert ks[0]["key"] == q["knob"] and len({k["key"] for k in ks}) == len(ks)
    assert all(o["m"] <= o["reach"] for o in s["experiment"]["outcomes"])


# ---------------------------------------------------------------- the routes, on made-up worlds
def settings(**more):
    s = json.loads(json.dumps(app_settings()))
    s["experiment"].update({"years": 10, "n0": 4, "pairs": 3} | more)
    return s


class FakeQueue:
    """Keeps what it is asked, makes nothing."""
    def __init__(self):
        self.asked, self.paused, self.jobs = [], False, []

    def submit(self, body):
        self.asked.append(body)
        self.jobs += [{"seed": s, "years": body["years"], "n0": body["n0"], "set": body["set"], "state": "queued"} for s in body["seeds"]]

    def snapshot(self):
        return self.jobs

    def resume(self):
        self.paused = False


def world(runs, seed, summary, **set_):
    tiny_run(runs / f"{'twin' if set_ else 'base'}_s{seed}", version=V, seed=seed, summary=summary,
             set={"sim.luck": "personal"} | {k.replace("__", "."): v for k, v in set_.items()})


@pytest.fixture
def app(tmp_path):
    a = App(tmp_path, settings=settings(), version=V)
    a._jobs = FakeQueue()
    return a


def call(app, method, path, body=None, status=200):
    try:
        out = app.handle(method, path, json.dumps(body).encode() if body is not None else None)
    except ApiError as e:
        assert e.status == status, e
        return {"error": str(e)}
    assert status == out[0] == 200
    return json.loads(out[2])


ASK = {"subject": "food", "knob": "malthus.N_ref", "value": 2000, "outcome": "pop_mean", "guess": 0.5, "pairs": 3}


def numbers(pop):
    return dict.fromkeys(KEYS, 0.5) | {"pop_mean": pop}


def test_from_the_question_to_the_answer(app, tmp_path):
    d = call(app, "GET", "/api/experiments?subject=food")
    assert d["ready"]["knob"] == "malthus.N_ref" and d["outcomes"][0]["level"] is None and d["asked"] == []
    p = call(app, "POST", "/api/experiments/preview", ASK)
    assert (p["make"], p["reused"]) == (6, 0) and app.jobs.asked == [] and not app.experiments_file.exists()
    d = call(app, "POST", "/api/experiments", ASK)
    assert d["id"] == "X-001" and d["answer"] is None and d["progress"]["done"] == 0 and d["progress"]["busy"] == 6
    kept = X.read(app.experiments_file)[0]
    assert kept["outcome"] == "pop_mean" and kept["m"] == 0.05 and kept["guess"] == 0.5 and kept["looks"] == []
    assert app.jobs.asked == [{"seeds": [1, 2, 3], "years": 10, "n0": 4, "set": {"sim.luck": "personal"}},
                              {"seeds": [1, 2, 3], "years": 10, "n0": 4, "set": {"sim.luck": "personal", "malthus.N_ref": 2000}}]
    app.jobs.jobs = []
    for s in (1, 2, 3):
        world(tmp_path, s, numbers(1000))
    for s in (1, 2):
        world(tmp_path, s, numbers(1400 + 10 * s), malthus__N_ref=2000)
    d = call(app, "GET", "/api/experiments/X-001")                           # one pair is missing: counts, and no number
    assert d["progress"] | {"stopped": 0} == {"pairs": 3, "done": 2, "worlds": 6, "made": 5, "busy": 0, "missing": 1, "stopped": 0}
    assert d["answer"] is None and "14" not in json.dumps({k: v for k, v in d.items() if k != "date"})
    app.jobs.asked.clear()
    call(app, "POST", "/api/experiments/X-001/missing")
    assert [b["seeds"] for b in app.jobs.asked] == [[3]]
    app.jobs.jobs = []
    world(tmp_path, 3, numbers(1430), malthus__N_ref=2000)
    a = call(app, "GET", "/api/experiments/X-001")["answer"]                  # d = 410 420 430: mean 420, e = 10/sqrt(3)
    assert a["word"] == "moved" and "raised the number of people alive by 420 (42 %)" in a["say"] and a["board"]["d"] == [410, 420, 430]
    assert a["board"]["hi"] == pytest.approx(420 + 3 * 10 / math.sqrt(3)) and a["board"]["m"] == 50 and a["board"]["guess"] == 500
    assert "too big" in a["guess"] and a["others"] == [] and a["enter"] is None       # no logs in these made-up worlds
    assert len(X.read(app.experiments_file)[0]["looks"]) == 1
    assert "3 pairs" in call(app, "GET", "/api/experiments?subject=food")["asked"][0]["say"]


def test_the_bases_serve_the_next_question_and_pairs_are_added(app, tmp_path):
    for s in (1, 2, 3):
        world(tmp_path, s, numbers(1000))
        world(tmp_path, s, numbers(1000 + s), malthus__N_ref=2000)
    assert call(app, "POST", "/api/experiments/preview", ASK | {"knob": "malthus.eta", "value": 0.5})["make"] == 3
    a = call(app, "POST", "/api/experiments", ASK)["answer"]                  # every world is there: the answer comes at once
    assert a["word"] == "little" and app.jobs.asked == [] and a["more"] == [8]
    d = call(app, "POST", "/api/experiments/X-001/pairs", {"pairs": 8})
    assert d["answer"] is None and [b["seeds"] for b in app.jobs.asked] == [[4, 5, 6, 7, 8]] * 2
    call(app, "POST", "/api/experiments/X-001/pairs", {"pairs": 9}, 409)      # not before these are read
    for s in range(4, 9):
        world(tmp_path, s, numbers(1000))
        world(tmp_path, s, numbers(1000 + s), malthus__N_ref=2000)
    app.jobs.jobs = []
    a = call(app, "GET", "/api/experiments/X-001")["answer"]
    assert len(a["board"]["d"]) == 8 and "not the first look" in a["note"]
    call(app, "POST", "/api/experiments/X-001/pairs", {"pairs": 8}, 400)


def test_an_answer_outlives_its_runs_and_a_new_model(app, tmp_path):
    import shutil
    for s in (1, 2, 3):
        world(tmp_path, s, numbers(1000))
        world(tmp_path, s, numbers(1000 + s), malthus__N_ref=2000)
    said = call(app, "POST", "/api/experiments", ASK)["answer"]["say"]
    shutil.rmtree(tmp_path / "twin_s1")
    assert call(app, "GET", "/api/experiments/X-001")["answer"]["say"] == said
    app.version = "v-next"
    d = call(app, "GET", "/api/experiments/X-001")
    assert d["answer"]["say"] == said and "v-next" in d["version_note"]
    call(app, "POST", "/api/experiments/X-001/pairs", {"pairs": 8}, 409)
    assert X.read(app.experiments_file)[0]["pairs"] == 3                      # refused: nothing written


def test_other_numbers_are_only_worth_testing(app, tmp_path):
    for s in (1, 2, 3):
        world(tmp_path, s, numbers(1000))
        world(tmp_path, s, numbers(1000) | {"gini_wealth": 0.6 + s / 1000}, malthus__N_ref=2000)
    a = call(app, "POST", "/api/experiments", ASK)["answer"]
    assert a["word"] == "nothing" and a["others"] == ["Gini of wealth: +0.102"]


def test_a_stopped_queue_and_failed_runs(app, tmp_path):
    call(app, "POST", "/api/experiments", ASK)
    app.jobs.paused = True
    assert call(app, "GET", "/api/experiments/X-001")["progress"]["stopped"] is True
    assert call(app, "POST", "/api/experiments/X-001/missing")["progress"]["stopped"] is False
    world(tmp_path, 1, numbers(1000))
    (tmp_path / "base_s1" / "failed.json").write_text("{}")
    assert call(app, "GET", "/api/experiments/X-001")["progress"]["made"] == 0


def test_bad_questions_are_refused(app):
    for bad, status in (({"guess": None}, 400), ({"guess": 7}, 400), ({"guess": "a"}, 400), ({"value": 1000}, 400), ({"value": "x"}, 400),
                        ({"knob": "sim.seed"}, 400), ({"knob": "no.such"}, 400), ({"knob": "love.mode", "value": "random"}, 400), ({"pairs": 2}, 400),
                        ({"pairs": 1000}, 400), ({"pairs": 3.5}, 400), ({"outcome": "lambda2"}, 404), ({"subject": "war"}, 404), ({"value": float("inf")}, 400)):
        assert call(app, "POST", "/api/experiments", ASK | bad, status)["error"], bad
    assert not app.experiments_file.exists() and app.jobs.asked == []
    call(app, "POST", "/api/experiments", {"subject": "food"}, 400)
    call(app, "GET", "/api/experiments?subject=war", status=404)
    call(app, "GET", "/api/experiments/X-009", status=404)
    call(app, "POST", "/api/experiments/X-009/missing", status=404)
    call(app, "POST", "/api/experiments/X-009", {}, 404)


# ---------------------------------------------------------------- the real engine, through the real queue
def test_a_knob_that_no_rule_reads_changes_nothing_at_all(tmp_path):
    from lifesim.sim import VERSION
    app = App(tmp_path, settings=settings(years=2, n0=30), version=VERSION)
    call(app, "POST", "/api/experiments", ASK | {"knob": "family.p_pair", "value": 0.6})
    assert app.jobs.wait(180)
    d = call(app, "GET", "/api/experiments/X-001")
    assert d["progress"]["done"] == 3
    assert d["answer"]["word"] == "nothing" and d["answer"]["board"]["d"] == [0, 0, 0] and "went from" in d["ask"]
