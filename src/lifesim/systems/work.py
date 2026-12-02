"""Work: effort choice, wage, skill, fatigue (MODEL.md A3, A6).

READS: p.traits, p.genome (desire), p.S, p.F, p.care, p.birth_day, p.hh, hh.lam
WRITES: p.e, p.wage, p.S, p.F, hh.m, hh.acc_income, ledger(wages)
"""
import numpy as np

from .. import genetics
from ..state import T
from .labor import effort_utilities  # noqa: F401  (shared formula, re-exported for tests)
from .weights import need_weights


def softmax_choice(rng, U, beta):
    """Sample one column per row with P proportional to exp(beta * U)."""
    Z = beta * (U - U.max(axis=1, keepdims=True))
    P = np.exp(Z)                              # exp(-inf) = 0 for excluded levels
    c = P.cumsum(axis=1)
    r = rng.random(U.shape[0])[:, None] * c[:, -1:]     # draw in [0, total): never an excluded level
    return (c > r).argmax(axis=1)


def run(w):
    p, hh, cfg = w.st.p, w.st.hh, w.cfg
    ids = w.alive
    age = w.age(ids)
    workers = ids[(age >= cfg.life.adult_age) & (age < cfg.life.R) & (p.school[ids] == 0)]   # students do not work
    p.e[ids] = 0.0
    p.wage[ids] = 0.0

    if workers.size:
        e_grid = np.linspace(0.0, 1.0, cfg.effort.n_levels)
        lam = hh.lam[p.hh[workers]]
        S = p.S[workers]
        om_F = need_weights(cfg, p.traits[workers], genetics.desire(p.genome[workers]),
                            np.ones(workers.size, bool))["F"]
        U = effort_utilities(cfg, lam, S, p.traits[workers], w.age(workers), e_grid,
                             care=p.care[workers], omega_F=om_F, edu=p.edu[workers])
        e = e_grid[softmax_choice(w.rng, U, cfg.effort.beta_e)]

        w0 = cfg.economy.Phi * cfg.prices.p_food
        wage = w0 * (1.0 + cfg.economy.kappa_S * S + cfg.education.kappa_E * p.edu[workers]) * (0.5 + 0.5 * e)
        sc = cfg.skill
        L = sc.L0 * (0.5 + p.traits[workers, T["I"]])
        dS = L * S ** sc.alpha * e * (1.0 - S) - sc.delta_S * (1.0 - e) * S
        p.S[workers] = np.clip(S + dS / 365.0, 0.0, 1.0)
        p.e[workers] = e
        p.wage[workers] = wage

        income = np.bincount(p.hh[workers], weights=wage, minlength=hh.n)
        hh.m[: hh.n] += income
        hh.acc_income[: hh.n] += income
        w.ledger.flow("wages", wage.sum())

    # fatigue for everyone: paid effort + child care (A3, A12); others just recover
    k = cfg.needs.k0 * (1.5 - p.traits[ids, T["D"]])
    load = p.e[ids] + p.care[ids]
    p.F[ids] = np.clip(p.F[ids] + cfg.needs.f_work * k * load - cfg.needs.r_rest * p.F[ids], 0.0, 1.0)
