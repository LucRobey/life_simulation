"""Education bought by parents (MODEL.md A14).

Each day: (1) school years end on their anniversary: pass with probability sigmoid((I - I_th)/s_pass),
a failed year ends schooling; a passed final year completes the level; (2) parents decide at 15
(secondary) and at 18 if secondary was completed (higher), with probability sigmoid(dU / s_e),
  dU = alpha_bar * lam_bar * kappa_E w0 e_bar * A(gamma, R - a_E)       child's extra wage
       - lam * c_E * A(gamma, T_E)                                       tuition
       - [E=2] alpha_bar * lam_bar * w_child * A(gamma, T_2)            wage not earned while studying;
(3) tuition is paid from the household's money; if it cannot be paid, the students drop out.

READS: p.birth_day, p.home, p.school, p.school_day, p.edu, p.traits, p.genome, p.hh, hh.lam, hh.m
WRITES: p.school, p.school_day, p.edu, hh.m, hh.acc_tuition, ledger(tuition), events
"""
import numpy as np

from .. import genetics, hall
from ..state import T
from .labor import wage


def annuity(gamma, years):
    years = np.maximum(np.asarray(years, float), 0.0)
    return (1.0 - gamma ** years) / (1.0 - gamma)


def pass_probability(cfg, intelligence):
    ed = cfg.education
    return 1.0 / (1.0 + np.exp(-(np.asarray(intelligence, float) - ed.I_th) / ed.s_pass))


def enrol_utility(cfg, level, lam, lam_bar, alpha_bar, gamma_bar):
    """dU of enrolling a child in `level` (1 or 2) for the parents' household (A14). Pure function."""
    ed, ec = cfg.education, cfg.economy
    w0 = ec.Phi * cfg.prices.p_food
    start_age = ed.age1 + ed.T1 if level == 1 else ed.age2 + ed.T2
    T_E = ed.T1 if level == 1 else ed.T2
    c_E = ed.c1 if level == 1 else ed.c2
    gain = alpha_bar * lam_bar * ed.kappa_E * w0 * ed.e_bar * annuity(gamma_bar, cfg.life.R - start_age)
    tuition = lam * c_E * annuity(gamma_bar, T_E)
    forgone = 0.0
    if level == 2:
        w_child = wage(cfg, cfg.skill.S0 + ed.s_E, 1, 1.0) * ed.e_bar   # full-effort wage x mean effort factor
        forgone = alpha_bar * lam_bar * w_child * annuity(gamma_bar, ed.T2)
    keep = hall.keep(cfg)                                          # wages are taxed (A16), tuition is not
    return keep * gain - tuition - keep * forgone


def _parents_terms(w, kids):
    """alpha_bar, gamma_bar of the adults of each kid's household (adults other than the kid)."""
    p, cfg = w.st.p, w.cfg
    ec = cfg.effort
    ids = w.alive
    adult = ids[w.age(ids) >= cfg.life.adult_age]
    adult = adult[~np.isin(adult, kids)]
    n = np.bincount(p.hh[adult], minlength=w.st.hh.n).astype(float)
    a_sum = np.bincount(p.hh[adult], weights=genetics.altruism(p.genome[adult]), minlength=w.st.hh.n)
    gam = ec.gamma_min + (ec.gamma_max - ec.gamma_min) * p.traits[adult, T["P"]]
    g_sum = np.bincount(p.hh[adult], weights=gam, minlength=w.st.hh.n)
    h = p.hh[kids]
    has = n[h] > 0
    alpha_bar = np.where(has, a_sum[h] / np.maximum(n[h], 1), 0.0)
    gamma_bar = np.where(has, g_sum[h] / np.maximum(n[h], 1), 0.95)
    return alpha_bar, gamma_bar


def run(w):
    if not w.cfg.education.enabled:
        return
    p, hh, cfg = w.st.p, w.st.hh, w.cfg
    ed = cfg.education
    ids = w.alive
    days_old = w.day - p.birth_day[ids]

    # (1) end of school years
    st = ids[p.school[ids] > 0]
    if st.size:
        elapsed = w.day - p.school_day[st]
        due = st[(elapsed > 0) & (elapsed % 365 == 0)]
        if due.size:
            passed = w.luck.chance("school_pass", due) < pass_probability(cfg, p.traits[due, T["I"]])
            years = (w.day - p.school_day[due]) // 365
            length = np.where(p.school[due] == 1, ed.T1, ed.T2)
            for i, ok, yrs, L in zip(due, passed, years, length):
                if not ok:
                    w.event("school_fail", i, -1, float(p.school[i]), "")
                    p.school[i] = 0
                elif yrs >= L:
                    p.edu[i] = p.school[i]
                    w.event("school_done", i, -1, float(p.school[i]), "")
                    p.school[i] = 0

    # (2) enrolment decisions at 15 (secondary) and 18 (higher)
    home = p.home[ids] & (p.school[ids] == 0)
    cand1 = ids[home & (days_old == ed.age1 * 365)]
    cand2 = ids[home & (days_old == ed.age2 * 365) & (p.edu[ids] == 1)]
    if cand1.size or cand2.size:
        working = ids[(w.age(ids) >= cfg.life.adult_age) & (w.age(ids) < cfg.life.R) & (p.school[ids] == 0)]
        lam_bar = float(np.median(hh.lam[np.unique(p.hh[working])])) if working.size else 0.1
        for level, cands in ((1, cand1), (2, cand2)):
            if cands.size == 0:
                continue
            a_bar, g_bar = _parents_terms(w, cands)
            dU = enrol_utility(cfg, level, hh.lam[p.hh[cands]], lam_bar, a_bar, g_bar)
            go = w.luck.chance("school_enrol", cands) < 1.0 / (1.0 + np.exp(np.clip(-dU / ed.s_e, -50, 50)))
            for i in cands[go]:
                p.school[i] = level
                p.school_day[i] = w.day
                w.event("school_start", i, -1, float(level), "")

    # (3) tuition (credit constraint: no loans)
    st = ids[p.school[ids] > 0]
    if st.size:
        cost = np.where(p.school[st] == 1, ed.c1, ed.c2) * cfg.prices.p_food
        due = np.bincount(p.hh[st], weights=cost, minlength=hh.n)
        broke = due > hh.m[: hh.n] + 1e-12
        drop = st[broke[p.hh[st]]]
        for i in drop:
            w.event("school_dropout", i, -1, float(p.school[i]), "")
            p.school[i] = 0
        pay = np.where(broke, 0.0, due)
        hh.m[: hh.n] -= pay
        hh.acc_tuition[: hh.n] += pay
        w.ledger.flow("tuition", -pay.sum())
