"""Births (MODEL.md A8, A12); genes come from genetics.inherit (A2).

birth_mode = decision (A12): a fertile couple has a child with daily probability
  (p_max / 365) * sigmoid(dU / s_b),
  dU = sum_parents A(gamma, L - age) w_fam [ln s_fam(n+1) - ln s_fam(n)]   joy, for life
       - A(gamma, 18) lambda p_food                                        one more mouth, 18 years
       + sum_parents A(gamma, 13) [U*(t + c0/2) - U*(t)]                   care: best utility lost, 13 years
  with A(gamma, T) = (1 - gamma^T)/(1 - gamma): a child is a durable good (present values).
  times [t - t_last >= birth_gap]: never two births of a mother closer than that (D-021)
birth_mode = random: the old rule p_b * s_security^zeta.

READS: p.mother, p.partner, p.sex, p.birth_day, p.traits, p.genome, p.S, p.care, p.hh, hh.m, hh.lam
WRITES: new persons (genome, traits, parents, household), events
"""
import numpy as np

from .. import genetics
from .. import households as Hh
from ..state import T
from .labor import best_utility
from .weights import family_satisfaction, need_weights, security_satisfaction


def annuity(gamma, years):
    """A(gamma, T) = (1 - gamma^T) / (1 - gamma): discounted number of years (A12)."""
    years = np.maximum(np.asarray(years, float), 0.0)
    return (1.0 - gamma ** years) / (1.0 - gamma)


def birth_utility_terms(cfg, lam, p_food, n_children, delta, traits, S, age, care, edu=None):
    """The three present-value terms of dU (A12): joy of one more child (both parents, for life),
    food cost (18 years), care cost (13 years: best utility lost). Per-parent arrays have a leading
    axis of 2 (row 0 = mother, row 1 = father); lam has shape (n,). Pure function."""
    eps = cfg.needs.eps
    ec, fc = cfg.effort, cfg.family
    n = lam.size
    joy_pv = np.zeros(n)
    care_pv = np.zeros(n)
    gammas = []
    for r in range(2):
        gamma = ec.gamma_min + (ec.gamma_max - ec.gamma_min) * traits[r][:, T["P"]]
        gammas.append(gamma)
        om = need_weights(cfg, traits[r], delta[r], np.ones(n, bool))
        joy = om["fam"] * (np.log(family_satisfaction(cfg, n_children[r] + 1) + eps)
                           - np.log(family_satisfaction(cfg, n_children[r]) + eps))
        loads = np.column_stack([care[r], care[r] + cfg.care.c0 / 2.0])
        U = best_utility(cfg, lam, S[r], traits[r], age[r], delta[r], loads, age[r] < cfg.life.R,
                         None if edu is None else edu[r])
        joy_pv += annuity(gamma, fc.life_horizon - age[r]) * joy
        care_pv += annuity(gamma, cfg.care.a_care) * (U[:, 1] - U[:, 0])
    food_pv = annuity(0.5 * (gammas[0] + gammas[1]), cfg.life.adult_age) * lam * p_food
    return joy_pv, food_pv, care_pv


def birth_utility(cfg, lam, p_food, n_children, delta, traits, S, age, care, edu=None):
    """dU of one more child for couples, in present value (A12): joy - food + care (care <= 0).
    Joy lasts the parents' life, food 18 years, care 13 years; each parent re-optimizes effort, so
    the care cost is the loss of their best utility U*(t + c0/2) - U*(t). Pure function."""
    joy, food, care_cost = birth_utility_terms(cfg, lam, p_food, n_children, delta, traits, S, age, care, edu)
    return joy - food + care_cost


def birth_probability(cfg, dU):
    """Daily probability of a birth given dU (A12)."""
    fc = cfg.family
    return fc.p_max / 365.0 / (1.0 + np.exp(np.clip(-dU / fc.s_b, -50.0, 50.0)))


def rested(w, women):
    """Which women had no birth in the last birth_gap days (A12, D-021)? The baby may have died since."""
    gap = w.cfg.family.get("birth_gap", 0)        # absent = a config of v1.7 or older
    if gap <= 0:
        return np.ones(women.size, bool)
    p = w.st.p
    recent = p.birth_day[:p.n] > w.day - gap
    return ~np.isin(women, p.mother[:p.n][recent])


def run(w):
    p, hh, cfg = w.st.p, w.st.hh, w.cfg
    fc = cfg.family
    ids = w.alive
    age = w.age(ids)
    women = ids[(p.sex[ids] == 0) & (p.partner[ids] >= 0)
                & (age >= fc.birth_age_min) & (age <= fc.birth_age_max)]
    women = women[rested(w, women)]
    if women.size == 0:
        return
    if fc.birth_mode == "decision":
        men = p.partner[women]
        par = np.vstack([women, men])
        n_c = Hh.living_children(w.st)
        dU = birth_utility(cfg, hh.lam[p.hh[women]], w.p_food, n_c[par],
                           genetics.desire(p.genome[par.ravel()]).reshape(par.shape),
                           p.traits[par], p.S[par], w.age(par.ravel()).reshape(par.shape), p.care[par],
                           p.edu[par])
        prob = birth_probability(cfg, dU)
    else:
        prob = fc.p_b / 365.0
        if fc.zeta != 0:
            hid = p.hh[women]
            n = np.bincount(p.hh[ids], minlength=hh.n).astype(float)[hid]
            s_s = security_satisfaction(cfg, hh.m[hid] / n, w.p_food)
            prob = prob * s_s ** fc.zeta
    mothers = women[w.luck.chance("birth", women) < prob]
    if mothers.size == 0:
        return
    fathers = p.partner[mothers]
    kids = p.add(mothers.size)
    p.alive[kids] = True
    p.birth_day[kids] = w.day
    p.mother[kids] = mothers
    w.luck.born(kids, mothers)
    p.sex[kids] = (w.luck.chance("sex", kids) < 0.5).astype(np.int8)
    p.father[kids] = fathers
    p.hh[kids] = p.hh[mothers]
    p.home[kids] = True
    p.genome[kids] = w.luck.genomes(cfg, kids, p.genome[mothers], p.genome[fathers])
    p.traits[kids] = genetics.traits_of(p.genome[kids])
    for k, mo, fa in zip(kids, mothers, fathers):
        w.event("birth", k, mo, float(fa), "")
    w.today["births"] += int(kids.size)
