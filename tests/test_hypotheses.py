"""M7: the hypothesis tests of MODEL.md C5.6 (analysis/hypotheses.py), each on synthetic data with a
known answer, and digest v5's hypotheses.parquet."""
import json
import math

import numpy as np
import pytest

from app_fixtures import family_run, tiny_run  # noqa: I001 (puts analysis/ and src/ on the path first)
import digest
import hypotheses as H
from detectors.cards import VERDICTS
from load import rank01
from settings import app_settings


# ---------------------------------------------------------------- verdicts
def test_one_verdict_rule_for_all():
    assert [H.verdict(z, 3) for z in (3.0, 7, 2.99, 0, -2.99, -3, np.nan)] == \
        ["supported", "supported", "undecided", "undecided", "undecided", "refuted", "not testable yet"]
    assert [H.null_verdict(z, 3) for z in (0, -2.9, 3, -4, np.nan)] == \
        ["supported", "supported", "refuted", "refuted", "not testable yet"]
    assert H.combine(["supported", "supported"]) == "supported"
    assert H.combine(["supported", "refuted"]) == "refuted" and H.combine(["not testable yet", "refuted"]) == "refuted"
    assert H.combine(["supported", "undecided"]) == "undecided"
    assert H.combine(["supported", "not testable yet"]) == "undecided"
    assert H.combine(["not testable yet", "not testable yet"]) == "not testable yet"
    assert "undecided" in VERDICTS


def test_a_pooled_z_is_its_own_z_score():
    r = H.pooled_z(4.2, 5)
    assert (r["e"], r["se"], r["z"], r["K"]) == (4.2, 1.0, 4.2, 5)
    assert np.isnan(H.pooled_z(4.2, 1)["z"])                    # fewer than 2 generations


# ---------------------------------------------------------------- C5.2 stabilizing selection
def test_a_quadratic_fitness_gives_its_gamma():
    """w = 2 (1 + 0.1 x − 0.15 x²) + noise, x standardised: w̄ = 1.7 exactly without noise, so
    w/w̄ = … − (0.3/1.7) x² and γ = 2 × (−0.3/1.7); the top is at x* = −β/γ = 0.1/0.3."""
    rng = np.random.default_rng(1)
    cohorts = []
    for _ in range(6):
        theta = rng.normal(0.4, 2.0, 3000)
        x = (theta - theta.mean()) / theta.std()
        cohorts.append((2 * (1 + 0.1 * x - 0.15 * x ** 2) + rng.normal(0, 0.3, x.size), theta))
    r = H.stabilizing(cohorts)
    assert r["K"] == 6
    assert r["gamma"] == pytest.approx(-0.6 / 1.7, abs=4 * r["se"])
    assert r["e"] == -r["gamma"] and r["z"] > 3 and H.verdict(r["z"], 3) == "supported"
    assert r["x_star"] == pytest.approx(1 / 3, abs=0.1) and r["inside"]
    se = np.array(r["gamma_se"])                                   # the pooled se is 1 / √Σ 1/se²
    assert r["se"] == pytest.approx(1 / np.sqrt((1 / se ** 2).sum()))


def test_a_flat_fitness_is_undecided_and_a_ushape_refuted():
    rng = np.random.default_rng(2)
    flat, ushape = [], []
    for _ in range(5):
        theta = rng.normal(0, 1, 2000)
        x = (theta - theta.mean()) / theta.std()
        flat.append((rng.poisson(2, x.size).astype(float), theta))
        ushape.append((2 + 0.5 * x ** 2 + rng.normal(0, 0.2, x.size), theta))
    assert abs(H.stabilizing(flat)["z"]) < 4
    assert H.verdict(H.stabilizing(ushape)["z"], 3) == "refuted"
    assert np.isnan(H.stabilizing([])["z"])


