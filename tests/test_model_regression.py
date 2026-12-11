"""Regression reference: the final state of a short default run, recorded before the model
functions of M6 were extracted (wage, skill_rate, hunger_rise/fed, household_terms, leaving_gift).
A refactor that only moves formulas must leave every number bit-identical (exact equality)."""
from conftest import DEFAULT, make_world

from lifesim import config as config_mod

REFERENCE = {
    "population": 210,
    "money": 2278.532693731755,
    "possessions": 114361.16608831151,
    "mean_skill": 0.37387682107100584,
    "mean_hunger": 0.0,
    "events": 130,
    "lambda_sum": 9.047085532133597,
    "wage_sum": 273.3785149489793,
    "fatigue_sum": 64.94240935223337,
}

# the same run under v1.8 (270 days between a mother's births, D-021), recorded when the owner approved it
REFERENCE_V1_8 = {
    "population": 209,
    "money": 2254.2464876811164,
    "possessions": 113723.16145435956,
    "mean_skill": 0.37663259066140625,
    "mean_hunger": 0.0,
    "events": 129,
    "lambda_sum": 9.33639208691428,
    "wage_sum": 276.3378574207267,
    "fatigue_sum": 65.50624852110238,
}


def final_state(cfg):
    cfg["sim"]["n0"] = 200
    w = make_world(cfg, seed=42)
    w.run(3)
    p, hh = w.st.p, w.st.hh
    ids, hids = w.st.alive_ids(), w.st.alive_households()
    return {
        "population": int(ids.size),
        "money": float(hh.m[hids].sum()),
        "possessions": float(hh.K[hids].sum()),
        "mean_skill": float(p.S[ids].mean()),
        "mean_hunger": float(p.h[ids].mean()),
        "events": len(w.log.events["day"]),
        "lambda_sum": float(hh.lam[hids].sum()),
        "wage_sum": float(p.wage[ids].sum()),
        "fatigue_sum": float(p.F[ids].sum()),
    }


def test_the_v1_7_rule_is_bit_identical():
    """The model of v1.7 (no gap between births) is still there, number for number."""
    assert final_state(config_mod.load(DEFAULT, ["family.birth_gap=0"])) == REFERENCE


def test_default_run_is_bit_identical():
    assert final_state(config_mod.load(DEFAULT)) == REFERENCE_V1_8     # the true default (stable founders)
