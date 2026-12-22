"""M18: the nine subjects and their lessons (docs/APP.md 9.12, docs/MODEL.md C9)."""
import json
import math

import numpy as np
import pytest

from app_fixtures import DEFAULT_CFG, tiny_run, write_table  # noqa: I001 (puts analysis/ and src/ on the path first)
from app import lessons as LS
from app.lessons import ageing, children, food, genes, happiness, kit, love, money, school, work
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
    one = get(app, "/api/subjects/food?run=a_s1")
    assert [r["id"] for r in one["rules"]] == ["hunger", "food_price"]
    assert "p_food" in [x["id"] for x in one["series"]]
    refused(app, "/api/subjects/weather", 404)
    assert all(s["lesson"] for s in listed)
    refused(app, "/api/lessons/weather?run=a_s1", 404)


def test_a_subject_without_a_lesson_says_so(app, monkeypatch):
    monkeypatch.delitem(LS.LESSONS, "love")
    assert not next(s for s in get(app, "/api/subjects")["subjects"] if s["id"] == "love")["lesson"]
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
        assert food.starve_day(cfg, phi) == day, phi
    assert (food.starve_day(cfg, 0.8), food.starve_day(cfg, 0.9)) == (18, 36)      # the numbers of MODEL.md
    assert food.starve_day(cfg, 1.0) is None


@pytest.mark.parametrize("eta", [0.5, 1.0, 2.0])
@pytest.mark.parametrize("kids", [0, 3, 6])
def test_the_full_land_is_where_the_model_s_price_meets_the_wages(eta, kids):
    cfg = N.cfg_with({"malthus.eta": eta})
    W = food.family_wage(cfg, 0.7, 0.7)
    star = food.full_land(cfg, W, 2 + kids)
    assert (2 + kids) * market.food_price(cfg, math.floor(star)) <= W + 1e-9
    assert (2 + kids) * market.food_price(cfg, math.floor(star) + 1) > W


def test_the_numbers_of_the_spec():
    cfg = N.cfg_with()
    assert float(labor.wage(cfg, 0.7, 0, 0.7)) == pytest.approx(2.89)
    W = food.family_wage(cfg, 0.7, 0.7)
    assert round(food.full_land(cfg, W, 5)) == 1156 and round(food.full_land(cfg, W, 2)) == 2890
    assert food.full_land(N.cfg_with({"malthus.eta": 0.0}), W, 5) is None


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
    lines = kit.with_guess(20, 18, 60)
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
    h = kit.homes(run)
    got = sorted(zip(h["year"].tolist(), h["n"].tolist(), np.round(h["rho"], 6).tolist(), h["hungry"].tolist()))
    assert got == [(1, 2, 1.2, False), (2, 2, 1.2, False), (2, 2, 1.8, True), (2, 3, 0.8, True), (3, 2, 1.2, False)]


def test_the_check_counts_hungry_homes_by_what_they_can_buy(tmp_path):
    poor, fine = [(2, 0.8, 0.5)] * 3, [(2, 1.2, 0.0)] * 3
    a = homes_run(tmp_path / "a", {1: poor, 2: [(2, 0.8, 0.0)] * 3, 3: fine, 4: fine}, years=3)
    b = homes_run(tmp_path / "b", {1: poor, 2: poor, 3: fine, 4: [(2, 1.7, 0.0)] * 2}, years=3)
    d = food.food_check(None, [(1, a), (2, b)], SET, burn=0)
    s = d["board"]["series"][0]
    assert d["n"] == [8, 6, 1]
    assert s["y"] == [0.75, 0.0, None]                       # 6 of 8 hungry; nobody; one home is too few
    assert (s["lo"][0], s["hi"][0]) == (0.5, 1.0)            # the two seeds apart
    assert "75 % had someone hungry" in d["say"]
    assert food.food_check(None, [(1, a)], SET, burn=2)["n"] == [2, 2, 0]


def test_a_run_without_what_the_check_needs_says_so(app, tmp_path):
    assert "income" in refused(app, "/api/lessons/food/check?run=a_s1", 409)
    (tmp_path / "runs" / "a_s1" / "yearly.parquet").unlink()
    assert "deleted" in refused(app, "/api/lessons/food/check?run=a_s1", 409)


