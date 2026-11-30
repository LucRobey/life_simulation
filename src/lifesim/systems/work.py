"""Work: effort choice, wage, skill, fatigue (MODEL.md A3, A6).

READS: p.traits, p.S, p.F, p.birth_day, p.hh, hh.lam
WRITES: p.e, p.wage, p.S, p.F, hh.m, hh.acc_income, ledger(wages)
"""
import numpy as np

from ..state import T
from .weights import need_weights


def effort_utilities(cfg, lam, S, traits, age, e_grid):
    """U[i, j] = utility of effort e_grid[j] for worker i (MODEL.md A6). Pure function."""
    ec, sc = cfg.effort, cfg.skill
    w0 = cfg.economy.Phi * cfg.prices.p_food
    kS = cfg.economy.kappa_S
    E = e_grid[None, :]
    S_ = S[:, None]
    lam_ = lam[:, None]
    k = cfg.needs.k0 * (1.5 - traits[:, T["D"]])[:, None]
    j = ec.j0 * traits[:, T["G"]][:, None]
    L = sc.L0 * (0.5 + traits[:, T["I"]])[:, None]
    gamma = ec.gamma_min + (ec.gamma_max - ec.gamma_min) * traits[:, T["P"]]
    years_left = np.maximum(cfg.life.R - age, 0.0)
    Gamma = ((1.0 - gamma ** years_left) / (1.0 - gamma))[:, None]
    omega_F = need_weights(cfg, traits)["F"][:, None]

    wage = w0 * (1.0 + kS * S_) * (0.5 + 0.5 * E)
    dw_dS = w0 * kS * (0.5 + 0.5 * E)
    dS = L * S_ ** sc.alpha * E * (1.0 - S_) - sc.delta_S * (1.0 - E) * S_   # per year
    F_star = cfg.needs.f_work / cfg.needs.r_rest * k * E
    sustainable = F_star < 1.0
    U = (lam_ * wage
         + lam_ * dw_dS * Gamma * dS
         + np.log1p(j * E)
         + omega_F * np.log(np.where(sustainable, 1.0 - F_star, 1.0) + cfg.needs.eps))
    return np.where(sustainable, U, -np.inf)    # efforts leading to exhaustion are excluded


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
    workers = ids[(age >= cfg.life.adult_age) & (age < cfg.life.R)]
    p.e[ids] = 0.0
    p.wage[ids] = 0.0

    if workers.size:
        e_grid = np.linspace(0.0, 1.0, cfg.effort.n_levels)
        lam = hh.lam[p.hh[workers]]
        S = p.S[workers]
        U = effort_utilities(cfg, lam, S, p.traits[workers], w.age(workers), e_grid)
        e = e_grid[softmax_choice(w.rng, U, cfg.effort.beta_e)]

        w0 = cfg.economy.Phi * cfg.prices.p_food
        wage = w0 * (1.0 + cfg.economy.kappa_S * S) * (0.5 + 0.5 * e)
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

    # fatigue for everyone (non-workers have e = 0 and just recover)
    k = cfg.needs.k0 * (1.5 - p.traits[ids, T["D"]])
    p.F[ids] = np.clip(p.F[ids] + cfg.needs.f_work * k * p.e[ids] - cfg.needs.r_rest * p.F[ids], 0.0, 1.0)
