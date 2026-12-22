"""M18: the nine subjects and the food lesson (docs/APP.md 9.12, docs/MODEL.md C9)."""
import json
import math

import numpy as np
import pytest

from app_fixtures import DEFAULT_CFG, tiny_run, write_table  # noqa: I001 (puts analysis/ and src/ on the path first)
from app import lessons as LS
from app import notions as N
from app import subjects as SB
from app.server import ApiError, App
from lifesim.systems import labor, market, needs


@pytest.fixture
def app(tmp_path):
    import digest
    run = tiny_run(tmp_path / "runs" / "a_s1", years=6)
    digest.write(tmp_path / "runs" / "a_s1")
    a = App(tmp_path / "runs", version="v-test")
    a.quiet = True
    assert run is not None
    return a


def get(app, path):
    status, _, body = app.handle("GET", path)
    assert status == 200
    return json.loads(body)


def refused(app, path, status):
    with pytest.raises(ApiError) as e:
        app.handle("GET", path)
    assert e.value.status == status
    return str(e.value)


# ------------------------------------------------------------------ the subjects
def test_every_rule_belongs_to_exactly_one_subject():
    subjects = SB.load()
    assert len(subjects) == 9 and len({s["id"] for s in subjects}) == 9
    rules = [r for s in subjects for r in s["rules"]]
    assert sorted(rules) == sorted(N.BY_ID)
    for s in subjects:
        assert s["topic"] in N.TOPICS and s["question"].endswith("?")


def test_every_named_series_exists():
    from app.panels import years
    known = set(years.series_ids(list(N.COLUMNS)))
    for s in SB.load():
        assert set(s["series"]) <= known, s["id"]


def test_the_subject_routes(app):
    listed = get(app, "/api/subjects")["subjects"]
    assert [s["id"] for s in listed if s["lesson"]] == list(LS.LESSONS)
    food = get(app, "/api/subjects/food?run=a_s1")
    assert [r["id"] for r in food["rules"]] == ["hunger", "food_price"]
    assert "p_food" in [x["id"] for x in food["series"]]
    refused(app, "/api/subjects/weather", 404)
    assert "not written yet" in refused(app, "/api/lessons/love?run=a_s1", 404)


# ------------------------------------------------------------------ the maths of the food lesson (C9.1)
def test_the_starving_day_is_the_model_s_own(app):
    """d* against the needs system itself, day after day."""
    cfg = N.cfg_with()
    for phi in np.linspace(0, 0.98, 99):
        h, day = np.zeros(1), 0
        while h[0] < cfg.needs.h_starve - 1e-9:
            h = needs.hunger_fed(cfg, needs.hunger_rise(cfg, h), np.array([phi]))
            day += 1
        assert LS.starve_day(cfg, phi) == day, phi
    assert (LS.starve_day(cfg, 0.8), LS.starve_day(cfg, 0.9)) == (18, 36)      # the numbers of MODEL.md
    assert LS.starve_day(cfg, 1.0) is None


@pytest.mark.parametrize("eta", [0.5, 1.0, 2.0])
@pytest.mark.parametrize("kids", [0, 3, 6])
def test_the_full_land_is_where_the_model_s_price_meets_the_wages(eta, kids):
    cfg = N.cfg_with({"malthus.eta": eta})
    W = LS.family_wage(cfg, 0.7, 0.7)
    star = LS.full_land(cfg, W, 2 + kids)
    assert (2 + kids) * market.food_price(cfg, math.floor(star)) <= W + 1e-9
    assert (2 + kids) * market.food_price(cfg, math.floor(star) + 1) > W


def test_the_numbers_of_the_spec():
    cfg = N.cfg_with()
    assert float(labor.wage(cfg, 0.7, 0, 0.7)) == pytest.approx(2.89)
    W = LS.family_wage(cfg, 0.7, 0.7)
    assert round(LS.full_land(cfg, W, 5)) == 1156 and round(LS.full_land(cfg, W, 2)) == 2890
    assert LS.full_land(N.cfg_with({"malthus.eta": 0.0}), W, 5) is None


def test_the_derivations_are_read_from_the_spec(app):
    d = get(app, "/api/lessons/food?run=a_s1")["derivations"]
    assert [len(x["lines"]) for x in d] == [6, 6]
    assert all(x["say"] and x["tex"] and "`" not in x["tex"] for y in d for x in y["lines"])
    assert "h_{starve}" in d[0]["lines"][-1]["tex"] and "N^*" in d[1]["lines"][-1]["tex"]


# ------------------------------------------------------------------ the routes
def test_a_lesson_holds_its_steps_and_not_the_answers(app):
    d = get(app, "/api/lessons/food?run=a_s1")
    assert len(d["tries"]) == len(d["derivations"]) == 2
    assert all(s["tex"] and s["words"] and s["say"] for part in d["build"] for s in part["steps"])
    assert "answer" not in json.dumps(d["tries"])
    assert d["change"]["key"] == "malthus.N_ref" and d["change"]["value"] == 2 * DEFAULT_CFG["malthus"]["N_ref"]