# ---------------------------------------------------------------- C5.4 dynasties
def test_couples_wealth_correlation_by_era_and_fisher_difference():
    rng = np.random.default_rng(3)
    n1, n2 = 800, 600
    a1, b1 = rng.lognormal(0, 1, n1), rng.lognormal(0, 1, n1)                # era 0: independent
    a2 = rng.lognormal(0, 1, n2)
    b2 = a2 * rng.lognormal(0, 0.6, n2)                                       # era 200: assorted
    year = np.r_[rng.uniform(0, 100, n1), rng.uniform(100, 200, 30), rng.uniform(200, 300, n2)]
    wa = np.r_[a1, rng.random(30), a2]
    wb = np.r_[b1, rng.random(30), b2]
    r = H.couple_wealth(year, wa, wb, 100, 50)
    assert [e["from"] for e in r["eras"]] == [0, 200]                        # the era of 30 couples is skipped
    rho = lambda x, y: np.corrcoef(rank01(x), rank01(y))[0, 1]               # noqa: E731
    assert r["e"] == pytest.approx(math.atanh(rho(a2, b2)) - math.atanh(rho(a1, b1)))
    assert r["se"] == pytest.approx(math.sqrt(1 / (n1 - 3) + 1 / (n2 - 3)))
    assert r["z"] > 3
    assert np.isnan(H.couple_wealth(year[:n1], wa[:n1], wb[:n1], 100, 50)["z"])   # one era only


def test_the_rank_slope_change_uses_the_first_and_last_eras_with_enough_families():
    mob = {"eras": [{"from": 0, "to": 100, "too_few": False, "n_pairs": 300, "rank_slope": 0.2, "rank_slope_se": 0.03},
                    {"from": 100, "to": 200, "too_few": True, "n_pairs": 20},
                    {"from": 200, "to": 300, "too_few": False, "n_pairs": 400, "rank_slope": 0.4, "rank_slope_se": 0.04}]}
    r = H.slope_change(mob)
    assert r["e"] == pytest.approx(0.2) and r["se"] == pytest.approx(0.05) and r["z"] == pytest.approx(4)
    assert np.isnan(H.slope_change({"eras": mob["eras"][:2]})["z"]) and np.isnan(H.slope_change(None)["z"])


# ---------------------------------------------------------------- C5.6 couples and care
def test_a_paired_difference_has_its_mean_and_se():
    rng = np.random.default_rng(4)
    d = 0.05 + rng.normal(0, 0.1, 400)
    r = H.paired_difference(d)
    assert r["e"] == pytest.approx(d.mean()) and r["se"] == pytest.approx(d.std(ddof=1) / 20)
    assert r["e"] == pytest.approx(0.05, abs=4 * r["se"])


def test_couple_versus_single_compares_each_person_with_themselves():
    """Each person's H = their own level + 0.1 in the years in a couple: the paired difference is 0.1
    exactly, whatever the levels (character does not bias it). Years outside 25-60 do not count."""
    rng = np.random.default_rng(5)
    ids, age, cpl, Hs = [], [], [], []
    for i in range(200):
        level = rng.uniform(0.2, 0.8)
        for a in range(20, 66):
            c = 30 <= a < 30 + (i % 20) + 1
            ids.append(i); age.append(a); cpl.append(c)
            Hs.append(level + (0.1 if c else 0.0) + (5.0 if a < 25 or a > 60 else 0.0))
    for i in range(200, 220):                                   # always single: not paired, left out
        for a in range(25, 61):
            ids.append(i); age.append(a); cpl.append(False); Hs.append(0.9)
    r = H.couple_vs_single(ids, age, cpl, Hs, (25, 60), 50)
    assert r["n"] == 200 and r["e"] == pytest.approx(0.1) and r["se"] == pytest.approx(0, abs=1e-12)


def yearly_couples(rows):
    keys = ("year", "id", "partner", "hh", "age", "wage_mean", "care_mean")
    return {k: np.array([r[j] for r in rows]) for j, k in enumerate(keys)}


