"""Pairing: the love market (MODEL.md A11), or the old random placeholder (A8, love.mode = random).

Market: every single adult searches with daily probability p_search/365 and meets n_meet random
singles of the other sex. Attraction of i for j:
  A_ij = b_age z(age_j) + b_gap |age_i - age_j|/10 + b_wealth z(ln(1+m_j)) + b_wage z(w_j)
  (m_j = wealth per member = (money + p_comfort K) / n)
         + b_happy z(H_j) + b_similar z(c_ij) + eps_ij,    eps_ij ~ N(0, 1)
with the b's and the pickiness theta taken from i's genes. A couple forms if A_ij > theta_i and
A_ji > theta_j; the searcher takes the accepted candidate it likes most.

READS: p.partner, p.sex, p.birth_day, p.hh, p.genome, p.traits, p.wage, p.H, hh.m
WRITES: p.partner, households (merge), events, pairs log
"""
import numpy as np

from .. import households as H
from ..state import GI

PREF = ("b_age", "b_gap", "b_wealth", "b_wage", "b_happy", "b_similar")


def standardize(x: np.ndarray) -> tuple[float, float]:
    """Mean and s.d. used to standardize a feature among today's singles."""
    sd = float(x.std())
    return float(x.mean()), (sd if sd > 1e-9 else 1.0)


def attraction(genes_i: np.ndarray, age_i: float, traits_i: np.ndarray,
               zfeat_j: np.ndarray, age_j: np.ndarray, traits_j: np.ndarray,
               sim_mu: float, sim_sd: float, noise: np.ndarray) -> np.ndarray:
    """A_ij for one person i (genome row genes_i) and candidates j (pure function, A11).

    zfeat_j: (k, 4) standardized [age, ln(1+money per member), wage, happiness] of the candidates.
    """
    b = {name: genes_i[GI[name]] for name in PREF}
    c = 1.0 - np.abs(traits_j - traits_i).mean(axis=1)
    return (b["b_age"] * zfeat_j[:, 0]
            + b["b_gap"] * np.abs(age_i - age_j) / 10.0
            + b["b_wealth"] * zfeat_j[:, 1]
            + b["b_wage"] * zfeat_j[:, 2]
            + b["b_happy"] * zfeat_j[:, 3]
            + b["b_similar"] * (c - sim_mu) / sim_sd
            + noise)


def choose(rng, i, cands, genome, age, traits, zfeat, sim_mu, sim_sd):
    """Index (into cands) of the partner i ends up with, or -1. Two-sided acceptance (A11)."""
    return choose_with((rng.normal(size=cands.size), rng.normal(size=cands.size)), i, cands, genome, age, traits,
                       zfeat, sim_mu, sim_sd)


def choose_with(tastes, i, cands, genome, age, traits, zfeat, sim_mu, sim_sd):
    """choose() with the noise given: (of i for each candidate, of each candidate for i)."""
    if cands.size == 0:
        return -1
    out, back = tastes
    a_ij = attraction(genome[i], age[i], traits[i], zfeat[cands], age[cands], traits[cands],
                      sim_mu, sim_sd, out)
    a_ji = np.array([attraction(genome[j], age[j], traits[j], zfeat[i][None, :], age[i:i + 1],
                                traits[i:i + 1], sim_mu, sim_sd, back[n:n + 1])[0] for n, j in enumerate(cands)])
    ok = (a_ij > genome[i, GI["theta"]]) & (a_ji > genome[cands, GI["theta"]])
    if not ok.any():
        return -1
    return int(np.flatnonzero(ok)[np.argmax(a_ij[ok])])


