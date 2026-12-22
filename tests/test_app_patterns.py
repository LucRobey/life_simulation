"""M21: the pattern search's room (docs/APP.md 9.14): which worlds, the measuring, the cards in words, the routes."""
import json
import shutil
import time

import numpy as np
import pytest
from app_fixtures import tiny_run, write_table

import patterns as P
from app.panels import patterns as PT
from app.server import ApiError, App
from settings import app_settings


def made_up(path, seed, n=300, years=120, **kw):
    """A world of n whole lives: discipline makes people work and grow rich; nothing else is tied to anything."""
    tiny_run(path, seed=seed, years=years, **kw)
    g = np.random.default_rng(seed)
    birth, D = g.integers(1, years - 61, n), g.normal(size=n)
    col = {c: g.normal(size=n) for c in P.COLUMNS} | {"id": np.arange(2, n + 2), "D": D, "effort_mean": D + g.normal(size=n) / 2, "money_pc": D + g.normal(size=n),
                                                      "K_pc": np.zeros(n), "n_hh": 2.0 + g.random(n), "partner": np.where(g.random(n) < 0.5, 1, -1),
                                                      "mother": np.zeros(n), "father": np.ones(n)}
    age = np.tile(np.arange(61), n)
    rows = {c: np.repeat(v, 61) for c, v in col.items()} | {"age": age, "year": np.repeat(birth, 61) + age}
    rows["money_pc"] = np.where(age >= 25, rows["money_pc"], np.random.default_rng(seed + 99).normal(size=n).repeat(61))
    write_table(path / "yearly.parquet", {c: np.concatenate([[0, 1] if c == "id" else [-1, -1] if c in ("mother", "father") else [1, 1], v]) for c, v in rows.items()})
    return path


@pytest.fixture
def runs(tmp_path):
    for s in (1, 2, 3):
        made_up(tmp_path / f"w_s{s}", s)
    return tmp_path


def ready(app, **query):
    for _ in range(200):
        d = app.patterns([], {"run": "w_s1", **query})
        if d["state"] != "measuring":
            return d
        time.sleep(0.05)
    raise AssertionError("still measuring")


def test_every_fact_has_its_words_and_real_subjects():
    from app import subjects as SB
    facts = app_settings()["patterns"]["facts"]
    assert set(facts) == set(P.FACTS)
    known = {s["id"] for s in SB.listing()["subjects"]}
    assert all(f["subjects"] and set(f["subjects"]) <= known and f["who"] and f["more"] and f["less"] and f["name"] for f in facts.values())
    assert known - {s for f in facts.values() for s in f["subjects"]} == {"ageing"}


def test_too_few_worlds_say_what_is_missing(runs):
    shutil.rmtree(runs / "w_s2")
    shutil.copytree(runs / "w_s1", runs / "again")                            # the same seed is the same world
    d = App(runs, version="v-test").patterns([], {"run": "w_s1"})
    assert d["state"] == "few" and d["need"] == 1 and d["launch"] == {"years": 120, "seeds": [2]} and "2 histories" in d["say"]


def test_a_short_world_needs_three_longer_ones(tmp_path):
    tiny_run(tmp_path / "a", years=10)
    d = App(tmp_path, version="v-test").patterns([], {"run": "a", "subject": "food"})
    assert d["state"] == "few" and d["launch"] == {"years": 100, "seeds": [1, 2, 3]} and "too short" in d["say"]


def test_a_world_without_the_columns_is_left_out(runs):
    tiny_run(runs / "w_s3", seed=3, years=120)
    assert ready(App(runs, version="v-test"))["state"] == "few"


def test_measured_once_then_the_logs_are_not_read(runs):
    app = App(runs, version="v-test")
    first = app.patterns([], {"run": "w_s1"})
    assert first["state"] == "measuring" and first["total"] == 3
    a = ready(app)
    for s in (1, 2, 3):
        (runs / f"w_s{s}" / "yearly.parquet").unlink()                         # a room that read them would fail or change
    t = time.perf_counter()
    b = ready(App(runs, version="v-test"))
    assert a == b and b["state"] == "ready" and time.perf_counter() - t < 2