# ------------------------------------------------------------------ every lesson has the same shape
@pytest.mark.parametrize("subject", list(LS.LESSONS))
def test_every_lesson_holds_its_steps_and_answers_only_a_guess(app, subject):
    d = get(app, f"/api/lessons/{subject}?run=a_s1")
    assert d["look"]["say"] and len(d["tries"]) == len(d["derivations"]) == 2
    assert all(x["say"] and x["tex"] for y in d["derivations"] for x in y["lines"])
    rules = {s["id"]: s["rules"] for s in SB.load()}[subject]
    for part in d["build"]:
        assert part["rule"] in rules and all(s["tex"].count("t=new") and s["words"] and s["say"] for s in part["steps"])
    assert "answer" not in json.dumps(d["tries"])
    for k, q in enumerate(d["tries"]):
        refused(app, f"/api/lessons/{subject}/try/{k}?run=a_s1", 400)
        for s in q["sliders"]:                                                # both ends of every slider give a board
            assert s["lo"] <= s["value"] <= s["hi"]
            for v in (s["lo"], s["hi"]):
                a = get(app, f"/api/lessons/{subject}/try/{k}?run=a_s1&guess={q['guess']['value']}&{s['key']}={v}")
                assert a["say"] and a["board"]["x"], (subject, k, s["key"], v)
    refused(app, f"/api/lessons/{subject}/check?run=a_s1", 409)               # this small run lacks what each check needs, and says so
    key = d["change"]["key"]
    assert d["change"]["value"] == pytest.approx(N.config_value(N.cfg_with(), key) * app.settings["lesson"][subject]["change"]["times"])


def ask(app, subject, k, **values):
    return get(app, f"/api/lessons/{subject}/try/{k}?run=a_s1&" + "&".join(f"{a}={b}" for a, b in ({"guess": 1} | values).items()))["answer"]


def test_the_answers_are_the_numbers_of_the_spec(app):
    """The numbers written in MODEL.md C9.2 to C9.9, asked as the page asks them."""
    said = {("money", 0): 4.44, ("money", 1): 6, ("work", 0): 70, ("work", 1): 73, ("school", 0): 4.62, ("school", 1): 39.07,
            ("love", 0): 76.27, ("love", 1): 239.3, ("children", 0): 11.83, ("children", 1): 2, ("happiness", 0): 139,
            ("happiness", 1): 34.0, ("ageing", 0): 8.15, ("ageing", 1): 75.06, ("genes", 0): 12.5, ("genes", 1): 0.183}
    for (subject, k), v in said.items():
        assert ask(app, subject, k) == pytest.approx(v, rel=0.003), (subject, k)
    assert [ask(app, "work", 1, lam=v) for v in (0.03, 0.05, 0.2)] == pytest.approx([0, 59, 92], abs=0.5)
    assert [ask(app, "children", 1, lam=v) for v in (0.02, 0.1)] == [3, 1]


# ------------------------------------------------------------------ each result against the model's own functions
def test_a_coin_s_worth_is_the_slope_of_the_model_s_security():
    from lifesim.systems import spending
    from lifesim.systems.weights import security_satisfaction
    cfg = N.cfg_with()
    ln = lambda m: np.log(security_satisfaction(cfg, np.asarray(m, float), 1.0))  # noqa: E731
    slope = lambda m: (ln(m + 1e-4) - ln(m)) / 1e-4                               # noqa: E731
    for days in (0.0, 5.0, 30.0, 60.0):
        assert money.times_less(cfg, days) == pytest.approx(slope(0.0) / slope(days), rel=1e-4)
    # and the solver keeps exactly these savings when a coin's worth falls by that factor (A5)
    C = spending._prep(np.ones(1), np.zeros(1), np.zeros(1), np.full(1, .4), np.full(1, .2), np.full(1, .2), np.full(1, .9998), cfg, 1.0)
    first = C["keep_c"] / (1 / (1 - cfg.needs.s_floor) - 1)                        # λ at which the first coin is kept
    kept = spending._alloc(first / money.times_less(cfg, 30.0), C, np.zeros(1), np.zeros(1, np.int64))[2]
    assert kept[0] == pytest.approx(30.0)


