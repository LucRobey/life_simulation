"""Character and work (docs/ANALYSIS.md "Character and work", findings/F-010)."""
import math

import numpy as np
import pytest

from app_fixtures import DEFAULT_CFG, family_run  # noqa: F401,I001 (puts analysis/ and src/ on the path first)
import character as C
import digest
from lifesim.config import Cfg
from lifesim.systems import happiness as HP
from lifesim.systems import labor
from lifesim.systems.weights import need_weights
from settings import app_settings

CFG = Cfg(DEFAULT_CFG)


def people_of(outcomes: dict, traits: dict, birth=None) -> dict:
    """A people table as digest/people.parquet: traits given in (0, 1) become genes, everyone eligible."""
    n = len(next(iter(traits.values())))
    out = {"eligible": np.ones(n, bool), "birth": np.zeros(n) if birth is None else np.asarray(birth, float)}
    out |= {"g_" + t: np.log(np.asarray(v, float) / (1 - np.asarray(v, float))) for t, v in traits.items()}
    return out | {k: np.asarray(v, float) for k, v in outcomes.items()}


# ---------------------------------------------------------------- which characters
def test_the_coefficients_and_their_se_by_hand():
    # two traits that are ±1 once standardised and orthogonal; Y = 2 T1 + T2 + u, u orthogonal to both and to 1
    t1, t2, u = np.array([-1, -1, 1, 1.]), np.array([-1, 1, -1, 1.]), np.array([1, -1, -1, 1.])
    p = people_of({"H": 2 * t1 + t2 + u}, {"D": 0.5 + 0.2 * t1, "G": 0.5 + 0.1 * t2})
    d = C.directions(p, traits=("D", "G"), outcomes={"happiness": "H"})
    assert d["n"] == 4 and d["traits"] == ["D", "G"]
    # sd(Y) = √6, so b = (2, 1) / √6; residual u/√6: RSS = 4/6 on 4 − 3 = 1 degree of freedom, (X'X)⁻¹ = I/4
    assert d["happiness"]["b"] == pytest.approx([2 / math.sqrt(6), 1 / math.sqrt(6)])
    assert d["happiness"]["se"] == pytest.approx([math.sqrt(1 / 6)] * 2)
    assert d["happiness"]["t"] == pytest.approx([2, 1])


def test_only_the_eligible_people_and_the_traits_of_the_run_count():
    rng = np.random.default_rng(0)
    p = people_of({"H": rng.normal(size=40)}, {"D": rng.uniform(0.2, 0.8, 40), "G": rng.uniform(0.2, 0.8, 40)})
    p["H"][:10] = 99.0                                  # not eligible: must not weigh
    p["eligible"][:10] = False
    d = C.directions(p, traits=("I", "D", "G"), outcomes={"happiness": "H"})   # no g_I in this table
    assert d["n"] == 30 and d["traits"] == ["D", "G"]
    q = {k: v[10:] for k, v in p.items()}
    assert d["happiness"]["b"] == pytest.approx(C.directions(q, ("D", "G"), {"happiness": "H"})["happiness"]["b"])


def test_a_planted_effect_comes_back_and_the_other_traits_are_placebos():
    rng = np.random.default_rng(1)
    n, ts = 4000, []
    for _ in range(40):                                  # 40 worlds: 6 placebo traits each
        traits = {t: rng.uniform(0.05, 0.95, n) for t in C.TRAITS}
        z = (traits["D"] - traits["D"].mean()) / traits["D"].std()
        d = C.directions(people_of({"H": 0.5 * z + rng.normal(size=n)}, traits), outcomes={"happiness": "H"})
        b, se, t = (d["happiness"][k] for k in ("b", "se", "t"))
        assert abs(b[1] - 0.5 / math.sqrt(1.25)) < 4 * se[1]        # standardised: 0.5 / sd(Y), sd(Y)² = 0.25 + 1
        ts.extend(np.delete(t, 1))
    assert np.std(ts) == pytest.approx(1.0, abs=0.12) and abs(np.mean(ts)) < 0.2   # t of a trait that does nothing: N(0, 1)


def test_the_birth_decade_removes_what_only_time_links():
    rng = np.random.default_rng(2)
    birth = rng.uniform(0, 100, 3000)
    dec = np.floor(birth / 10)
    D = np.clip(0.3 + 0.04 * dec + rng.normal(0, 0.05, 3000), 0.02, 0.98)       # discipline rises with the decades
    H = 0.02 * dec + rng.normal(0, 0.05, 3000)                                   # so does happiness, for another reason
    p = people_of({"H": H}, {"D": D, "G": rng.uniform(0.1, 0.9, 3000)}, birth)
    raw = C.directions(p, ("D", "G"), {"happiness": "H"})["happiness"]
    dec10 = C.directions(p, ("D", "G"), {"happiness": "H"}, cohort_years=10)["happiness"]
    assert raw["t"][0] > 10 and abs(dec10["t"][0]) < 3
    assert C.demean_by(np.array([1., 3., 10., 20.]), np.array([0, 0, 1, 1])) == pytest.approx([-1, 1, -5, 5])