def _form_couple(w, a, b, age, money_pc, sim):
    p = w.st.p
    p.partner[a] = b
    p.partner[b] = a
    if p.hh[a] != p.hh[b]:
        H.merge(w.st, int(p.hh[a]), int(p.hh[b]))
    w.event("pair", a, b, 0.0, "")
    w.log.pair({"day": w.day, "a": int(a), "b": int(b), "sex_a": int(p.sex[a]),
                "age_a": float(age[0]), "age_b": float(age[1]),
                "wage_a": float(p.wage[a]), "wage_b": float(p.wage[b]),
                "wealth_a": float(money_pc[0]), "wealth_b": float(money_pc[1]),
                "H_a": float(p.H[a]), "H_b": float(p.H[b]), "similarity": float(sim)})


def run(w):
    if w.cfg.love.mode == "random":
        return run_random(w)
    p, hh, cfg = w.st.p, w.st.hh, w.cfg
    lc = cfg.love
    ids = w.alive
    age_all = w.age(ids)
    single = ids[(p.partner[ids] < 0) & (age_all >= lc.age_min) & (age_all <= lc.age_max)
                 & ~p.home[ids]]                                   # students living at home: not yet
    if single.size < 2:
        return
    seekers = single[w.luck.chance("search", single) < lc.p_search / 365.0]
    if seekers.size == 0:
        return
    # what people perceive, standardized among today's singles
    n_hh = np.bincount(p.hh[ids], minlength=hh.n).astype(float)
    age = np.zeros(p.n)
    age[single] = w.age(single)
    money_pc = np.zeros(p.n)          # wealth per member: money + possessions (A11)
    money_pc[single] = (hh.m[p.hh[single]] + cfg.prices.p_comfort * hh.K[p.hh[single]]) / n_hh[p.hh[single]]
    raw = np.column_stack([age[single], np.log1p(money_pc[single]), p.wage[single], p.H[single]])
    zfeat = np.zeros((p.n, 4))
    for k in range(4):
        mu, sd = standardize(raw[:, k])
        zfeat[single, k] = (raw[:, k] - mu) / sd
    for a in w.luck.order(seekers):
        if p.partner[a] >= 0:
            continue                                   # chosen by someone earlier today
        pool = single[(p.sex[single] != p.sex[a]) & (p.partner[single] < 0)]
        if pool.size == 0:
            continue
        cands = w.luck.meet(a, pool, min(lc.n_meet, pool.size))
        k = choose_with(w.luck.tastes(a, cands), a, cands, p.genome, age, p.traits, zfeat, w.sim_mu, w.sim_sd)
        if k < 0:
            continue
        b = int(cands[k])
        sim = 1.0 - np.abs(p.traits[a] - p.traits[b]).mean()
        _form_couple(w, a, b, (age[a], age[b]), (money_pc[a], money_pc[b]), sim)


def run_random(w):
    """Old placeholder (A8): uniform random partner of the other sex, ages 18..pair_age_max."""
    p, hh, cfg = w.st.p, w.st.hh, w.cfg
    fc = cfg.family
    ids = w.alive
    age_all = w.age(ids)
    single = ids[(p.partner[ids] < 0) & (age_all >= cfg.life.adult_age) & (age_all <= fc.pair_age_max)
                 & ~p.home[ids]]
    seekers = single[w.luck.chance("search", single) < fc.p_pair / 365.0]
    if seekers.size == 0:
        return
    n_hh = np.bincount(p.hh[ids], minlength=hh.n).astype(float)
    for a in w.luck.order(seekers):
        if p.partner[a] >= 0:
            continue
        pool = single[(p.sex[single] != p.sex[a]) & (p.partner[single] < 0)]
        if pool.size == 0:
            continue
        b = w.luck.pick("meet", a, pool)
        ages = w.age(np.array([a, b]))
        mpc = (hh.m[p.hh[[a, b]]] + cfg.prices.p_comfort * hh.K[p.hh[[a, b]]]) / n_hh[p.hh[[a, b]]]
        sim = 1.0 - np.abs(p.traits[a] - p.traits[b]).mean()
        _form_couple(w, a, b, ages, mpc, sim)