def test_care_rows_count_the_lower_wage_partner_with_a_young_child_and_both_working():
    rows = [  # year, id, partner, hh, age, wage, care
        (0, 1, 2, 10, 30, 1.0, 0.5), (0, 2, 1, 10, 30, 2.0, 0.1), (0, 3, -1, 10, 5, 0.0, 0.0),    # low wage cares more: 1
        (1, 1, 2, 10, 31, 1.0, 0.1), (1, 2, 1, 10, 31, 2.0, 0.5), (1, 3, -1, 10, 6, 0.0, 0.0),    # cares less: 0
        (2, 1, 2, 10, 32, 1.0, 0.3), (2, 2, 1, 10, 32, 2.0, 0.3), (2, 3, -1, 10, 7, 0.0, 0.0),    # equal care: 1/2
        (3, 1, 2, 10, 33, 1.0, 0.3), (3, 2, 1, 10, 33, 0.0, 0.0), (3, 3, -1, 10, 8, 0.0, 0.0),    # one not working
        (4, 1, 2, 10, 34, 1.0, 0.3), (4, 2, 1, 10, 34, 2.0, 0.0), (4, 3, -1, 10, 20, 0.0, 0.0),   # no young child
        (0, 5, 6, 20, 40, 3.0, 0.0), (0, 6, 5, 20, 40, 1.0, 0.4), (0, 7, -1, 20, 2, 0.0, 0.0),    # another couple: 1
    ]
    cid, score = H.care_rows(yearly_couples(rows), 13)
    got = sorted(zip(cid.tolist(), score.tolist()))
    assert got == sorted([(1 * 2 ** 32 + 2, 1.0), (1 * 2 ** 32 + 2, 0.0), (1 * 2 ** 32 + 2, 0.5), (5 * 2 ** 32 + 6, 1.0)])


def test_care_share_is_the_mean_of_the_couples_shares_minus_a_half():
    rng = np.random.default_rng(6)
    couple = np.repeat(np.arange(300), 6)
    score = (rng.random(couple.size) < 0.7).astype(float)
    r = H.care_share(couple, score, 50)
    shares = score.reshape(300, 6).mean(1)
    assert r["share"] == pytest.approx(shares.mean()) and r["e"] == pytest.approx(shares.mean() - 0.5)
    assert r["se"] == pytest.approx(shares.std(ddof=1) / np.sqrt(300)) and r["z"] > 3
    assert np.isnan(H.care_share(couple[:60], score[:60], 50)["z"])        # 10 couples only


# ---------------------------------------------------------------- A11 love
def test_the_age_gap_of_couples_shrinks_by_a_known_amount():
    rng = np.random.default_rng(7)
    year = np.r_[rng.uniform(0, 100, 500), rng.uniform(200, 300, 500)]
    a = rng.uniform(20, 40, 1000)
    gap = np.r_[rng.normal(8, 2, 500), rng.normal(5, 2, 500)]
    r = H.age_gap(year, a, a + gap, 100, 50)
    g = np.abs(gap)
    assert r["e"] == pytest.approx(g[:500].mean() - g[500:].mean())
    assert r["se"] == pytest.approx(np.sqrt(g[:500].var(ddof=1) / 500 + g[500:].var(ddof=1) / 500))
    assert r["e"] == pytest.approx(3, abs=4 * r["se"])


# ---------------------------------------------------------------- ANALYSIS 1 and 5
def test_effort_falls_with_wealth_one_point_per_person():
    """Effort = 0.6 − 0.2 × rank: the person-years of one person are averaged first."""
    rng = np.random.default_rng(8)
    ids = np.repeat(np.arange(500), 10)
    rank = np.repeat(rng.random(500), 10) + rng.normal(0, 0.01, ids.size)
    effort = 0.6 - 0.2 * rank + rng.normal(0, 0.05, ids.size)
    r = H.effort_on_wealth(ids, rank, effort, 50)
    assert r["n"] == 500 and r["b"] == pytest.approx(-0.2, abs=4 * r["se"]) and r["e"] == -r["b"] and r["z"] > 3


def test_effort_on_need_by_hand():
    # everyone is 30, so removing the age means shifts nothing; person 4 has too few years
    ids = np.array([1] * 4 + [2] * 4 + [3] * 5 + [4] * 3)
    need = np.array([.1, .2, .8, .9,   .9, .1, .5, .6,   .1, .2, .3, .4, .5,   .1, .5, .9])
    effort = np.array([.5, .5, .7, .9,   .6, .4, .5, .7,   .1, .2, .9, .4, .5,   .0, .5, 1.])
    r = H.effort_on_need(ids, np.full(16, 30), need, effort, np.ones(16, bool), half_years=2, min_n=2)
    # person 1: .8 − .5; person 2 (sorted by need: .4, .5 | .7, .6): .65 − .45; person 3 (middle year out): .45 − .15
    d = np.array([0.3, 0.2, 0.3])
    assert r["n"] == 3 and r["e"] == pytest.approx(d.mean()) and r["se"] == pytest.approx(d.std(ddof=1) / math.sqrt(3))
    assert r["d_all"] == pytest.approx(d.mean()) and r["share_free"] == 1.0
    assert H.halves_difference(ids, need, effort, 2) == pytest.approx(d)
    assert H.halves_difference(ids, need, effort, 1) == pytest.approx([0.3, 0.2, 0.3, 1.0])     # person 4 counts with one year per half