def test_cosine_and_split_by_hand():
    assert C.cosine([1, 0], [1, 1]) == pytest.approx(1 / math.sqrt(2))
    assert C.cosine([1, 2, 3], [-2, -4, -6]) == pytest.approx(-1)
    c, r = C.split(np.array([1., 1.]), np.array([2., 0.]))              # happiness (1, 1) along wealth (2, 0)
    assert c == pytest.approx(0.5) and r == pytest.approx([0, 1]) and r @ np.array([2., 0.]) == pytest.approx(0)


def test_the_overlaps_are_those_of_the_app(tmp_path):
    s = app_settings()
    s["digest"] = dict(s["digest"], min_cohort=5)
    path, _ = family_run(tmp_path / "fam_s3")
    digest.write(path, s)
    got = C.app_overlaps(path, s["digest"])
    assert set(got) == {("descendants", "wealth"), ("descendants", "happiness"), ("wealth", "happiness")}
    for again, stored, chance in got.values():
        assert again == pytest.approx(stored) and 0 < chance < 1


# ---------------------------------------------------------------- work
def some_people(n, rng):
    return {"D": rng.uniform(0.05, 0.95, n), "G": rng.uniform(0.05, 0.95, n), "A": rng.uniform(0.05, 0.95, n),
            "delta": rng.uniform(0.05, 0.95, n), "care": rng.choice([0.0, 0.15, 0.3, 0.6], n)}


def traits_of(p):
    tr = np.full((len(p["D"]), 7), 0.5)
    tr[:, 1], tr[:, 2], tr[:, 6] = p["D"], p["A"], p["G"]
    return tr


def test_the_rest_weight_by_hand_and_as_the_model():
    om = C.rest_weight(CFG, np.array([0.5]), np.array([0.5]))
    assert om == pytest.approx([0.5 / (1.0 + 0.5 + 0.4 * 1.0 + 0.4 + 2.0 * 0.5)])     # 0.5 / 3.3
    p = some_people(50, np.random.default_rng(3))
    assert C.rest_weight(CFG, p["A"], p["delta"]) == pytest.approx(
        need_weights(CFG, traits_of(p), p["delta"], np.ones(50, bool))["F"])


def test_the_direct_payoff_is_the_effort_rule_with_money_worth_nothing():
    rng = np.random.default_rng(4)
    p = some_people(300, rng)
    om = C.rest_weight(CFG, p["A"], p["delta"])
    grid = np.linspace(0, 1, 11)
    U = labor.effort_utilities(CFG, np.zeros(300), rng.uniform(0, 1, 300), traits_of(p), rng.uniform(20, 60, 300),
                               grid, care=p["care"], omega_F=om)
    seen = 0
    for j, e in enumerate(grid):
        g = C.direct_payoff(CFG, np.full(300, e), p["care"], p["D"], p["G"], om)
        ok = np.isfinite(U[:, j])                        # the rule excludes an effort whose fatigue reaches 1
        assert g[ok] == pytest.approx(U[ok, j] - U[ok, 0], abs=1e-12)
        seen += ok.sum()
    assert seen > 2000 and (C.direct_payoff(CFG, np.zeros(300), p["care"], p["D"], p["G"], om) == 0).all()


def test_the_direct_payoff_is_the_change_of_ln_happiness():
    rng = np.random.default_rng(5)
    p = some_people(300, rng)
    e = rng.uniform(0, 1, 300)
    k = CFG.needs.k0 * (1.5 - p["D"])
    F1, F0 = labor.fatigue_star(CFG, k, e, p["care"]), labor.fatigue_star(CFG, k, 0.0, p["care"])
    ok = F1 < 0.99                                       # where fatigue has settled below exhaustion
    s = [rng.uniform(0.2, 1, 300) for _ in range(4)]     # food, comfort, security, family: the same in both lives

    def H(effort, F):
        return HP.happiness(CFG, traits_of(p), effort, s[0], 1 - np.minimum(F, 0.99), s[1], s[2], delta=p["delta"],
                            adult=np.ones(300, bool), s_fam=s[3])

    g = C.direct_payoff(CFG, e, p["care"], p["D"], p["G"], C.rest_weight(CFG, p["A"], p["delta"]))
    assert ok.sum() > 150 and g[ok] == pytest.approx(np.log(H(e, F1) / H(0.0, F0))[ok], abs=1e-12)


