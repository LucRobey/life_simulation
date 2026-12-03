"""M6: the rest of The rules: the rooms of wage, skill, hunger, spending, gifts call the model's own
functions; the mobility room reads the digest; the meadow lists the run's mechanisms."""
import json

import numpy as np
import pytest

from app_fixtures import ROOT, tiny_run  # noqa: I001 (puts analysis/ and src/ on the path first)
from app import notions as N
from app import rules
from app.server import ApiError, App
from lifesim.config import load
from lifesim.state import GI
from lifesim.systems import labor, lifecycle, needs, spending

CFG = load(ROOT / "config" / "default.yaml")
REAL = ROOT / "runs" / "fstable_s7"


def board(nid, values=None, view=None):
    return N.curve(N.BY_ID[nid], view, values or {})


def ys(b, k=0):
    return np.array(b["series"][k]["y"], dtype=float)


def test_wage_room_is_the_wage_function():
    b = board("wage", {"e": 0.6, "E": 1, "economy.kappa_S": 2.0})
    S = np.linspace(0, 1, 101)
    cfg = N.cfg_with({"economy.kappa_S": 2.0})
    assert np.allclose(ys(b), labor.wage(cfg, S, 1, 0.6))
    assert [s["label"] for s in b["series"]] == ["secondary", "no diploma", "higher"]
    assert np.allclose(ys(b, 2), labor.wage(cfg, S, 2, 0.6))


def test_skill_room_is_a_career_and_settles_at_s_star():
    b = board("skill", {"e": 0.8, "I": 0.6, "S0": 0.1})
    assert b["x"][0] == 18 and b["x"][-1] == CFG.life.R
    S = 0.1
    for _ in range(365):
        S = min(1.0, max(0.0, S + labor.skill_rate(CFG, S, 0.8, 0.6) / 365.0))
    assert ys(b)[1] == pytest.approx(S)
    star = float(labor.skill_star(CFG, 0.8, 0.6))
    assert b["lines"][0]["y"] == pytest.approx(star) and ys(b)[-1] == pytest.approx(star, abs=1e-3)
    assert not board("skill", {"skill.alpha": 0.5})["lines"]          # S* only holds when alpha = 0


def test_hunger_room_is_the_hunger_steps():
    b = board("hunger", {"phi": 0.7, "h0": 0.2})
    h = [0.2]
    for _ in range(60):
        h.append(float(needs.hunger_fed(CFG, needs.hunger_rise(CFG, np.array([h[-1]])), np.array([0.7]))[0]))
    assert np.allclose(ys(b), h)
    assert {round(x["y"], 6) for x in b["lines"]} == {1.0, CFG.needs.h_starve}
    assert ys(b)[-1] > CFG.needs.h_starve                               # 70 % of one's need: starving within 60 days
    assert ys(board("hunger", {"phi": 1.0}))[-1] == 0                  # fed in full: never hungry after eating


def test_spending_room_is_one_household_and_engel_holds():
    v = {"n": 3, "K": 600, "a": 200, "p_food": 1.0, "P": 0.5}
    eng, lam = board("spending", v, "engel"), board("spending", v, "lambda")
    assert eng["stack"] and lam["ylog"]
    M = np.array(eng["x"])
    mem = {"traits": N.traits(3), "genome": np.zeros((3, len(GI))), "adult": np.arange(3) < 2, "h": np.full(3, CFG.needs.r_h)}
    one = [spending.one_household(CFG, m, mem, 600, 200, 1.0) for m in M]
    assert np.allclose(ys(lam), [d["lam"] for d in one])
    food, comfort, kept = ys(eng, 0), ys(eng, 1), ys(eng, 2)
    assert np.allclose(food, [d["food"] / m for d, m in zip(one, M)])
    assert np.allclose(food + comfort + kept, 1)
    assert (np.diff(ys(lam)) <= 1e-9).all() and ys(lam)[0] > 10 * ys(lam)[-1]   # money is worth less to the rich
    assert (np.diff(food) <= 1e-9).all() and food[0] == pytest.approx(1) and food[-1] < 0.05    # Engel's law