def lives(rng, people=400, years=12):
    """people × years worker-years: ids, age (each life starts at its own age), a need in (0, 1) and a person's own level."""
    ids = np.repeat(np.arange(people), years)
    age = np.repeat(rng.integers(19, 50, people), years) + np.tile(np.arange(years), people)
    return ids, age, rng.random(ids.size), np.repeat(rng.normal(0, 0.1, people), years)


def test_effort_on_need_planted_and_absent():
    rng = np.random.default_rng(21)
    ids, age, need, own = lives(rng)
    free = np.ones(ids.size, bool)
    r = H.effort_on_need(ids, age, need, 0.5 + 0.2 * need + own + rng.normal(0, 0.05, ids.size), free, 2, 50)
    # the upper half of 12 uniform draws is 0.5 above the lower half on average: d = 0.2 × 0.5
    assert r["n"] == 400 and r["e"] == pytest.approx(0.1, abs=0.01) and r["z"] > 3
    zs = []
    for _ in range(150):                                   # need does nothing: z is a draw of N(0, 1)
        ids, age, need, own = lives(rng, people=120, years=8)
        zs.append(H.effort_on_need(ids, age, need, 0.5 + own + rng.normal(0, 0.05, ids.size), np.ones(ids.size, bool), 2, 50)["z"])
    assert np.std(zs) == pytest.approx(1.0, abs=0.15) and abs(np.mean(zs)) < 0.25


def test_effort_on_need_at_the_same_age():
    rng = np.random.default_rng(22)
    ids, age, _, own = lives(rng)
    need = 1.0 - (age - 19) / 45 + rng.normal(0, 0.02, ids.size)          # the young need money more
    effort = 0.9 - 0.3 * (age - 19) / 45 + own + rng.normal(0, 0.05, ids.size)   # and work more, for another reason
    assert H.paired_difference(H.halves_difference(ids, need, effort, 2))["z"] > 10   # a life's own years look linked
    assert abs(H.effort_on_need(ids, age, need, effort, np.ones(ids.size, bool), 2, 50)["z"]) < 3


def test_effort_on_need_leaves_the_years_of_care_out():
    rng = np.random.default_rng(23)
    ids, age, need, own = lives(rng)
    care = rng.random(ids.size) < 0.4                                     # a child at home: more need, and less paid effort
    need = np.where(care, 0.6 + 0.4 * need, 0.6 * need)
    effort = 0.5 + 0.2 * need + own - 0.25 * care + rng.normal(0, 0.05, ids.size)
    r = H.effort_on_need(ids, age, need, effort, ~care, 2, 50)
    assert r["z"] > 3 and r["e"] == pytest.approx(0.2 * 0.3, abs=0.015)   # 0.6 × uniform: the halves are 0.3 apart
    assert r["d_all"] < 0 and r["share_free"] == pytest.approx(0.6, abs=0.03) and r["n_all"] == 400


def test_effort_on_need_needs_enough_lives():
    rng = np.random.default_rng(24)
    ids, age, need, own = lives(rng, people=30, years=8)
    r = H.effort_on_need(ids, age, need, need + own, np.ones(ids.size, bool), 2, 50)
    assert not np.isfinite(r["z"]) and r["n"] == 30 and "too few" in r["why"]
    r = H.effort_on_need(ids, age, need, need + own, np.zeros(ids.size, bool), 2, 5)
    assert not np.isfinite(r["z"]) and r["n"] == 0