def test_the_free_effort_by_hand():
    one = lambda **kw: float(C.free_effort(CFG, **{k: np.array([v]) for k, v in kw.items()})[0])   # noqa: E731
    # D = 1: k = 0.5; G = 1: j = 0.2; ω_F = 0.2; ε = 0.01; c = 1:  (0.2 · 1.01 − 0.2 · 0.5) / (0.2 · 0.5 · 1.2)
    assert one(care=0.0, D=1.0, G=1.0, om_F=0.2) == pytest.approx(0.85)
    # with a care load of 0.5: (0.2 · (1.01 − 0.25) − 0.1) / 0.12
    assert one(care=0.5, D=1.0, G=1.0, om_F=0.2) == pytest.approx(0.052 / 0.12)
    assert one(care=0.0, D=0.5, G=0.5, om_F=0.2) == 0.0              # 0.1 · 1.01 < 0.2 · 1: the first unit already costs
    assert one(care=0.0, D=1.0, G=1.0, om_F=0.01) == 1.0             # rest weighs almost nothing: all the way
    assert one(care=2.5, D=0.0, G=1.0, om_F=0.01) == 0.0             # the care alone exhausts: no room for work
    # D = 0: c k = 1.5; the peak of the formula, 0.2005 / 0.3003 = 0.668, is past the effort whose fatigue is 0.99
    assert one(care=0.0, D=0.0, G=1.0, om_F=0.001) == pytest.approx(0.99 / 1.5)


def test_the_free_effort_is_where_the_payoff_peaks():
    rng = np.random.default_rng(6)
    p = some_people(400, rng)
    om = C.rest_weight(CFG, p["A"], p["delta"])
    e0 = C.free_effort(CFG, p["care"], p["D"], p["G"], om)
    fine = np.linspace(0, 1, 2001)
    k = CFG.needs.k0 * (1.5 - p["D"])
    g = np.array([C.direct_payoff(CFG, np.full(400, e), p["care"], p["D"], p["G"], om) for e in fine])
    g[labor.fatigue_star(CFG, k[None, :], fine[:, None], p["care"][None, :]) > 0.99] = -np.inf
    g[0] = 0.0                                           # no work is always allowed
    assert e0 == pytest.approx(fine[g.argmax(axis=0)], abs=6e-4)
    assert ((e0 > 0) == C.first_unit_pleasant(CFG, p["care"], p["D"], p["G"], om)).all()
    assert 0.05 < (e0 > 0).mean() < 0.95


def test_work_for_money_by_hand():
    assert C.money_share(np.array([0.8, 0.2]), np.array([0.5, 0.6])) == pytest.approx(0.3 / 1.0)
    assert C.money_share(np.array([0.5]), np.array([0.5])) == 0.0


def test_worker_years_are_the_years_of_full_work_after_the_burn_in():
    rows = [  # year, id, age, school, wage, effort
        (120, 1, 30, 0, 2.0, 0.7), (120, 2, 18, 0, 2.0, 0.7), (120, 3, 64, 0, 2.0, 0.7), (120, 4, 19, 1, 2.0, 0.7),
        (120, 5, 40, 0, 0.0, 0.0), (50, 6, 30, 0, 2.0, 0.7), (120, 7, 63, 0, 1.0, 0.4), (120, 8, 19, 0, 1.0, 0.4)]
    y = {k: np.array([r[j] for r in rows]) for j, k in enumerate(("year", "id", "age", "school", "wage_mean", "effort_mean"))}
    n = len(rows)
    y |= {"care_mean": np.full(n, 0.1), "H_mean": np.full(n, 0.6), "lambda_mean": np.arange(n, dtype=float),
          "D": np.full(n, 0.5), "A": np.full(n, 0.5), "G": np.full(n, 0.5), "g_d_child": np.zeros(n)}
    w = C.worker_years(y, CFG, burn=100, ages=(19, 64))
    assert w["id"].tolist() == [1, 7, 8] and w["e"].tolist() == [0.7, 0.4, 0.4]
    assert w["om_F"] == pytest.approx([0.5 / 3.3] * 3) and w["delta"] == pytest.approx([0.5] * 3)
    t = C.work_table(w, CFG)
    assert set(t) >= {"e0", "e0_alone", "g", "money"} and (t["money"] == np.maximum(w["e"] - t["e0"], 0)).all()


