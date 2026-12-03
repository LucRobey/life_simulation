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


def test_default_run_is_bit_identical():
    cfg = config_mod.load(DEFAULT)              # the true default (stable founders)
    cfg["sim"]["n0"] = 200
    w = make_world(cfg, seed=42)
    w.run(3)
    p, hh = w.st.p, w.st.hh
    ids, hids = w.st.alive_ids(), w.st.alive_households()
    got = {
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
    assert got == REFERENCE