def test_the_board_reads_need_among_all_workers_and_keeps_the_years_without_care(tmp_path):
    import pyarrow as pa
    import pyarrow.parquet as pq
    from load import Run
    rng = np.random.default_rng(25)
    tiny = tiny_run(tmp_path / "t_s1")
    ids, age, need, own = lives(rng, people=200, years=10)
    year = np.tile(np.arange(10), 200)
    care = np.where(rng.random(ids.size) < 0.4, 0.3, 0.0)
    lam = np.exp(2 * need + 3 * (care > 0))                               # children raise the need for money
    effort = np.clip(0.5 + 0.2 * need + own - 0.3 * (care > 0) + rng.normal(0, 0.03, ids.size), 0, 1)
    y = {"year": year, "id": ids, "age": age.astype(float), "hh": ids, "money_pc": rng.random(ids.size), "K_pc": np.zeros(ids.size),
         "wage_mean": np.ones(ids.size), "effort_mean": effort, "lambda_mean": lam, "care_mean": care, "H_mean": np.full(ids.size, 0.6)}
    pq.write_table(pa.table(y), tiny / "yearly.parquet")
    out = H.tests(Run(str(tiny)), app_settings(), [], {}, None)
    assert np.isfinite(out["AN.1a"]["z"]) and "AN.1" not in out
    b = out["AN.1b"]
    assert b["z"] > 3 and b["d_all"] < 0 and b["share_free"] == pytest.approx(0.6, abs=0.04) and b["n"] > 150
    del y["care_mean"]
    pq.write_table(pa.table(y), tiny / "yearly.parquet")
    assert "care" in H.tests(Run(str(tiny)), app_settings(), [], {}, None)["AN.1b"]["why"]


def test_engels_law_from_household_sums():
    """Food share = 0.9 − 0.1 ln(income per member), exact for each household's sums."""
    rng = np.random.default_rng(9)
    hh = np.repeat(np.arange(300), 4)
    inc_pm = np.repeat(rng.lognormal(1, 0.8, 300), 4)
    members = np.repeat(rng.integers(1, 5, 300), 4)
    income = inc_pm * members
    food = income * (0.9 - 0.1 * np.log(inc_pm))
    r = H.engel(hh, food, income, inc_pm, 50)
    assert r["b"] == pytest.approx(-0.1) and r["e"] == pytest.approx(0.1) and r["n"] == 300


def test_a_log_shaped_happiness_curve_is_concave_and_fits_the_log_better():
    rng = np.random.default_rng(10)
    ids = np.repeat(np.arange(800), 5)
    r = np.repeat(rng.lognormal(0, 0.7, 800), 5)
    Hh = 0.5 + 0.1 * np.log(r) + rng.normal(0, 0.02, ids.size)
    out = H.concave(ids, Hh, r, 50)
    assert out["c"] < 0 and out["z"] > 3 and out["r2_log"] > out["r2_lin"]
    lin = H.concave(ids, 0.5 + 0.1 * r + rng.normal(0, 0.02, ids.size), r, 50)
    assert abs(lin["z"]) < 4                                       # a straight line has c = 0


# ---------------------------------------------------------------- ANALYSIS 6: rich but unhappy
def people_with(outcomes: dict, traits: dict) -> dict:
    """A table as digest/people.parquet: traits given in (0, 1) become genes, everyone eligible."""
    n = len(next(iter(traits.values())))
    out = {"eligible": np.ones(n, bool), "birth": np.zeros(n)}
    out |= {"g_" + t: np.log(np.asarray(v, float) / (1 - np.asarray(v, float))) for t, v in traits.items()}
    return out | {k: np.asarray(v, float) for k, v in outcomes.items()}


def seven(rng, n):
    return {t: rng.uniform(0.05, 0.95, n) for t in "IDAWPCG"}


def z_of(x):
    return (x - x.mean()) / x.std()


def test_rich_but_unhappy_by_hand():
    # ambition and discipline are ±1 once standardised and orthogonal; u is orthogonal to both and to 1
    t1, t2, u = np.array([-1, -1, 1, 1.]), np.array([-1, 1, -1, 1.]), np.array([1, -1, -1, 1.])
    p = people_with({"wealth": 2 * t1 + t2 + u, "H": -2 * t1 + t2 + u}, {"A": 0.5 + 0.2 * t1, "D": 0.5 + 0.1 * t2})
    a, b = H.rich_but_unhappy(p, min_n=4)
    # sd(Y) = √6: ambition is worth ±2/√6; residual u/√6 on one degree of freedom, (X'X)⁻¹ = I/4: se = √(1/6)
    assert a["e"] == pytest.approx(2 / math.sqrt(6)) and a["se"] == pytest.approx(math.sqrt(1 / 6)) and a["z"] == pytest.approx(2)
    assert b["e"] == pytest.approx(2 / math.sqrt(6)) and b["z"] == pytest.approx(2)      # e = minus the coefficient
    assert a["b"] == pytest.approx(2 / math.sqrt(6)) and b["b"] == pytest.approx(-2 / math.sqrt(6)) and a["n"] == b["n"] == 4


