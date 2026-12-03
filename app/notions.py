"""The notion registry (docs/APP.md 8.5): structured facts about each rule, never explanations.

The words live in the docs: each notion points at its MODEL.md (or ANALYSIS.md) section, whose
"Terms (<id>)" list gives one sentence per symbol of the equation (what the teacher says).
A notion's curve calls the system's own pure function: the app never re-implements the model.

Entry fields:
  id, title, topic, section (file, heading prefix), line (one sentence for the meadow),
  equation (LaTeX; each term wrapped by t(key, tex) so the page can point at it),
  terms {key: symbol in the Terms list}, inputs / outputs (variables of VARS),
  systems (modules of src/lifesim/systems whose READS / WRITES must contain them),
  params [Param] (config keys, slider ranges), states [State] (a person's or household's state),
  curves {view: function(cfg, values) -> board}, person(row, cfg) -> what a real person sets.
A board is {"x": [...], "xlabel", "ylabel", "series": [{"label", "y": [...]}], "xlog", "ymax", "lines"}.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from . import ROOT

from lifesim import genetics  # noqa: E402  (src/ is on the path, see app/__init__.py)
from lifesim.config import load as load_config  # noqa: E402
from lifesim.state import GI, T  # noqa: E402
from lifesim.systems import births, education, labor, market, mortality, pairing  # noqa: E402
from lifesim.systems.happiness import happiness, satisfactions  # noqa: E402
from lifesim.systems.weights import security_satisfaction  # noqa: E402

DEFAULT_CONFIG = ROOT / "config" / "default.yaml"
TOPICS = ["money", "body", "mind", "family", "learning", "genes"]
TOPIC_TITLES = {"money": "Money", "body": "Body", "mind": "Mind", "family": "Family",
                "learning": "Learning", "genes": "Genes"}

# Variables that flow between rules, and how each is written in the systems' READS / WRITES lines.
VARS = {
    "hunger": ["p.h"], "fatigue": ["p.F"], "possessions": ["hh.K"], "aspiration": ["hh.a"],
    "money": ["hh.m"], "lambda": ["hh.lam"], "price": ["w.p_food"], "effort": ["p.e"],
    "wage": ["p.wage"], "skill": ["p.S"], "happiness": ["p.H"], "care": ["p.care"],
    "couple": ["p.partner"], "population": ["p.alive", "new persons", "number of living people"],
    "genome": ["p.genome", "new persons"], "traits": ["p.traits"], "diploma": ["p.edu"],
}
VAR_TITLES = {"lambda": "value of money", "price": "food price", "couple": "couples",
              "diploma": "diplomas", "population": "population"}


def t(key: str, tex: str) -> str:
    """A term of an equation the page can point at (KaTeX \\htmlData)."""
    return rf"\htmlData{{t={key}}}{{{tex}}}"


@dataclass
class Param:
    key: str          # config key, e.g. "needs.f_work"
    symbol: str
    lo: float
    hi: float
    log: bool = False


@dataclass
class State:
    key: str
    symbol: str
    label: str
    value: float
    lo: float
    hi: float
    log: bool = False


@dataclass
class Notion:
    id: str
    title: str
    topic: str
    section: tuple
    line: str
    equation: str
    terms: dict
    inputs: list
    outputs: list
    systems: list = field(default_factory=list)
    params: list = field(default_factory=list)
    states: list = field(default_factory=list)
    curves: dict = field(default_factory=dict)      # view name -> function(cfg, values)
    person: object = None                          # function(row, cfg) -> {"states", "x", "view", "say"}
    later: str = ""                                # why there is no curve yet


# ------------------------------------------------------------------ helpers
def cfg_with(values: dict | None = None, base=None):
    """The default config (or base) with slider values of config keys put in."""
    cfg = (base or load_config(DEFAULT_CONFIG)).copy()
    for key, v in (values or {}).items():
        if "." in key:
            node = cfg
            *parents, leaf = key.split(".")
            for p in parents:
                node = node[p]
            node[leaf] = float(v)
    return cfg


def traits(n=1, **kw):
    """n rows of traits, every trait 0.5 unless given (I=0.7, D=0.3, ...)."""
    tr = np.full((n, len(T)), 0.5)
    for k, v in kw.items():
        tr[:, T[k]] = v
    return tr


def clean(a):
    """A list for JSON: -inf / nan -> None."""
    return [None if not np.isfinite(v) else float(v) for v in np.asarray(a, float)]


def board(x, series, xlabel, ylabel, **kw):
    out = {"x": clean(x), "xlabel": xlabel, "ylabel": ylabel,
           "series": [{"label": lab, "y": clean(y)} for lab, y in series]}
    out.update(kw)
    return out


def S(v, key, default):
    return float(v.get(key, default))


# ------------------------------------------------------------------ curves (each calls the model)
def fatigue_curve(cfg, v):
    e = np.linspace(0, 1, 101)
    k = cfg.needs.k0 * (1.5 - S(v, "D", 0.5))
    F = labor.fatigue_star(cfg, k, e, S(v, "t", 0.0))
    return board(e, [("steady fatigue F*", F)], "paid effort e", "fatigue F*", ymax=1.5,
                 lines=[{"y": 1.0, "label": "exhausted: not sustainable"}])


def effort_curve(cfg, v):
    grid = np.linspace(0, 1, int(cfg.effort.n_levels))
    tr = traits(1, D=S(v, "D", 0.5), G=S(v, "G", 0.5))
    U = labor.effort_utilities(cfg, np.array([S(v, "lam", 0.1)]), np.array([S(v, "S", 0.5)]), tr,
                               np.array([S(v, "age", 35)]), grid, care=np.array([S(v, "t", 0.0)]))[0]
    z = cfg.effort.beta_e * (U - np.max(U))          # the softmax of the work system (A6)
    p = np.where(np.isfinite(z), np.exp(np.where(np.isfinite(z), z, 0)), 0.0)
    p = p / p.sum()
    return board(grid, [("chance of choosing this effort", p)], "effort e", "probability", ymax=1.0, bars=True)


def happiness_curve(cfg, v):
    s_h = np.linspace(0, 1, 101)
    n = s_h.size
    tr = traits(n, A=S(v, "A", 0.5), G=S(v, "G", 0.5))
    H = happiness(cfg, tr, np.full(n, S(v, "e", 0.5)), s_h, np.full(n, S(v, "sF", 0.7)),
                  np.full(n, S(v, "sc", 0.5)), np.full(n, S(v, "ss", 0.7)))
    return board(s_h, [("happiness H", H)], "food satisfaction s_h (the other needs fixed)", "H", ymax=1.2)


def comfort_curve(cfg, v):
    kappa = np.linspace(0, 1000, 201)
    one = np.zeros_like(kappa)
    s_c = satisfactions(cfg, one, one, kappa, S(v, "a", 200.0), one)[2]
    return board(kappa, [("comfort satisfaction s_c", s_c)], "possessions per member κ", "s_c", ymax=1.0,
                 lines=[{"y": 0.5, "label": "possessions = aspiration"}])


def security_curve(cfg, v):
    m = np.linspace(0, 200, 201)
    s_s = security_satisfaction(cfg, m, S(v, "p_food", 1.0))
    return board(m, [("security satisfaction s_s", s_s)], "money kept per member", "s_s", ymax=1.0)


def food_price_curve(cfg, v):
    N = np.linspace(0, 3000, 151)
    p = np.array([market.food_price(cfg, int(n)) for n in N])
    return board(N, [("food price", p)], "people alive N", "price of a day of food",
                 lines=[{"y": float(cfg.prices.p_food), "label": "base price p₀"}])


def mortality_curve(cfg, v):
    age = np.arange(0, 111)
    h = np.full(age.size, S(v, "h", 0.0))
    mu = mortality.hazard(cfg, age.astype(float), h)                # daily hazard
    p_year = 1 - np.exp(-365 * mu)
    surv = np.exp(-np.concatenate([[0.0], np.cumsum(365 * mu[:-1])]))
    med = int(np.argmax(surv < 0.5)) if (surv < 0.5).any() else None
    return board(age, [("chance of dying within the year", p_year), ("share still alive", surv)],
                 "age", "probability", ymax=1.0,
                 lines=[] if med is None else [{"x": med, "label": f"median age at death {med}"}])


def children_curve(cfg, v):
    lam = np.logspace(-2.5, 0.5, 61)
    n = lam.size
    two = lambda x: np.full((2, n), float(x))  # noqa: E731
    tr = np.stack([traits(n, P=S(v, "P", 0.5)), traits(n, P=S(v, "P", 0.5))])
    young = S(v, "young", 0)
    care = two(cfg.care.c0 * young / 2)
    dU = births.birth_utility(cfg, lam, S(v, "p_food", 1.4), two(round(S(v, "n", 0))), two(S(v, "delta", 0.5)),
                              tr, two(0.5), np.array([np.full(n, S(v, "age", 28.0)), np.full(n, S(v, "age", 28.0) + 2)]),
                              care)
    p = births.birth_probability(cfg, dU) * 365
    return board(lam, [("chance of a birth within a year", p)], "the household's value of money λ (poor →)",
                 "probability per year", xlog=True, ymax=float(cfg.family.p_max))


def school_pass_curve(cfg, v):
    I = np.linspace(0, 1, 101)
    return board(I, [("chance of passing a year", education.pass_probability(cfg, I))],
                 "intelligence I", "probability", ymax=1.0)


def school_enrol_curve(cfg, v):
    lam = np.logspace(-2.5, 0.5, 61)
    gamma = cfg.effort.gamma_min + (cfg.effort.gamma_max - cfg.effort.gamma_min) * S(v, "P", 0.5)
    out = []
    for level, name in ((1, "secondary"), (2, "higher")):
        dU = education.enrol_utility(cfg, level, lam, S(v, "lam_bar", 0.07), S(v, "alpha", 0.5), gamma)
        out.append((f"chance of enrolling: {name}", 1 / (1 + np.exp(-np.clip(dU / cfg.education.s_e, -50, 50)))))
    return board(lam, out, "the parents' value of money λ (poor →)", "probability", xlog=True, ymax=1.0)


def love_curve(cfg, v):
    z = np.linspace(-3, 3, 121)
    genes = np.zeros(len(GI))
    genes[GI["b_wealth"]] = S(v, "beta", 1.0)
    zfeat = np.zeros((z.size, 4))
    zfeat[:, 1] = z
    A0 = pairing.attraction(genes, 30.0, traits(1)[0], zfeat, np.full(z.size, 30.0), traits(z.size),
                            0.0, 1.0, np.zeros(z.size))       # attraction without chemistry
    theta = S(v, "theta", 0.0)
    p = np.array([0.5 * math.erfc((theta - a) / math.sqrt(2)) for a in A0])   # chemistry ε ~ N(0, 1)
    return board(z, [("chance that i accepts j", p)], "candidate's wealth, in standard deviations",
                 "probability", ymax=1.0)


def genes_trait_curve(cfg, v):
    g = np.linspace(-4, 4, 161)
    return board(g, [("trait T = σ(g)", genetics.sigmoid(g))], "gene g", "trait T", ymax=1.0)


def genes_child_curve(cfg, v):
    rng = np.random.default_rng(0)
    n = 20000
    gm, gf = np.full((n, 1), S(v, "gm", -1.0)), np.full((n, 1), S(v, "gf", 1.0))
    child = genetics.inherit(rng, cfg, gm, gf)[:, 0]
    edges = np.linspace(-3, 3, 121)
    hist, _ = np.histogram(child, bins=edges)
    x = 0.5 * (edges[1:] + edges[:-1])
    return board(x, [("share of children with this gene", hist / n)], "child's gene g", "share of children",
                 bars=True, note="20 000 children drawn by the model's own inherit()")


# ------------------------------------------------------------------ real people on the board
def sig(g):
    return float(1 / (1 + math.exp(-g)))


def who(r):
    return f"Person {int(r['id'])}, aged {int(r['age'])}"


def person_fatigue(r, cfg):
    return {"states": {"D": r["D"], "t": r["care_mean"]}, "x": r["effort_mean"],
            "say": f"{who(r)}: effort {r['effort_mean']:.2f}, discipline {r['D']:.2f}, care {r['care_mean']:.2f}."}


def person_effort(r, cfg):
    return {"states": {"lam": r["lambda_mean"], "S": r["skill"], "age": r["age"], "D": r["D"], "G": r["G"],
                       "t": r["care_mean"]}, "x": round(r["effort_mean"], 1),
            "say": f"{who(r)}: mean effort {r['effort_mean']:.2f} this year, λ = {r['lambda_mean']:.3f}, skill {r['skill']:.2f}."}


def person_comfort(r, cfg):
    return {"states": {"a": r["aspiration"]}, "x": r["K_pc"],
            "say": f"{who(r)}: possessions {r['K_pc']:.0f} per member, aspiration {r['aspiration']:.0f}."}


def person_security(r, cfg):
    return {"states": {}, "x": r["money_pc"], "say": f"{who(r)}: {r['money_pc']:.1f} coins kept per member."}


def person_mortality(r, cfg):
    return {"states": {"h": r["hunger_mean"]}, "x": r["age"],
            "say": f"{who(r)}: mean hunger {r['hunger_mean']:.2f} this year."}


def person_children(r, cfg):
    return {"states": {"delta": sig(r["g_d_child"]), "n": r["n_children"], "P": r["P"]}, "x": r["lambda_mean"],
            "say": f"{who(r)}: {int(r['n_children'])} {'child' if int(r['n_children']) == 1 else 'children'}, desire {sig(r['g_d_child']):.2f}, λ = {r['lambda_mean']:.3f}."}


def person_school(r, cfg):
    return {"view": "pass", "states": {}, "x": r["I"],
            "say": f"{who(r)}: intelligence {r['I']:.2f}, diploma level {int(r['edu'])}."}


def person_love(r, cfg):
    return {"states": {"beta": r["g_b_wealth"], "theta": r["g_theta"]}, "x": None,
            "say": f"{who(r)}: wealth gene β = {r['g_b_wealth']:.2f}, pickiness θ = {r['g_theta']:.2f}."}


def person_genes(r, cfg):
    return {"view": "trait", "states": {}, "x": r["g_I"],
            "say": f"{who(r)}: intelligence gene {r['g_I']:.2f}, so intelligence {r['I']:.2f}."}


# ------------------------------------------------------------------ the registry
P_, ST = Param, State
SEC = "docs/MODEL.md"

NOTIONS = [
    # ---- Money
    Notion("spending", "Spending and the value of money", "money", (SEC, "## A5."),
           "Each day a household splits its money between food, comfort and savings so that one more coin is worth the same everywhere: that worth is λ.",
           rf"\max \sum_i \ln {t('H', 'H_i')} \;\text{{s.t.}}\; {t('pf', 'p_{food}')} \sum_i {t('f', 'f_i')} + {t('pc', 'p_c')}\,{t('c', 'c')} + {t('mp', "m'")} = {t('M', 'M')} \;\Rightarrow\; {t('lam', r'\lambda')}",
           {"H": "H_i", "pf": "p_food", "f": "f_i", "pc": "p_c", "c": "c", "mp": "m'", "M": "M", "lam": "λ"},
           ["money", "possessions", "aspiration", "hunger", "traits", "price"], ["lambda", "possessions", "hunger", "money"],
           ["spending"], later="its curve needs a one-household version of the spending solver (M6)"),
    Notion("wage", "Wage", "money", (SEC, "## A6."),
           "The outside economy pays a wage that grows with skill, diplomas and effort.",
           rf"{t('w', 'w')} = {t('w0', 'w_0')}\,(1 + {t('kS', r'\kappa_S')} {t('S', 'S')} + {t('kE', r'\kappa_E')} {t('E', 'E')})(0.5 + 0.5\,{t('e', 'e')}),\quad {t('w0', 'w_0')} = {t('Phi', r'\Phi')}\, {t('p0', 'p_0')}",
           {"w": "w", "w0": "w₀", "kS": "κ_S", "S": "S", "kE": "κ_E", "E": "E", "e": "e", "Phi": "Φ", "p0": "p₀"},
           ["skill", "effort"], ["wage", "money"], ["work"], later="the wage is computed inside the work system; its pure function comes in M6"),
    Notion("security", "Security and savings", "money", (SEC, "## A4."),
           "Money kept feels like security, counted in days of food per member; with nothing saved one still feels half safe.",
           rf"{t('ss', 's_s')} = 1 - (1 - {t('sf', 's_{floor}')})\, e^{{-{t('m', 'm')} / ({t('n', 'n')}\, {t('mref', 'm_{ref}')})}},\quad {t('mref', 'm_{ref}')} = {t('Nsec', 'N_{sec}')}\, {t('pf', 'p_{food}')}",
           {"ss": "s_s", "sf": "s_floor", "m": "m", "n": "n", "mref": "m_ref", "Nsec": "N_sec", "pf": "p_food"},
           ["money", "price"], ["money"], ["spending"],
           params=[P_("needs.s_floor", "s_floor", 0, 1), P_("needs.N_sec", "N_sec", 1, 120)],
           states=[ST("p_food", "p_food", "food price today", 1.0, 0.2, 4.0)],
           curves={"main": security_curve}, person=person_security),
    Notion("mobility", "Inequality and mobility", "money", ("docs/ANALYSIS.md", "## Core metrics"),
           "Not a rule but a measure: how much a child's wealth fifth depends on the parents'.",
           rf"{t('P', 'P_{qr}')} = \Pr(\text{{child in fifth }} r \mid \text{{parents in }} q),\quad \text{{memory}} = {t('mem', r'-1/\ln \lambda_2')},\ {t('l2', r'\lambda_2')}",
           {"P": "P_qr", "mem": "−1 / ln λ₂", "l2": "λ₂"},
           ["money", "possessions"], [], [], later="mobility is measured on runs; its sheet comes with The years (M6, M10)"),
    # ---- Body
    Notion("hunger", "Hunger and food", "body", (SEC, "## A3."),
           "Hunger rises every day and food brings it down; missed days pile up as a deficit.",
           rf"{t('h', 'h')} \leftarrow \max\big(0,\ \min({t('hmax', 'h_{max}')}, {t('h', 'h')} + {t('rh', 'r_h')}) - {t('u', 'u')}\, {t('f', 'f')}\big)",
           {"h": "h", "hmax": "h_max", "rh": "r_h", "u": "u", "f": "f"},
           ["hunger"], ["hunger"], ["needs"], later="hunger's daily path needs a one-household test tube (M6, T6)"),
    Notion("fatigue", "Fatigue and rest", "body", (SEC, "## A3."),
           "Work and care tire, rest heals: a constant effort leads to a steady fatigue, and efforts that would exhaust are not allowed.",
           rf"{t('Fs', 'F^*')} = \frac{{{t('fw', 'f_{work}')}}}{{{t('rr', 'r_{rest}')}}}\; {t('k', 'k')}\,({t('e', 'e')} + {t('t', 't')}),\quad {t('k', 'k')} = {t('k0', 'k_0')}\,(1.5 - {t('D', 'D')})",
           {"Fs": "F*", "fw": "f_work", "rr": "r_rest", "k": "k", "e": "e", "t": "t", "k0": "k₀", "D": "D"},
           ["effort", "care", "traits"], ["fatigue"], ["work"],
           params=[P_("needs.f_work", "f_work", 0.01, 0.3), P_("needs.r_rest", "r_rest", 0.01, 0.3), P_("needs.k0", "k₀", 0.2, 2)],
           states=[ST("D", "D", "discipline", 0.5, 0, 1), ST("t", "t", "care load", 0.0, 0, 1)],
           curves={"main": fatigue_curve}, person=person_fatigue),
    Notion("mortality", "Mortality", "body", (SEC, "## A7."),
           "The risk of dying grows exponentially with age (Gompertz), and starving adds a large daily risk.",
           rf"{t('mu', r'\mu')} = \frac{{{t('aG', 'a_G')}\, e^{{{t('bG', 'b_G')}\, {t('a', 'a')}}}}}{{365}} + {t('ms', r'\mu_{starve}')}\,[{t('h', 'h')} \ge {t('hs', 'h_{starve}')}]",
           {"mu": "μ", "aG": "a_G", "bG": "b_G", "a": "a", "ms": "μ_starve", "h": "h", "hs": "h_starve"},
           ["hunger", "money"], ["population"], ["mortality"],
           params=[P_("mortality.a_G", "a_G", 1e-5, 1e-3, True), P_("mortality.b_G", "b_G", 0.03, 0.15), P_("mortality.mu_starve", "μ_starve", 0, 0.1)],
           states=[ST("h", "h", "hunger after eating", 0.0, 0, 1)],
           curves={"main": mortality_curve}, person=person_mortality),
    Notion("food_price", "Food price", "body", (SEC, "## A10."),
           "Land is limited: the more people, the dearer food, while wages stay anchored to the base price.",
           rf"{t('pf', 'p_{food}')} = {t('p0', 'p_0')} \left(\frac{{{t('N', 'N')}}}{{{t('Nref', 'N_{ref}')}}}\right)^{{{t('eta', r'\eta')}}}",
           {"pf": "p_food", "p0": "p₀", "N": "N", "Nref": "N_ref", "eta": "η"},
           ["population"], ["price"], ["market"],
           params=[P_("malthus.eta", "η", 0, 3), P_("malthus.N_ref", "N_ref", 100, 3000), P_("prices.p_food", "p₀", 0.2, 3)],
           curves={"main": food_price_curve}),
    # ---- Mind
    Notion("happiness", "Happiness", "mind", (SEC, "## A4."),
           "Happiness is a weighted geometric mean of how well each need is met, times the joy of work: one empty need drags everything down.",
           rf"{t('H', 'H')} = \exp\Big(\sum_k {t('om', r'\omega_k')} \ln({t('s', 's_k')} + {t('eps', r'\varepsilon')})\Big)\,(1 + {t('j', 'j')}\,{t('e', 'e')}),\quad {t('j', 'j')} = {t('j0', 'j_0')}\, {t('G', 'G')}",
           {"H": "H", "om": "ω_k", "s": "s_k", "eps": "ε", "j": "j", "e": "e", "j0": "j₀", "G": "G"},
           ["hunger", "fatigue", "effort", "care", "possessions", "aspiration", "money", "traits", "genome"], ["happiness"], ["happiness"],
           params=[P_("weights.w_h", "w_h", 0, 3), P_("weights.w_F", "w_F", 0, 3), P_("needs.eps", "ε", 0.001, 0.1, True), P_("effort.j0", "j₀", 0, 1)],
           states=[ST("sF", "s_F", "rest satisfaction", 0.7, 0, 1), ST("sc", "s_c", "comfort satisfaction", 0.5, 0, 1),
                   ST("ss", "s_s", "security satisfaction", 0.7, 0, 1), ST("e", "e", "effort", 0.5, 0, 1),
                   ST("G", "G", "engagement", 0.5, 0, 1), ST("A", "A", "ambition", 0.5, 0, 1)],
           curves={"main": happiness_curve}),
    Notion("comfort", "Comfort and aspiration", "mind", (SEC, "## A4."),
           "Possessions please relative to what one is used to, and one gets used to them: the hedonic treadmill.",
           rf"{t('sc', 's_c')} = \frac{{1 + {t('k', r'\kappa')}}}{{2 + {t('k', r'\kappa')} + {t('a', 'a')}}},\quad {t('a', 'a')} \leftarrow {t('a', 'a')} + {t('la', r'\lambda_a')}\,({t('k', r'\kappa')} - {t('a', 'a')})",
           {"sc": "s_c", "k": "κ", "a": "a", "la": "λ_a"},
           ["possessions", "traits"], ["aspiration"], ["aspiration"],
           states=[ST("a", "a", "aspiration", 200.0, 0, 1000)],
           curves={"main": comfort_curve}, person=person_comfort),
    # ---- Family
    Notion("love", "The love market", "family", (SEC, "## A11."),
           "Singles meet candidates and weigh each feature with their own genes; a couple forms only if both accept.",
           rf"{t('A', 'A_{ij}')} = \sum_x {t('b', r'\beta_{i,x}')}\, {t('z', 'z_x(j)')} + {t('eps', r'\varepsilon_{ij}')},\quad \text{{couple if }} {t('A', 'A_{ij}')} > {t('th', r'\theta_i')} \text{{ and }} A_{{ji}} > \theta_j",
           {"A": "A_ij", "b": "β_i,x", "z": "z_x(j)", "eps": "ε_ij", "th": "θ_i"},
           ["genome", "traits", "wage", "happiness", "money"], ["couple"], ["pairing"],
           states=[ST("beta", "β", "how much i cares about wealth", 1.0, -3, 3), ST("theta", "θ", "pickiness", 0.0, -3, 3)],
           curves={"main": love_curve}, person=person_love),
    Notion("children", "Children and care", "family", (SEC, "## A12."),
           "A child is a durable good: its joy lasts the parents' life, its food 18 years and its care 13; births follow that balance.",
           rf"{t('P', r'P_{birth}')} = \frac{{{t('pm', 'p_{max}')}}}{{365}}\, {t('sig', r'\sigma')}\!\left(\frac{{{t('dU', r'\Delta U')}}}{{{t('sb', 's_b')}}}\right),\quad {t('dU', r'\Delta U')} = \sum {t('A', r'A(\gamma,T)')}\, {t('om', r'\omega_{fam}')}\, {t('dl', r'\Delta \ln s_{fam}')} - A\,{t('food', r'\lambda\, p_{food}')} + \sum A\, {t('du', r'\Delta U^*')}",
           {"P": "P_birth", "pm": "p_max", "sig": "σ", "dU": "ΔU", "sb": "s_b", "A": "A(γ, T)", "om": "ω_fam",
            "dl": "Δ ln s_fam", "food": "λ p_food", "du": "ΔU*"},
           ["couple", "traits", "genome", "skill", "care", "money", "lambda"], ["population", "genome", "care"], ["births", "care"],
           params=[P_("family.p_max", "p_max", 0.05, 1), P_("family.s_b", "s_b", 0.1, 5), P_("family.w_f0", "w_f0", 0, 5)],
           states=[ST("delta", "δ", "desire for children", 0.5, 0, 1), ST("n", "n", "children already born", 0, 0, 6),
                   ST("young", "n<13", "children under 13 at home", 0, 0, 4), ST("P", "P", "patience", 0.5, 0, 1),
                   ST("p_food", "p_food", "food price today", 1.4, 0.2, 4.0), ST("age", "a", "mother's age", 28, 20, 42)],
           curves={"main": children_curve}, person=person_children),
    Notion("gifts", "Gifts and bequests", "family", (SEC, "## A13."),
           "Altruistic parents give their children a share when they leave home and keep more money as death comes closer.",
           rf"\text{{gift}} = {t('al', r'\bar\alpha')} \cdot {t('m', 'M / n')},\ {t('al', r'\bar\alpha')} \cdot {t('K', 'K / n')};\quad {t('mp', "m'")} \text{{ grows with }} {t('pi', r'\pi')}",
           {"al": "ᾱ", "m": "M / n", "K": "K / n", "pi": "π", "mp": "m'"},
           ["genome", "money", "possessions"], ["money", "possessions"], ["lifecycle"],
           later="gifts are handed over inside the life-cycle system; their pure function comes in M6"),
    # ---- Learning
    Notion("effort", "Work effort", "learning", (SEC, "## A6."),
           "Each worker picks the effort with the best mix of money, future skill, joy and fatigue: the poor value a coin more, so they work harder.",
           rf"{t('U', 'U(e)')} = {t('lam', r'\lambda')}\, {t('w', 'w(e)')} + \lambda\, {t('dw', r'\partial_S w')}\, {t('G', r'\Gamma')}\, {t('dS', r'\Delta S(e)')} + \ln(1 + {t('j', 'j')}\, e) + {t('oF', r'\omega_F')} \ln(1 - {t('Fs', 'F^*(e)')} + \varepsilon),\quad P(e) \propto e^{{{t('be', r'\beta_e')} U(e)}}",
           {"U": "U(e)", "lam": "λ", "w": "w(e)", "dw": "∂w/∂S", "G": "Γ", "dS": "ΔS(e)", "j": "j", "oF": "ω_F", "Fs": "F*(e)", "be": "β_e"},
           ["lambda", "skill", "traits", "care", "fatigue"], ["effort"], ["work"],
           params=[P_("effort.beta_e", "β_e", 5, 500, True), P_("economy.Phi", "Φ", 0.5, 5), P_("economy.kappa_S", "κ_S", 0, 3), P_("effort.j0", "j₀", 0, 1)],
           states=[ST("lam", "λ", "the household's value of money", 0.1, 0.003, 3, True), ST("S", "S", "skill", 0.5, 0, 1),
                   ST("age", "age", "age", 35, 18, 64), ST("D", "D", "discipline", 0.5, 0, 1), ST("G", "G", "engagement", 0.5, 0, 1),
                   ST("t", "t", "care load", 0.0, 0, 1)],
           curves={"main": effort_curve}, person=person_effort),
    Notion("skill", "Skill", "learning", (SEC, "## A6."),
           "Skill grows with effort and fades when one coasts: use it or lose it.",
           rf"\frac{{d{t('S', 'S')}}}{{dt}} = {t('L', 'L')}\, S^{{{t('al', r'\alpha')}}}\, {t('e', 'e')}\,(1 - S) - {t('dS', r'\delta_S')}\,(1 - e)\, S,\quad {t('L', 'L')} = {t('L0', 'L_0')}\,(0.5 + {t('I', 'I')})",
           {"S": "S", "L": "L", "al": "α", "e": "e", "dS": "δ_S", "L0": "L₀", "I": "I"},
           ["effort", "traits"], ["skill"], ["work"], later="skill's path over a career needs its pure function (M6)"),
    Notion("school", "School", "learning", (SEC, "## A14."),
           "Parents pay tuition if the child's future wage is worth it to them; a student passes each year with a chance set by intelligence.",
           rf"{t('Pp', 'P_{pass}')} = \sigma\!\left(\frac{{{t('I', 'I')} - {t('Ith', 'I_{th}')}}}{{{t('sp', 's_{pass}')}}}\right),\quad {t('dU', r'\Delta U_E')} = {t('al', r'\bar\alpha')}\, {t('lb', r'\bar\lambda')}\, {t('kE', r'\kappa_E')} w_0 \bar e\, A - {t('lam', r'\lambda')}\, {t('cE', 'c_E')}\, A - \dots",
           {"Pp": "P_pass", "I": "I", "Ith": "I_th", "sp": "s_pass", "dU": "ΔU_E", "al": "ᾱ", "lb": "λ̄", "kE": "κ_E", "lam": "λ", "cE": "c_E"},
           ["traits", "genome", "lambda", "money"], ["diploma", "money"], ["education"],
           params=[P_("education.I_th", "I_th", 0, 1), P_("education.s_pass", "s_pass", 0.01, 0.5), P_("education.c1", "c₁", 0, 2),
                   P_("education.c2", "c₂", 0, 3), P_("education.kappa_E", "κ_E", 0, 1)],
           states=[ST("alpha", "ᾱ", "parents' altruism", 0.5, 0, 1), ST("lam_bar", "λ̄", "a typical household's λ", 0.07, 0.003, 3, True),
                   ST("P", "P", "patience", 0.5, 0, 1)],
           curves={"pass": school_pass_curve, "enrol": school_enrol_curve}, person=person_school),
    # ---- Genes
    Notion("genes", "Genome and traits", "genes", (SEC, "## A2."),
           "A child copies each gene from one parent, sometimes with a mutation; the trait is the logistic of the gene.",
           rf"{t('g', 'g')}_{{child}} = ({t('gp', r'g_{mother} \text{ or } g_{father}')}) + [\text{{with prob. }} {t('mu', r'\mu')}]\; N(0, {t('sm', r'\sigma_m')}^2),\quad {t('T', 'T')} = {t('sig', r'\sigma')}({t('g', 'g')})",
           {"g": "g", "gp": "g_mother or g_father", "mu": "μ", "sm": "σ_m", "T": "T", "sig": "σ"},
           ["genome"], ["traits"], [],
           params=[P_("genetics.mu", "μ", 0, 0.5), P_("genetics.sigma_mut", "σ_m", 0.01, 1)],
           states=[ST("gm", "g_mother", "mother's gene", -1.0, -3, 3), ST("gf", "g_father", "father's gene", 1.0, -3, 3)],
           curves={"trait": genes_trait_curve, "child": genes_child_curve}, person=person_genes),
]
BY_ID = {n.id: n for n in NOTIONS}

# The logged columns of yearly.parquet (one row per person and year), each under the rule it
# belongs to (or a topic when no rule owns it): its plain title on screen and its unit.
# The notice board of The years lists them by topic (B2). Names never appear on screen.
TRAIT_NAMES = {"I": "intelligence", "D": "discipline", "A": "ambition", "W": "warmth", "P": "patience",
               "C": "contentment", "G": "engagement"}
LOVE_NAMES = {"b_age": "taste for age", "b_gap": "taste for the age gap", "b_wealth": "taste for wealth",
              "b_wage": "taste for a wage", "b_happy": "taste for happiness", "b_similar": "taste for likeness",
              "theta": "pickiness"}
COLUMNS = {
    "age": ("Age", "years", "body"), "sex": ("Share of men", "share", "body"),
    "hunger_mean": ("Hunger", "0 fed, 1 starving", "hunger"),
    "H_mean": ("Happiness", "0 to 1", "happiness"),
    "K_pc": ("Possessions per member", "coins", "comfort"), "aspiration": ("Aspiration", "coins", "comfort"),
    "money_pc": ("Money per member", "coins", "security"), "money_hh": ("Money of the household", "coins", "money"),
    "lambda_mean": ("Value of money λ", "", "spending"),
    "hh_food_year": ("Household spending on food", "coins a year", "spending"),
    "hh_comfort_year": ("Household spending on comfort", "coins a year", "spending"),
    "hh_income_year": ("Household income", "coins a year", "money"),
    "wage_mean": ("Wage", "coins a day", "wage"), "effort_mean": ("Work effort", "0 to 1", "effort"),
    "skill": ("Skill", "0 to 1", "skill"),
    "n_hh": ("Household size", "people", "family"), "n_children": ("Children born", "children", "children"),
    "care_mean": ("Care of young children", "effort", "children"),
    "edu": ("Diploma level", "0 none, 1 secondary, 2 higher", "school"), "school": ("Level being studied", "level", "school"),
    **{k: (f"Trait: {v}", "0 to 1", "genes") for k, v in TRAIT_NAMES.items()},
    **{f"g_{k}": (f"Gene of {v}", "gene", "genes") for k, v in TRAIT_NAMES.items()},
    **{f"g_{k}": (f"Gene: {v}", "gene", "love") for k, v in LOVE_NAMES.items()},
    "g_d_child": ("Gene: desire for children", "gene", "children"),
    "g_altruism": ("Gene: altruism", "gene", "gifts"),
}


def column_topic(col: str) -> str:
    owner = COLUMNS[col][2]
    return BY_ID[owner].topic if owner in BY_ID else owner


def columns(notion: Notion) -> list[str]:
    """The logged columns that belong to a rule (B2, B3, B4)."""
    return [c for c, (_, _, owner) in COLUMNS.items() if owner == notion.id]
VIEW_TITLES = {"main": "", "pass": "Passing a year", "enrol": "Enrolling", "trait": "Gene → trait", "child": "A couple's children"}


# ------------------------------------------------------------------ edges and texts
def edges() -> list[dict]:
    """A feeds B when a variable A writes is read by B (self-loops left out)."""
    out = []
    for a in NOTIONS:
        for b in NOTIONS:
            if a is b:
                continue
            via = [v for v in a.outputs if v in b.inputs]
            if via:
                out.append({"from": a.id, "to": b.id, "via": via})
    return out


def section_text(notion: Notion) -> str:
    """The markdown of the notion's section, read now (the words live in the docs)."""
    path, head = notion.section
    lines = (ROOT / path).read_text(encoding="utf-8").split("\n")
    i = next(k for k, line in enumerate(lines) if line.startswith(head))
    j = next((k for k in range(i + 1, len(lines)) if re.match(r"^#{1,2} ", lines[k]) or lines[k] == "---"), len(lines))
    return "\n".join(lines[i:j]).strip()


def terms(notion: Notion) -> dict:
    """{key: {"symbol", "say"}} from the section's 'Terms (<id>)' list."""
    text = section_text(notion).split("\n")
    i = next(k for k, line in enumerate(text) if line.startswith(f"**Terms ({notion.id}):**"))
    found = {}
    for line in text[i + 1:]:
        m = re.match(r"^- `([^`]+)` — (.+)$", line)
        if not m:
            break
        found[m.group(1)] = m.group(2)
    return {k: {"symbol": s, "say": found.get(s)} for k, s in notion.terms.items()}


def config_value(cfg, key):
    node = cfg
    for part in key.split("."):
        node = node[part]
    return float(node)


def curve(notion: Notion, view: str | None, values: dict, base_cfg=None) -> dict:
    """The board of a notion for slider values (config keys and states)."""
    if not notion.curves:
        raise KeyError(f"{notion.title} has no curve yet")
    view = view if view in notion.curves else next(iter(notion.curves))
    cfg = cfg_with(values, base_cfg)
    states = {s.key: float(values.get(s.key, s.value)) for s in notion.states}
    out = notion.curves[view](cfg, states)
    out["view"] = view
    return out