@pytest.mark.parametrize("n,price", [(1, 1.0), (3, 1.0), (4, 1.7)])
def test_the_food_share_is_n_p_over_m(n, price):
    cfg = N.cfg_with()
    for M in (0.5, 2, 5, 20, 100, 400):
        assert money.food_share(cfg, M, n, price) == pytest.approx(min(1, n * price / M), abs=2e-3)


def test_the_best_effort_is_the_model_s_own_choice():
    cfg = N.cfg_with()
    tr, grid = N.traits(1), np.linspace(0, 1, int(cfg.effort.n_levels))
    for lam in (0.03, 0.05, 0.07, 0.1, 0.3):
        b = work.balance(cfg, lam, 0.7, 35, 0.5)
        U = labor.effort_utilities(cfg, np.array([lam]), np.array([0.7]), tr, np.array([35.0]), grid)[0]
        assert abs(b["best"] - grid[np.argmax(U)]) <= 0.1
        k = int(round(b["best"] * 500))
        if 0 < k < 480:
            assert b["gain"][k] == pytest.approx(b["cost"][k], rel=0.02)       # the last bit brings what it costs
    best = [work.balance(cfg, lam, 0.7, 35, 0.5)["best"] for lam in (0.04, 0.06, 0.1, 0.2)]
    assert best == sorted(best) and best[0] < best[-1]                         # a dearer coin, more effort


def test_skill_ends_where_the_formula_says_wherever_it_starts():
    cfg = N.cfg_with()
    for e, I in ((0.2, 0.9), (0.7, 0.5), (0.95, 0.1)):
        star = float(labor.skill_star(cfg, e, I))
        assert float(labor.skill_rate(cfg, star, e, I)) == pytest.approx(0, abs=1e-12)
        assert [N.skill_path(cfg, e, I, s0)[1][-1] for s0 in (0.0, 1.0)] == pytest.approx([star, star], abs=0.01)


def test_the_poorest_parents_who_lean_to_school_and_the_chance_to_finish():
    from lifesim.systems import education
    cfg = N.cfg_with()
    for alpha, P in ((0.5, 0.5), (0.2, 0.9), (1.0, 0.0)):
        g = school.patience(cfg, P)
        r = school.breakeven(cfg, alpha, g)
        assert float(education.enrol_utility(cfg, 1, r * 0.07, 0.07, alpha, g)) == pytest.approx(0, abs=1e-12)
        assert float(education.enrol_utility(cfg, 1, 0.99 * r * 0.07, 0.07, alpha, g)) > 0


def test_an_evening_is_the_love_market_s_own_choice():
    """Five meetings with genes at zero, through pairing.choose_with: two yeses at least once, 76 times in 100."""
    from lifesim.state import GENES, TRAITS
    from lifesim.systems import pairing
    rng, tries, n = np.random.default_rng(3), 4000, 5
    genome, tr = np.zeros((n + 1, len(GENES))), np.full((n + 1, len(TRAITS)), 0.5)
    hits = sum(pairing.choose_with((rng.normal(size=n), rng.normal(size=n)), 0, np.arange(1, n + 1), genome, np.full(n + 1, 30.0), tr,
                                   np.zeros((n + 1, 4)), 0.0, 1.0) >= 0 for _ in range(tries))
    assert hits / tries == pytest.approx(love.evening(0.5, 5), abs=0.025)


def test_the_wait_counts_being_found_as_well_as_searching():
    """2,000 women and 2,000 men, each searching with chance p/365 a day: the mean wait is 1 / (2 p s)."""
    rng, p, s, size = np.random.default_rng(5), 1.0, float(love.evening(0.5, 5)), 2000
    alone, waited, day = size, [], 0
    while alone:
        day += 1
        found = min(alone, rng.binomial(2 * alone, p * s / 365))               # both sides search; each success takes one of each
        waited += [day] * found
        alone -= found
    assert np.mean(waited) == pytest.approx(365 / love.rate(p, 0.5, 5), rel=0.07)