def test_rich_but_unhappy_planted_and_absent():
    rng = np.random.default_rng(11)
    tr = seven(rng, 1500)
    zA = z_of(tr["A"])
    a, b = H.rich_but_unhappy(people_with({"wealth": 0.15 * zA + rng.normal(size=1500), "H": -0.15 * zA + rng.normal(size=1500)}, tr), 50)
    assert a["z"] > 3 and b["z"] > 3 and a["e"] == pytest.approx(0.15, abs=0.06)
    a, b = H.rich_but_unhappy(people_with({"wealth": 0.15 * zA + rng.normal(size=1500), "H": 0.15 * zA + rng.normal(size=1500)}, tr), 50)
    assert a["z"] > 3 and b["z"] < -3                      # rich and happy: part b is refuted
    zs = []
    for _ in range(150):                                   # ambition does nothing: z is a draw of N(0, 1)
        tr = seven(rng, 400)
        zs.extend(r["z"] for r in H.rich_but_unhappy(people_with({"wealth": rng.normal(size=400), "H": rng.normal(size=400)}, tr), 50))
    assert np.std(zs) == pytest.approx(1.0, abs=0.12) and np.mean(np.abs(zs) >= 3) < 0.02


def test_rich_but_unhappy_does_not_take_discipline_for_ambition():
    rng = np.random.default_rng(12)
    alone, together = [], []
    for _ in range(120):
        tr = seven(rng, 600)
        tr["A"] = np.clip(0.5 + 0.3 * (tr["D"] - 0.5) + rng.normal(0, 0.2, 600), 0.03, 0.97)   # ambition leans on discipline
        wealth = 0.4 * z_of(tr["D"]) + rng.normal(size=600)                                       # only discipline pays
        a, _ = H.rich_but_unhappy(people_with({"wealth": wealth, "H": rng.normal(size=600)}, tr), 50)
        together.append(a["z"])
        r = float(np.corrcoef(tr["A"], wealth)[0, 1])
        alone.append(r / math.sqrt((1 - r * r) / 598))
    assert np.mean(alone) > 2                              # a slope on ambition alone would call it rich
    assert abs(np.mean(together)) < 0.35 and np.std(together) == pytest.approx(1.0, abs=0.2)


def test_rich_but_unhappy_needs_people_and_the_gene():
    rng = np.random.default_rng(13)
    tr = seven(rng, 30)
    p = people_with({"wealth": rng.normal(size=30), "H": rng.normal(size=30)}, tr)
    a, b = H.rich_but_unhappy(p, 50)
    assert not np.isfinite(a["z"]) and a["why"] == "too few people" and a["n"] == 30 and b["why"] == "too few people"
    p["eligible"][:] = False
    assert H.rich_but_unhappy(p, 5)[0]["n"] == 0
    no_gene = {k: v for k, v in people_with({"wealth": np.ones(80), "H": np.ones(80)}, seven(rng, 80)).items() if k != "g_A"}
    for q in (no_gene, None, {}):
        a, b = H.rich_but_unhappy(q, 50)
        assert "ambition" in a["why"] and not np.isfinite(b["z"])
    flat = people_with({"wealth": rng.normal(size=80), "H": rng.normal(size=80)}, seven(rng, 80) | {"A": np.full(80, 0.5)})
    assert "vary" in H.rich_but_unhappy(flat, 50)[0]["why"]


