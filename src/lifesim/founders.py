"""Initial conditions: who lives in the world on day 0 (MODEL.md A1, decision D-014).

mode "young":  N0 single adults aged 18-40, each alone with m0 (the v1 start).
mode "stable": ages from the stationary population c(a) ~ S(a) (Gompertz survival), couples of
               close ages, children attached to plausible parents with inherited genes. Everyone is
               still equal: m0 coins and K_pc possessions per person, skill S_f per adult, no education.
These are initial conditions only: no behaviour rule is involved.
"""
from __future__ import annotations

import numpy as np

from . import genetics
from . import households as H


def stationary_ages(rng, cfg, n: int) -> np.ndarray:
    """n ages drawn from c(a) ~ S(a) on [0, a_max): integer year by S, uniform within the year."""
    mc = cfg.mortality
    a = np.arange(cfg.founders.a_max)
    S = np.exp(-(mc.a_G / mc.b_G) * (np.exp(mc.b_G * a) - 1.0))
    years = rng.choice(a, size=n, p=S / S.sum())
    return years + rng.random(n)


def _make_people(w, ages, sex):
    p = w.st.p
    n = ages.size
    ids = p.add(n)
    p.alive[ids] = True
    p.sex[ids] = sex
    p.birth_day[ids] = -np.round(ages * 365).astype(np.int64)
    return ids


def found_young(w):
    cfg, rng = w.cfg, w.rng
    n0 = cfg.sim.n0
    sex = (rng.random(n0) < 0.5).astype(np.int8)
    ages = rng.uniform(cfg.life.adult_age, 40.0, n0)
    ids = _make_people(w, ages, sex)
    p = w.st.p
    p.genome[ids] = genetics.founder_genomes(rng, cfg, n0)
    p.traits[ids] = genetics.traits_of(p.genome[ids])
    p.S[ids] = cfg.skill.S0
    p.hh[ids] = H.new_households(w.st, n0, m=cfg.economy.m0, lam=cfg.solver.lambda_init)
    return ids