def test_the_answer_needs_a_guess(app):
    for q in ("", "&guess=", "&guess=nan", "&guess=lots", "&guess=-3", "&guess=1e9", "&guess=20&phi=inf"):
        refused(app, f"/api/lessons/food/try/0?run=a_s1{q}", 400)
    refused(app, "/api/lessons/food/try/2?run=a_s1&guess=20", 404)
    d = get(app, "/api/lessons/food/try/0?run=a_s1&guess=40")
    assert d["answer"] == 18 and {x.get("x") for x in d["board"]["lines"]} >= {40, 18}
    d = get(app, "/api/lessons/food/try/0?run=a_s1&guess=40&phi=1")
    assert d["answer"] is None and max(d["board"]["series"][0]["y"]) == 0
    assert get(app, "/api/lessons/food/try/1?run=a_s1&guess=900")["answer"] == 1156
    two = get(app, "/api/lessons/food/try/1?run=a_s1&guess=900&kids=0")
    assert two["answer"] == 2890 and two["board"]["x"][-1] >= 2890


def test_close_lines_share_one_label():
    lines = LS.with_guess(20, 18, 60)
    assert [x["x"] for x in lines] == [18, 20] and sum(bool(x["label"]) for x in lines) == 1


# ------------------------------------------------------------------ the check in the world, on homes made by hand
def homes_run(path, homes, years=4, price=2.0):
    """homes = {hh: [(members, income per member and day in days of food, hunger) or None, one per year]}"""
    import digest
    tiny_run(path, years=years)
    rows = {k: [] for k in ("year", "id", "hh", "n_hh", "hh_income_year", "hunger_mean")}
    for hh, life in homes.items():
        for y, at in enumerate(life):
            if at is None:
                continue
            n, rho, hunger = at
            for j in range(n):
                for k, v in (("year", y), ("id", hh * 10 + j), ("hh", hh), ("n_hh", n),
                             ("hh_income_year", rho * 365 * n * price), ("hunger_mean", hunger if j == 0 else 0.0)):
                    rows[k].append(v)
    yr = np.arange(years, dtype=float)
    (path / "digest").mkdir(exist_ok=True)
    write_table(path / "digest" / "yearly_totals.parquet", {"year": yr, "pop": np.full(years, 9.0), "p_food": np.full(years, price)})
    write_table(path / "yearly.parquet", rows)
    assert digest.read_totals(path)["p_food"][0] == price
    return path


SET = {"bins": [0.5, 1.0, 1.5, 2.0], "min_homes": 2}


def test_only_whole_years_of_unchanged_homes_count(tmp_path):
    run = homes_run(tmp_path / "a", {1: [(2, 1.2, 0.0)] * 4,                               # always there: years 1, 2, 3
                                     2: [None, (3, 0.4, 0.5), (3, 0.8, 0.5), None],          # new in year 1: only year 2
                                     3: [(1, 1.8, 0.0), (2, 1.8, 0.0), (2, 1.8, 0.1), (3, 1.8, 0.0)]})   # grows: only year 2
    h = LS.food_homes(run)
    got = sorted(zip(h["year"].tolist(), h["n"].tolist(), np.round(h["rho"], 6).tolist(), h["hungry"].tolist()))
    assert got == [(1, 2, 1.2, False), (2, 2, 1.2, False), (2, 2, 1.8, True), (2, 3, 0.8, True), (3, 2, 1.2, False)]


def test_the_check_counts_hungry_homes_by_what_they_can_buy(tmp_path):
    poor, fine = [(2, 0.8, 0.5)] * 3, [(2, 1.2, 0.0)] * 3
    a = homes_run(tmp_path / "a", {1: poor, 2: [(2, 0.8, 0.0)] * 3, 3: fine, 4: fine}, years=3)
    b = homes_run(tmp_path / "b", {1: poor, 2: poor, 3: fine, 4: [(2, 1.7, 0.0)] * 2}, years=3)
    d = LS.food_check(None, [(1, a), (2, b)], SET, burn=0)
    s = d["board"]["series"][0]
    assert d["n"] == [8, 6, 1]
    assert s["y"] == [0.75, 0.0, None]                       # 6 of 8 hungry; nobody; one home is too few
    assert (s["lo"][0], s["hi"][0]) == (0.5, 1.0)            # the two seeds apart
    assert "75 % had someone hungry" in d["say"]
    assert LS.food_check(None, [(1, a)], SET, burn=2)["n"] == [2, 2, 0]


def test_a_run_without_what_the_check_needs_says_so(app, tmp_path):
    assert "income" in refused(app, "/api/lessons/food/check?run=a_s1", 409)
    (tmp_path / "runs" / "a_s1" / "yearly.parquet").unlink()
    assert "deleted" in refused(app, "/api/lessons/food/check?run=a_s1", 409)