def test_the_years_ahead_and_the_last_child():
    from lifesim.systems import births
    cfg, st = N.cfg_with(), {"ages": [28, 30], "skill": 0.6}
    assert float(births.annuity(0.9475, 18)) == pytest.approx(sum(0.9475 ** k for k in range(18)))
    joy, cost = children.next_child(cfg, st, 0.05, 0.5, 1.2)
    for n in range(4):
        two = lambda v: np.full((2, 1), float(v))  # noqa: E731
        dU = births.birth_utility(cfg, np.array([0.05]), 1.2, two(n), two(0.5), np.stack([N.traits(1)] * 2), two(0.6),
                                  np.array([[28.0], [30.0]]), two(cfg.care.c0 * n / 2))
        assert joy[n] - cost[n] == pytest.approx(float(dU[0]))
    assert (np.diff(joy) < 0).all()


def test_getting_used_to_it_is_the_aspiration_system_s_own_path():
    from types import SimpleNamespace as NS
    from lifesim.systems import aspiration
    cfg = N.cfg_with()
    for A in (0.0, 0.5, 1.0):
        hh = NS(n=1, K=np.array([800.0]), a=np.array([400.0]))
        w = NS(cfg=cfg, alive=np.array([0]), st=NS(p=NS(hh=np.array([0]), traits=N.traits(1, A=A)), hh=hh, alive_households=lambda: np.array([0])))
        day = 0
        while hh.a[0] < 600:
            aspiration.run(w)
            day += 1
        assert happiness.half_used(cfg, A) == day
    H, plain = happiness.felt(cfg, 0.1, 0.8)
    eps, om = cfg.needs.eps, 1 / 2.3
    assert H == pytest.approx(100 * (0.8 + eps) ** (1 - om) * (0.1 + eps) ** om) and plain == pytest.approx(49.57, abs=0.01)


def test_the_risk_doubles_and_half_are_gone():
    from app.theory import survival
    cfg = N.cfg_with()
    d = ageing.doubling(cfg)
    for age in (0, 30, 80):
        assert ageing.risk(cfg, age + d) / ageing.risk(cfg, age) == pytest.approx(2)
    assert survival(cfg, [ageing.median_life(cfg)])[0] == pytest.approx(0.5)


def test_luck_loses_genes_and_moves_averages_as_inherit_does():
    from lifesim import genetics
    cfg, rng = N.cfg_with({"genetics.mu": 0.0}), np.random.default_rng(11)
    kids = genetics.inherit(rng, cfg, np.ones((60000, 1)), np.zeros((60000, 1)))[:, 0].reshape(-1, 3)
    assert np.mean(kids.sum(axis=1) == 0) == pytest.approx(genes.lost(3), abs=0.01)
    moved = []                                                                  # 10 generations of 300 parents, 400 idle genes at once
    z = rng.normal(size=(300, 400))
    start = z.mean(axis=0)
    for _ in range(10):
        z = genetics.inherit(rng, cfg, *(np.take_along_axis(z, rng.integers(0, 300, z.shape), 0) for _ in range(2)))
    moved = z.mean(axis=0) - start
    assert np.sqrt(np.mean(moved ** 2)) == pytest.approx(genes.wander(10, 300), rel=0.12)


# ------------------------------------------------------------------ each check on a small world made by hand
def table(path, rows):
    """A yearly table from a list of dicts (missing columns: 0)."""
    path.mkdir(parents=True, exist_ok=True)
    cols = sorted({k for r in rows for k in r})
    write_table(path / "yearly.parquet", {c: np.array([r.get(c, 0) for r in rows]) for c in cols})
    return path


def years_of(path, n, price=1.0):
    (path / "digest").mkdir(parents=True, exist_ok=True)
    write_table(path / "digest" / "yearly_totals.parquet", {"year": np.arange(n, dtype=float), "pop": np.full(n, 9.0), "p_food": np.full(n, price)})


def test_the_money_check_compares_budgets_with_one_over_rho(tmp_path):
    import pyarrow.parquet as pq
    run = homes_run(tmp_path / "a", {1: [(2, 2.0, 0.0)] * 3, 2: [(2, 2.0, 0.0)] * 3, 3: [(1, 4.0, 0.0)] * 3}, years=3)
    y = {c: v.to_numpy() for c, v in zip(pq.read_table(run / "yearly.parquet").column_names, pq.read_table(run / "yearly.parquet").columns)}
    write_table(run / "yearly.parquet", y | {"hh_food_year": np.where(y["hh"] == 2, 0.4, 1 / (y["hh_income_year"] / (365 * y["n_hh"] * 2.0))) * y["hh_income_year"]})
    d = money.check(N.cfg_with(), [(1, run)], {"bins": [1, 3, 5], "min_homes": 2}, burn=0)
    seen, law = d["board"]["series"]
    assert d["n"] == [4, 2] and seen["y"] == pytest.approx([0.45, 0.25]) and law["y"] == pytest.approx([0.5, 0.25])