def test_the_cards_of_a_made_up_world(runs):
    app = App(runs, version="v-test")
    d = ready(app, subject="money")
    front = d["cards"][0]
    assert front["say"] == "More disciplined people end up richer." and front["label"] == "emerged" and front["r"][0] > 0.5 and not front["rules"]
    under = front["under"][0]                                                  # effort and wealth meet only through discipline
    assert under["say"] == "People who work harder end up richer." and under["by"]["q"] == "D" and abs(under["by"]["left"]) < 0.1
    assert "all but disappears" in under["by"]["say"] and under["label"] == "tug" and "\"Wage\"" in under["why"]
    assert under["test"]["subject"] == "money"
    assert {g["answer"] for g in d["guesses"]} == {"up", "none"} and len({(g["x"], g["y"]) for g in d["guesses"]}) == len(d["guesses"])
    none = next(g for g in d["guesses"] if g["answer"] == "none")
    assert max(map(abs, none["r"])) < d["weakest"]
    work = ready(app, subject="work")
    assert [c["say"] for c in work["written"]] == ["More disciplined people work harder."]
    assert "no fact about ageing" in ready(app, subject="ageing")["nothing"]
    assert "Nothing emerged around school" in ready(app, subject="school")["nothing"]


def test_the_lines_and_the_switch(runs):
    app = App(runs, version="v-test")
    with pytest.raises(ApiError) as e:
        app.patterns(["board"], {"run": "w_s1", "x": "effort", "y": "wealth"})
    assert e.value.status == 409
    ready(app)
    up = app.patterns(["board"], {"run": "w_s1", "x": "effort", "y": "wealth"})
    flat = app.patterns(["board"], {"run": "w_s1", "x": "effort", "y": "wealth", "q": "D"})
    assert [k["seed"] for k in up["lines"]] == [1, 2, 3] and all(len(k["y"]) == 5 and k["y"][4] - k["y"][0] > 30 for k in up["lines"])
    assert all(abs(k["r"]) < 0.15 for k in flat["lines"]) and flat["title"] == "Wealth, among people alike in discipline"
    for bad in ({"x": "effort", "y": "nothing"}, {"x": "effort", "y": "effort"}, {"x": "effort", "y": "wealth", "q": "wealth"}, {}):
        with pytest.raises(ApiError) as e:
            app.patterns(["board"], {"run": "w_s1", **bad})
        assert e.value.status == 404
    with pytest.raises(ApiError):
        app.patterns([], {"run": "w_s1", "subject": "football"})


def test_the_digest_measures_and_the_ages_are_part_of_it(runs):
    import digest
    s = app_settings()
    assert not digest.has_lives(runs / "w_s1", s) and digest.write_lives(runs / "w_s1", s) and digest.has_lives(runs / "w_s1", s)
    other = json.loads(json.dumps(s))
    other["patterns"]["adult_ages"] = [30, 60]
    assert not digest.has_lives(runs / "w_s1", other)                          # other ages: measured again


def test_words():
    rules = [{"id": "a", "title": "A", "signs": [1]}, {"id": "b", "title": "B", "signs": [-1]}, {"id": "c", "title": "C", "signs": [1]}]
    assert PT.why("tug", rules).startswith('Rules pull both ways: up through "A" and "C", down through "B".')
    assert PT.why("against", rules[:1]).startswith('"A" pushes the other way') and PT.why("written", rules) == 'Written in "A", "B" and "C".'
    assert PT.signed(-0.004) == "0.00" and PT.signed(-0.156) == "−0.16" and PT.signed(0.3) == "+0.30"


def test_folding_needs_a_card_with_the_explaining_fact():
    def c(x, y, mean, q=None):
        return {"x": x, "y": y, "mean": mean, "by": q and {"q": q}, "under": []}
    a, b, lone = c("D", "wealth", 0.2), c("effort", "wealth", 0.3, "D"), c("siblings", "happiness", -0.4, "D")
    out = PT.fold([lone, b, a])
    assert out == [lone, a] and a["under"] == [b]