# ---------------------------------------------------------------- the table and the digest
def test_the_table_has_one_row_per_test_or_part_in_board_order():
    s = app_settings()
    res = {rid: H.untestable(0, "x") for tid, *_ in H.PREDICTIONS for rid in H.PARTS.get(tid, (tid,))}
    res["A11.4a"], res["A11.4b"] = H.pooled_z(1.0, 5) | {"gene": "b_wealth"}, H.pooled_z(-4.0, 5) | {"gene": "b_wage"}
    res["C5.6b"] = H.result(0.02, 0.005, 100, H_couple=0.6, H_single=0.58)
    t = H.table(res, s)
    assert list(dict.fromkeys(t["test"].tolist())) == [p[0] for p in H.PREDICTIONS]
    row = {i: k for k, i in enumerate(t["id"].tolist())}
    assert t["word"][row["A11.4a"]] == "within drift" and t["verdict"][row["A11.4a"]] == "supported"
    assert t["verdict"][row["A11.4b"]] == "refuted"
    assert t["verdict"][row["C5.6b"]] == "supported" and t["z"][row["C5.6b"]] == pytest.approx(4)
    assert t["verdict"][row["C5.3"]] == "not testable yet" and "two worlds" in t["waits"][row["C5.3"]]
    assert all(v in VERDICTS for v in t["verdict"]) and all(json.loads(d) is not None for d in t["detail"])
    assert "8" not in t["number"][t["source"] == "ANALYSIS"]        # removed with sectors (D-002)
    assert len(t["id"]) == 28 and t["part"][row["AN.6a"]] == "a" and t["waits"][row["AN.6a"]] == "x"
    assert [t["part"][row[i]] for i in ("AN.1a", "AN.1b")] == ["a", "b"] and "AN.1" not in row
    res["AN.6a"], res["AN.6b"] = H.result(0.12, 0.02, 2800, b=0.12, traits=7), H.result(0.12, 0.02, 2800, b=-0.12, traits=7)
    t = H.table(res, s)
    assert t["verdict"][row["AN.6a"]] == t["verdict"][row["AN.6b"]] == "supported" and t["waits"][row["AN.6a"]] == ""
    assert "ambition" in t["text"][row["AN.6a"]] and "wealth" in t["text"][row["AN.6a"]] and "happiness" in t["text"][row["AN.6b"]]


def test_the_digest_v5_writes_every_prediction(tmp_path):
    s = app_settings()
    s["digest"] = dict(s["digest"], min_cohort=5)
    path, _ = family_run(tmp_path / "fam_s3")
    digest.write(path, s)
    assert digest.version(path) == digest.DIGEST_VERSION == 9
    t = digest.read_part(path, "hypotheses")
    assert set(t["test"]) == {p[0] for p in H.PREDICTIONS}
    row = {i: k for k, i in enumerate(t["id"].tolist())}
    assert np.isfinite(t["z"][row["C5.1b"]])                     # d_child is a gene of the family run
    assert t["verdict"][row["C5.6c"]] == "not testable yet"      # no wages or care logged
    assert t["verdict"][row["AN.6a"]] == "not testable yet" and "ambition" in t["waits"][row["AN.6b"]]   # no ambition gene in the family run
    tiny = tiny_run(tmp_path / "t_s1")
    digest.write(tiny)
    assert set(digest.read_part(tiny, "hypotheses")["verdict"]) == {"not testable yet"}


def test_the_digest_hands_its_people_to_rich_but_unhappy(tmp_path):
    import pyarrow as pa
    import pyarrow.parquet as pq
    from load import Run
    s = app_settings()
    tiny = tiny_run(tmp_path / "t_s1")
    out = digest.write(tiny)
    rng = np.random.default_rng(14)
    tr = seven(rng, 300)
    zA = z_of(tr["A"])
    people = people_with({"wealth": 0.3 * zA + rng.normal(size=300), "H": -0.3 * zA + rng.normal(size=300)}, tr)
    pq.write_table(pa.table(people), out / "people.parquet")            # as if the run had 300 complete lives
    digest.write_hypotheses(Run(str(tiny)), out, s, [], None)
    t = digest.read_part(tiny, "hypotheses")
    row = {i: k for k, i in enumerate(t["id"].tolist())}
    assert t["verdict"][row["AN.6a"]] == t["verdict"][row["AN.6b"]] == "supported" and t["n"][row["AN.6a"]] == 300
    assert t["e"][row["AN.6a"]] == pytest.approx(H.rich_but_unhappy(people, 50)[0]["e"])