def test_the_work_check_compares_skill_with_where_it_settles(tmp_path):
    rows = [{"year": y, "age": a, "effort_mean": 0.7, "I": 0.5, "skill": s} for y in (0, 1) for a, s in ((35, 0.6), (40, 0.8), (20, 0.0), (64.5, 0.0))]
    run = table(tmp_path / "a", rows)
    d = work.check(N.cfg_with(), [(1, run)], {"bins": [0, 0.5, 1], "min_people": 2, "ages": [30, 65]}, burn=1)
    assert d["n"] == [0, 2]                                                     # the beginner, the retiring and year 0 are left out
    assert d["board"]["series"][0]["y"] == [None, pytest.approx(0.7)] and d["board"]["series"][1]["y"][1] == pytest.approx(0.7)
    with pytest.raises(LookupError):
        work.check(N.cfg_with({"skill.alpha": 0.5}), [(1, run)], {"bins": [0, 1], "min_people": 1, "ages": [30, 65]}, burn=0)


def test_the_school_check_reads_each_child_s_own_home(tmp_path):
    from lifesim.systems import education
    cfg = N.cfg_with()
    rows = []
    for y in range(5):
        for hh, lam in ((0, 0.1), (1, 0.1), (2, 0.4)):                          # the usual coin: 0.1; home 2: four times that
            rows.append({"year": y, "id": 10 * hh, "hh": hh, "age": 40 + y, "lambda_mean": lam, "P": 0.5, "g_altruism": 0.0, "I": 0.5})
        for hh, enrolled in ((0, 1), (2, 0)):
            rows.append({"year": y, "id": 10 * hh + 1, "hh": hh, "age": 14.5 + y, "lambda_mean": (0.1, 0, 0.4)[hh], "I": 0.25, "P": 0.9,
                         "school": enrolled * (1 <= y <= 3), "edu": enrolled * (y == 4)})
    k = school.fifteen(table(tmp_path / "a", rows), cfg)
    assert k["year"].tolist() == [1, 1] and k["r"].tolist() == [1.0, 4.0]
    assert k["enrolled"].tolist() == [1, 0] and k["done"].tolist() == [1, 0]
    dU = education.enrol_utility(cfg, 1, np.array([0.1, 0.4]), 0.1, 0.5, school.patience(cfg, 0.5))   # the parents' heart, not the child's
    assert k["chance"] == pytest.approx(1 / (1 + np.exp(-dU / cfg.education.s_e)))


def test_the_love_check_follows_those_who_leave_home(tmp_path):
    run = tmp_path / "a"
    years_of(run, 10)
    ev = [(400, "leave_home", 1, -1), (400, "leave_home", 2, -1), (400, "leave_home", 3, -1), (3000, "leave_home", 4, -1), (100, "leave_home", 5, -1),
          (400 + 365, "pair", 9, 1), (400 + 730, "pair", 2, 8), (3001, "pair", 2, 7), (3100, "pair", 4, 6)]
    write_table(run / "events.parquet", {c: [e[i] for e in ev] for i, c in enumerate(("day", "type", "person", "other"))})
    assert sorted(love.waits(run, burn=1, years=5)) == [1.0, 2.0, np.inf]       # found or searching; first couple only; too late and too early left out
    d = love.check(N.cfg_with(), [(1, run)], {"years": 5, "step": 1, "min_people": 3}, burn=1)
    assert d["board"]["series"][0]["y"] == pytest.approx([1, 2 / 3, 1 / 3, 1 / 3, 1 / 3, 1 / 3])
    assert d["board"]["series"][1]["y"][1] == pytest.approx(math.exp(-2 * love.evening(0.5, 5)))