def found_stable(w):
    cfg, rng = w.cfg, w.rng
    fc = cfg.founders
    n0 = cfg.sim.n0
    ages = stationary_ages(rng, cfg, n0)
    sex = (rng.random(n0) < 0.5).astype(np.int8)
    ids = _make_people(w, ages, sex)
    p = w.st.p
    adult = ages >= cfg.life.adult_age
    # genes: adults drawn like founders; children inherit later from their parents
    p.genome[ids] = genetics.founder_genomes(rng, cfg, n0)

    # --- couples: women in the couple age range pick the closest-aged single man (+ a random gap)
    in_range = (ages >= fc.couple_age_min) & (ages <= fc.couple_age_max)
    women = np.flatnonzero(in_range & (sex == 0))
    men = list(np.flatnonzero(in_range & (sex == 1)))
    partner = -np.ones(n0, dtype=np.int64)
    for wi in rng.permutation(women):
        if not men or rng.random() >= fc.couple_share:
            continue
        target = ages[wi] + rng.normal(fc.gap_mean, fc.gap_sd)
        k = int(np.argmin(np.abs(ages[men] - target)))
        mi = men.pop(k)
        partner[wi], partner[mi] = mi, wi

    # --- households: one per couple or single adult
    hh_of = -np.ones(n0, dtype=np.int64)
    adults = np.flatnonzero(adult)
    for i in adults:
        if hh_of[i] >= 0:
            continue
        hid = int(H.new_households(w.st, 1, m=0.0, lam=cfg.solver.lambda_init)[0])
        hh_of[i] = hid
        if partner[i] >= 0:
            hh_of[partner[i]] = hid

    # --- children: attach to a couple (mother 20-42 at birth), else a single adult 20-50 older,
    #     else any adult 18+ years older
    kids_of = np.zeros(n0, dtype=np.int64)              # children counted per couple (by woman)
    young_of = np.zeros(n0, dtype=np.int64)             # of which under a_care (need care)
    from .state import T as TI
    traits0 = genetics.traits_of(p.genome[ids])
    k_of = cfg.needs.k0 * (1.5 - traits0[:, TI["D"]]) * cfg.needs.f_work / cfg.needs.r_rest
    w0 = cfg.economy.Phi * cfg.prices.p_food

    def viable(m_, child_age):
        """Can the couple feed itself + its children with this one added (A12 constraints)?"""
        young = young_of[m_] + (child_age < cfg.care.a_care)
        t = cfg.care.c0 * young / 2.0                     # care split equally
        income = 0.0
        for par in (m_, partner[m_]):
            if ages[par] >= cfg.life.R:
                income += cfg.economy.pension * cfg.economy.Phi * cfg.prices.p_food
                continue
            e_max = np.clip(1.0 / k_of[par] - t, 0.0, 1.0)
            income += w0 * (1.0 + cfg.economy.kappa_S * fc.skill) * (0.5 + 0.5 * e_max)
        return income >= cfg.prices.p_food * (2 + kids_of[m_] + 1)
    mother = -np.ones(n0, dtype=np.int64)
    father = -np.ones(n0, dtype=np.int64)
    fam = cfg.family
    couple_women = np.flatnonzero((partner >= 0) & (sex == 0))
    singles = np.flatnonzero(adult & (partner < 0))
    for c in rng.permutation(np.flatnonzero(~adult)):
        gap_w = ages[couple_women] - ages[c]
        ok = couple_women[(gap_w >= fam.birth_age_min) & (gap_w <= fam.birth_age_max)
                          & (kids_of[couple_women] < fc.max_kids)]
        ok = np.array([m_ for m_ in ok if viable(m_, ages[c])], dtype=np.int64)
        if ok.size:
            m_ = int(rng.choice(ok))
            mother[c], father[c] = m_, int(partner[m_])
            kids_of[m_] += 1
            young_of[m_] += ages[c] < cfg.care.a_care
            hh_of[c] = hh_of[m_]
            continue
        gap_s = ages[singles] - ages[c]
        ok = singles[(gap_s >= fam.birth_age_min) & (gap_s <= 50)]
        if ok.size == 0:
            ok = adults[ages[adults] - ages[c] >= cfg.life.adult_age]
        if ok.size == 0:
            ok = adults
        par = int(rng.choice(ok))
        if sex[par] == 0:
            mother[c] = par
        else:
            father[c] = par
        hh_of[c] = hh_of[par]

    kids = np.flatnonzero(~adult)
    if kids.size:
        gm = np.where((mother[kids] >= 0)[:, None], p.genome[ids[np.maximum(mother[kids], 0)]],
                      p.genome[ids[np.maximum(father[kids], 0)]])
        gf = np.where((father[kids] >= 0)[:, None], p.genome[ids[np.maximum(father[kids], 0)]], gm)
        p.genome[ids[kids]] = genetics.inherit(rng, cfg, gm, gf)

    p.traits[ids] = genetics.traits_of(p.genome[ids])
    p.partner[ids] = np.where(partner >= 0, ids[np.maximum(partner, 0)], -1)
    p.mother[ids] = np.where(mother >= 0, ids[np.maximum(mother, 0)], -1)
    p.father[ids] = np.where(father >= 0, ids[np.maximum(father, 0)], -1)
    p.hh[ids] = hh_of
    p.home[ids[kids]] = True
    p.S[ids[adults]] = fc.skill          # equal for all adults: the long-run mean skill of workers
    # the same endowment per person (children included): money m0 and possessions K_f
    n_mem = np.bincount(hh_of, minlength=w.st.hh.n).astype(float)
    w.st.hh.m[: w.st.hh.n] += cfg.economy.m0 * n_mem
    w.st.hh.K[: w.st.hh.n] += fc.K_pc * n_mem
    w.st.hh.a[: w.st.hh.n] = np.where(n_mem > 0, fc.K_pc, 0.0)
    for i in np.flatnonzero((partner >= 0) & (sex == 0)):
        w.event("pair", ids[i], ids[partner[i]], 0.0, "founder")
    return ids


def found(w):
    """Create the founding population according to founders.mode; returns the founders' ids."""
    mode = w.cfg.founders.mode if "founders" in w.cfg else "young"
    return found_stable(w) if mode == "stable" else found_young(w)
