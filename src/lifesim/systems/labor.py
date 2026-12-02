"""Shared pure formulas for paid work and care (MODEL.md A6, A12). No state is read or written.

effort_utilities is used by the work system (choose effort) and the care system (split the care
load between partners), so the formula lives in one place.
"""
import numpy as np

from ..state import T
from .weights import need_weights


def fatigue_star(cfg, k, e, care):
    """Steady-state fatigue F* = (f_work / r_rest) * k * (e + care) (A3, A12)."""
    return cfg.needs.f_work / cfg.needs.r_rest * k * (e + care)


def fatigue_cost(cfg, F_star):
    """ln(1 - F* + eps), continued beyond F* = 0.99 by its tangent so that overload keeps costing
    more (A12): continuous and concave in F*, never flat."""
    eps = cfg.needs.eps
    F_star = np.asarray(F_star, float)
    cap = 0.99
    inside = np.log(1.0 - np.minimum(F_star, cap) + eps)
    slope = 1.0 / (1.0 - cap + eps)
    return np.where(F_star <= cap, inside, np.log(1.0 - cap + eps) - slope * (F_star - cap))


def effort_utilities(cfg, lam, S, traits, age, e_grid, care=None, omega_F=None, edu=None):
    """U[..., j] = utility of effort e_grid[j] (A6), given a care load (A12).

    lam, S, age: (n,). care: None, (n,) or (n, m) for m candidate care loads -> result (n, [m,] E).
    Effort levels whose steady fatigue reaches 1 are excluded (-inf); e = 0 is always allowed
    (care is not optional), with its fatigue capped just below exhaustion.
    """
    ec, sc = cfg.effort, cfg.skill
    w0 = cfg.economy.Phi * cfg.prices.p_food
    kS = cfg.economy.kappa_S
    care = np.zeros(len(lam)) if care is None else np.asarray(care, float)
    extra = care.ndim - 1                       # 0 for (n,), 1 for (n, m)

    def col(x):                                 # (n,) -> broadcastable to (n, [m,] E)
        return np.asarray(x, float).reshape((-1,) + (1,) * (extra + 1))

    E = e_grid.reshape((1,) * (extra + 1) + (-1,))
    t = care[..., None]
    S_, lam_ = col(S), col(lam)
    k = col(cfg.needs.k0 * (1.5 - traits[:, T["D"]]))
    j = col(ec.j0 * traits[:, T["G"]])
    L = col(sc.L0 * (0.5 + traits[:, T["I"]]))
    gamma = ec.gamma_min + (ec.gamma_max - ec.gamma_min) * traits[:, T["P"]]
    years_left = np.maximum(cfg.life.R - np.asarray(age, float), 0.0)
    Gamma = col((1.0 - gamma ** years_left) / (1.0 - gamma))
    om_F = col(need_weights(cfg, traits)["F"] if omega_F is None else omega_F)

    ed_ = col(np.zeros(len(lam)) if edu is None else edu)
    kE = cfg.education.kappa_E if "education" in cfg else 0.0   # configs of runs before A14
    wage = w0 * (1.0 + kS * S_ + kE * ed_) * (0.5 + 0.5 * E)    # diploma premium (A14)
    dw_dS = w0 * kS * (0.5 + 0.5 * E)
    dS = L * S_ ** sc.alpha * E * (1.0 - S_) - sc.delta_S * (1.0 - E) * S_   # per year
    F_star = fatigue_star(cfg, k, E, t)
    sustainable = F_star < 1.0
    U = (lam_ * wage
         + lam_ * dw_dS * Gamma * dS
         + np.log1p(j * E)
         + om_F * fatigue_cost(cfg, F_star))
    allowed = sustainable | (E == 0.0)
    return np.where(allowed, U, -np.inf)


def rest_utility(cfg, traits, care, omega_F=None):
    """Utility of a non-worker carrying a care load: only the fatigue term (A12)."""
    k = cfg.needs.k0 * (1.5 - traits[:, T["D"]])
    care = np.asarray(care, float)
    if care.ndim == 2:
        k = k[:, None]
    om_F = need_weights(cfg, traits)["F"] if omega_F is None else omega_F
    om_F = om_F[:, None] if care.ndim == 2 else om_F
    return om_F * fatigue_cost(cfg, fatigue_star(cfg, k, 0.0, care))


def best_utility(cfg, lam, S, traits, age, delta, care, working, edu=None):
    """Best utility of each adult for each candidate care load (care: (n,) or (n, m)): the max over
    effort for workers, the rest utility for the retired (A12). Used to split care and to price
    the care cost of a birth."""
    om_F = need_weights(cfg, traits, delta, np.ones(len(lam), bool))["F"]
    care = np.asarray(care, float)
    out = rest_utility(cfg, traits, care, om_F)
    if working.any():
        e_grid = np.linspace(0.0, 1.0, cfg.effort.n_levels)
        U = effort_utilities(cfg, lam[working], S[working], traits[working], age[working], e_grid,
                             care=care[working], omega_F=om_F[working],
                             edu=None if edu is None else np.asarray(edu)[working])
        out[working] = U.max(axis=-1)
    return out