def test_the_children_check_counts_the_next_year_s_births(tmp_path):
    from lifesim.systems import births
    run, cfg = tmp_path / "a", N.cfg_with()
    base = {"lambda_mean": 0.05, "skill": 0.6, "edu": 0, "care_mean": 0.0, "g_d_child": 0.0} | {c: 0.5 for c in "IDAWPCG"}
    rows = [base | {"year": y, "id": i, "sex": i % 2, "age": 28.0 + 2 * (i % 2), "partner": i ^ 1, "n_children": int(y == 2 and i < 2)}
            for y in range(4) for i in range(4)] + [base | {"year": 1, "id": 8, "sex": 0, "age": 30.0, "partner": -1, "n_children": 0}]
    table(run, rows)
    years_of(run, 4, 1.2)
    write_table(run / "events.parquet", {"day": [2 * 365 + 5], "type": ["birth"], "person": [50], "other": [0]})
    c = children.couples(run, cfg, burn=1)
    assert sorted(zip(c["n"].tolist(), c["births"].tolist())) == [(0, 0), (0, 0), (0, 1), (1, 0)]   # filed under the state of the year before
    two = lambda v: np.full((2, 1), float(v))  # noqa: E731
    P = 365 * births.birth_probability(cfg, births.birth_utility(cfg, np.array([0.05]), 1.2, two(1), two(0.5), np.stack([N.traits(1)] * 2), two(0.6),
                                                                 np.array([[28.0], [30.0]]), two(0)))[0]
    assert c["expected"][c["n"] == 1] == pytest.approx([P / (1 + P * 270 / 365)])


def test_the_happiness_check_counts_each_home_once(tmp_path):
    run = table(tmp_path / "a", [{"year": 1, "hh": h, "K_pc": k, "aspiration": a} for h, k, a in ((1, 100, 100), (1, 100, 100), (2, 100, 201), (3, 500, 500))])
    d = happiness.check(N.cfg_with(), [(1, run)], {"bins": [0, 200, 1000], "min_homes": 1}, burn=0)
    assert d["n"] == [2, 1] and d["board"]["series"][0]["y"] == pytest.approx([(0.5 + 101 / 303) / 2, 0.5])


def test_the_life_table_leaves_the_starved_out(tmp_path):
    run = table(tmp_path / "a", [{"year": 1, "age": 1.0}] * 20 + [{"year": 1, "age": 7.0}] * 10 + [{"year": 0, "age": 7.0}] * 50)
    write_table(run / "events.parquet", {"day": [400, 500, 600, 10], "type": ["death"] * 4, "value": [6.0, 7.0, 8.0, 7.0],
                                         "info": ["old_age", "old_age", "starvation", "old_age"]})
    deaths, lived = ageing.table(run, 1, np.array([0, 5, 10, 15]))
    assert deaths.tolist() == [0, 2, 0] and lived.tolist() == [20, 10, 0]
    S = ageing.alive(deaths, lived, 5, 5)
    assert S[:2] == pytest.approx([1, math.exp(-1)]) and np.isnan(S[2])


def test_the_genes_check_names_what_moved_in_every_seed(tmp_path):
    runs = []
    for s, zD in ((1, 5.0), (2, 4.0)):
        run = tmp_path / f"w{s}"
        (run / "digest").mkdir(parents=True)
        rows = [(k, g, (0.1 if g == "W" else -0.3 if g == "C" else 0.5) * k, 0.1 * k, z)
                for g, z in (("W", 0.1), ("C", 3.5 * (-1) ** s), ("D", zD)) for k in range(3)]
        write_table(run / "digest" / "genes.parquet", {c: [r[i] for r in rows] for i, c in enumerate(("gen", "gene", "D", "sigma", "Z"))})
        runs.append((s, run))
    d = genes.check(None, runs, {"app": {"theory": {"neutral_genes": ["W", "C"]}, "digest": {"z_flag": 3}}}, burn=0)
    seen, law = d["board"]["series"]
    assert seen["y"] == pytest.approx([0, math.sqrt(0.05), 2 * math.sqrt(0.05)]) and law["y"] == pytest.approx([0, 0.1, 0.2])
    assert (seen["lo"][1], seen["hi"][1]) == (0.1, 0.3) and "50 % of the time" in d["say"]
    assert "discipline (spreads)" in d["say"] and "contentment (" not in d["say"]        # flagged twice, but not the same way