def test_between_people_and_within_one_life_can_disagree():
    # three people on a rising line (who works more is happier), each less happy in the year they work more
    ids = np.array([1, 1, 2, 2, 3, 3, 4])
    e = np.array([0.2, 0.4, 0.6, 0.8, 0.4, 0.6, 0.9])
    H = np.array([0.5, 0.4, 0.9, 0.8, 0.7, 0.6, 0.1])           # person 4 has one year only: left out
    b = C.between(ids, e, H, min_years=2)
    w = C.within(ids, e, H, min_years=2)
    assert b["n"] == 3 and b["b"] == pytest.approx(1.0) and b["r"] == pytest.approx(1.0)
    assert w["n"] == 3 and w["rows"] == 6 and w["b"] == pytest.approx(-0.5) and w["r"] == pytest.approx(-1.0)
    assert w["se"] == pytest.approx(0.0, abs=1e-12)


def test_the_within_se_adds_a_persons_years_before_squaring():
    ids = np.array([1, 1, 2, 2])
    e, H = np.array([0., 2., 0., 2.]), np.array([0., 3., 1., 1.])
    w = C.within(ids, e, H, min_years=2)
    # x̃ = ∓1; ỹ = ∓1.5 and 0, 0: b = 3/4; residuals ∓0.75 and ±0.75; Σ x̃û per person = 1.5 and −1.5
    assert w["b"] == pytest.approx(0.75) and w["se"] == pytest.approx(math.sqrt(4.5) / 4)


def test_removing_age_removes_what_every_life_shares():
    ages = np.arange(20, 30)
    dev = np.where(ages % 2 == 0, 0.1, -0.1)                      # person 1 works more on even ages, person 2 on odd ones
    ids = np.r_[np.full(10, 1), np.full(10, 2)]
    age = np.r_[ages, ages]
    e = np.r_[0.3 + 0.05 * (ages - 20) + dev, 0.4 + 0.05 * (ages - 20) - dev]
    H = np.r_[0.2 + 0.06 * (ages - 20) - 0.5 * dev, 0.3 + 0.06 * (ages - 20) + 0.5 * dev]
    assert C.within(ids, e, H, min_years=5)["b"] > 0              # both rise with age: the years look alike
    assert C.within(ids, e, H, min_years=5, age=age)["b"] == pytest.approx(-0.5)


def test_between_people_seen_at_different_ages():
    # two people seen young (much effort, little happiness), two seen old; within each pair the one who works more is happier
    young, old = np.arange(20, 30), np.arange(50, 60)
    ids = np.repeat([1, 2, 3, 4], 10)
    age = np.r_[young, young, old, old]
    own = np.repeat([-0.1, 0.1, -0.1, 0.1], 10)
    e = np.where(age < 40, 0.8, 0.4) + own
    H = np.where(age < 40, 0.5, 0.8) + 0.5 * own
    assert C.between(ids, e, H, min_years=5)["b"] < 0                  # the ages hide it
    b = C.between(ids, e, H, min_years=5, age=age)
    assert b["b"] == pytest.approx(0.5) and b["r"] == pytest.approx(1.0) and b["n"] == 4


def test_holding_care_fixed_gives_the_slope_at_the_same_care():
    rng = np.random.default_rng(7)
    ids = np.repeat(np.arange(30), 12)
    care = rng.uniform(0, 0.3, ids.size)
    e = 0.9 - care + rng.normal(0, 0.05, ids.size)                     # more care, less paid effort
    H = 0.7 - 0.2 * e - 0.3 * care + np.repeat(rng.normal(0, 0.1, 30), 12)
    assert C.within(ids, e, H, min_years=5)["b"] > -0.1                # care moves the other way and masks the cost
    assert C.within(ids, e, H, min_years=5, hold=care)["b"] == pytest.approx(-0.2)


def test_the_age_bands():
    t = C.by_age(np.array([19, 29, 30, 44, 45, 63]), {"x": np.array([1., 3., 5., 7., 9., 11.])}, [19, 30, 45, 64])
    assert t["n"].tolist() == [2, 2, 2] and t["x"] == pytest.approx([2, 6, 10])


def test_the_need_for_money_cuts_each_year_into_groups():
    year = np.r_[np.zeros(4), np.ones(4)]
    lam = np.array([1, 2, 3, 4, 40, 30, 20, 10.])
    x = np.array([1, 2, 3, 4, 5, 6, 7, 8.])
    t = C.by_need(year, lam, {"x": x}, groups=2)
    assert t["n"].tolist() == [4, 4]
    assert t["x"] == pytest.approx([(1 + 2 + 8 + 7) / 4, (3 + 4 + 6 + 5) / 4])      # low need first