def test_gift_room_is_leaving_gift_and_saving_grows_with_age():
    b = board("gifts", {"M": 80, "K": 2000, "n": 4}, "gift")
    a = np.linspace(0, 1, 101)
    money, goods = lifecycle.leaving_gift(a, 80, 2000, 4)
    assert np.allclose(ys(b, 0), goods) and np.allclose(ys(b, 1), money)
    s = board("gifts", {"alpha": 0.8, "lam": 0.1}, "saving")
    kept, selfish = ys(s, 0), ys(s, 1)
    assert kept[-1] > kept[0] and (kept >= selfish - 1e-9).all()         # old altruistic parents keep more
    assert np.allclose(selfish, selfish[0])                             # without altruism age does not matter


@pytest.fixture
def app(tmp_path):
    tiny_run(tmp_path / "runs" / "a_s1", years=3)
    a = App(tmp_path / "runs")
    a.quiet = True
    return a


def get(app, path):
    status, ctype, body = app.handle("GET", path)
    assert status == 200 and ctype == "application/json"
    return json.loads(body)


def test_every_hut_is_built_and_the_board_lists_the_mechanisms(app):
    sc = get(app, "/api/scene/rules")
    huts = [o for o in sc["objects"] if o["kind"] == "hut"]
    assert len(huts) == 17 and all(h["built"] for h in huts)
    assert sc["status"] == "17 rules · 17 curves"
    board_ = next(o for o in sc["objects"] if o["id"] == "board")
    mech = next(t for t in board_["sheet"]["tables"] if t["title"] == "Mechanisms in this run")
    rows = dict(mech["rows"])
    assert rows["Education bought by the parents (A14)"] == "yes" and len(rows) == 7
    assert "every parameter" in board_["sheet"]["note"]


def test_an_old_run_says_which_mechanisms_it_lacks(tmp_path):
    run = tiny_run(tmp_path / "old_s1", years=2)
    import yaml
    cfg = yaml.safe_load((run / "config.yaml").read_text(encoding="utf-8"))
    del cfg["education"], cfg["altruism"]
    (run / "config.yaml").write_text(yaml.safe_dump(cfg), encoding="utf-8")
    rows, note = rules.mechanisms(run)
    assert dict(rows)["Education bought by the parents (A14)"] == "no"
    assert "older version" in note and "14 of today" in note and "altruism.enabled" in note


def test_the_mobility_room_reads_the_digest_or_asks_for_it(app):
    r = get(app, "/api/rules/mobility")
    assert r["board"] == "matrix" and r["views"] == [] and not r["later"]
    with pytest.raises(ApiError) as e:
        app.handle("GET", "/api/rules/mobility/matrix")
    assert e.value.status == 409 and "compute the digest again" in str(e.value)
    import digest
    digest.write(app.runs_dir / "a_s1")
    m = get(app, "/api/rules/mobility/matrix")
    assert m["all"]["too_few"] and "parents' fifth" in m["rows"] and "35–45" in m["cols"]
    with pytest.raises(ApiError) as e:
        app.handle("GET", "/api/rules/wage/matrix")
    assert e.value.status == 404


@pytest.mark.skipif(not (REAL / "yearly.parquet").exists(), reason="the real run fstable_s7 is not here")
def test_a_real_household_on_the_spending_board():
    p = rules.rule_person("spending", REAL, 150, 0)
    assert p["view"] == "engel" and p["states"]["n"] >= 1 and p["x"] >= 0
    g = rules.rule_person("gifts", REAL, 150, 0)
    assert 0 < g["states"]["alpha"] < 1 and g["x"] == g["states"]["alpha"]


def test_the_report_model_page_retired_what_the_rules_show(tmp_path):
    from pages import model_page
    html = model_page.render(str(tiny_run(tmp_path / "a_s1", years=3)))
    assert "Qui influence quoi" not in html and "Les équations" not in html
    assert "<table class=\"data\"><tr><th>Mécanisme" not in html                 # now on the meadow's board
    assert "La situation de départ" in html and "Les choix de départ" in html
    assert not hasattr(model_page, "DIAGRAM")
