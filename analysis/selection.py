"""Genes per generation and winners by criterion, for the digest (MODEL.md C1.1 and C5.5, M5).

Called by digest.write (digest v4); the math of each generation lives in evolution.generations.

  digest/genes.parquet      one row per (generation k, gene): gen, from, to, n, wbar, var_w, Ne,
                            gene, mean (z̄), V, S (selection), T (transmission), dz (Δz̄ = S + T),
                            se_sel, z (= S / se_sel), D (= z̄_k − z̄_0), sigma (σ_k of the drift funnel),
                            and the pooled values of the gene, the same on each of its rows:
                            Z (Σ S / √Σ se²), r_drift (|D| / 2σ at the last generation), K (generations).
  digest/gradients.parquet  one row per (generation, gene): joint Lande–Arnold gradients
                            gen, from, to, n, gene, beta, se, t, r2 (OLS of w/w̄ on all standardised genes).
  digest/people.parquet     one row per person ever seen: id, sex, birth, adult (reached 18), w (children
                            who reached 18), wealth (mean within-year wealth rank over adult years), H (mean
                            H over adult years), eligible (in the C5.5 population), g_<gene> (first genome).
  digest/winners.parquet    MODEL C5.5: kind "trait" (a = criterion, b = trait: value = shift in SDs, se),
                            kind "overlap" (a, b criteria: value = share of a's winners among b's, chance = m/n, se under independence),
                            kind "spearman" (a, b: value = rank correlation); n people, m winners per criterion.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import evolution as E  # noqa: E402
from load import Run, group_mean, rank01, within_group_rank  # noqa: E402
from lifesim.genetics import sigmoid  # noqa: E402

GENE_NAMES = {"I": "intelligence", "D": "discipline", "A": "ambition", "W": "warmth", "P": "patience",
              "C": "contentment", "G": "engagement", "b_age": "taste for older partners",
              "b_gap": "taste for an age gap", "b_wealth": "taste for wealth", "b_wage": "taste for a wage",
              "b_happy": "taste for happy partners", "b_similar": "taste for likeness", "theta": "pickiness",
              "d_child": "desire for children", "altruism": "altruism"}
GENE_SYMBOLS = {"b_age": "β_age", "b_gap": "β_gap", "b_wealth": "β_wealth", "b_wage": "β_wage", "b_happy": "β_happy",
                "b_similar": "β_similar", "theta": "θ", "d_child": "δ", "altruism": "α"}
CRITERIA = ("descendants", "wealth", "happiness")       # people.parquet columns w, wealth, H
CRITERION_COL = {"descendants": "w", "wealth": "wealth", "happiness": "H"}
TRAITS = list("IDAWPCG")


def arrays(out: dict, text=("gene", "kind", "a", "b")) -> dict[str, np.ndarray]:
    """Lists -> arrays; text columns stay strings even when empty (parquet keeps their type)."""
    return {c: np.asarray(v, dtype=str if c in text else None) if (v or c in text) else np.zeros(0) for c, v in out.items()}


# ---------------------------------------------------------------- genes (C1.1)
def gene_table(rows: list[dict], genes: list[str]) -> dict[str, np.ndarray]:
    """One row per (generation, gene) with the funnel and the pooled values (MODEL C1.1)."""
    cols = ("gen", "from", "to", "n", "wbar", "var_w", "Ne", "gene", "mean", "V", "S", "T", "dz",
            "se_sel", "z", "D", "sigma", "Z", "r_drift", "K")
    out = {c: [] for c in cols}
    K = len(rows)
    for g in genes:
        S = np.array([r[g]["selection"] for r in rows])
        se = np.array([r[g]["se_sel"] for r in rows])
        means = np.array([r[g]["mean"] for r in rows])
        var_ne = np.array([r[g]["V"] / r["Ne"] for r in rows])
        sigma = np.sqrt(np.r_[0.0, np.cumsum(var_ne)[:-1]]) if K else np.array([])
        D = means - means[0] if K else means
        Z = S.sum() / np.sqrt(np.sum(se ** 2)) if K and np.sum(se ** 2) > 0 else np.nan
        r_drift = abs(D[-1]) / (2 * sigma[-1]) if K > 1 and sigma[-1] > 0 else np.nan
        for k, r in enumerate(rows):
            x = r[g]
            for c, v in (("gen", k), ("from", r["from"]), ("to", r["to"]), ("n", r["n"]), ("wbar", r["wbar"]),
                         ("var_w", r["var_w"]), ("Ne", r["Ne"]), ("gene", g), ("mean", x["mean"]), ("V", x["V"]),
                         ("S", x["selection"]), ("T", x["transmission"]), ("dz", x["total"]), ("se_sel", x["se_sel"]),
                         ("z", x["z"]), ("D", D[k]), ("sigma", sigma[k]), ("Z", Z), ("r_drift", r_drift), ("K", K)):
                out[c].append(v)
    return arrays(out)


def ols(y: np.ndarray, X: np.ndarray) -> tuple[np.ndarray, np.ndarray, float]:
    """y = a + X β + e by least squares -> (β, se of β, R²); se from s² (AᵀA)⁻¹, s² = RSS/(n − p − 1)."""
    n, p = X.shape
    A = np.column_stack([np.ones(n), X])
    coef, *_ = np.linalg.lstsq(A, y, rcond=None)
    resid = y - A @ coef
    rss = float(resid @ resid)
    tss = float(((y - y.mean()) ** 2).sum())
    dof = n - p - 1
    if dof <= 0:
        return coef[1:], np.full(p, np.nan), (1 - rss / tss) if tss > 0 else np.nan
    cov = rss / dof * np.linalg.pinv(A.T @ A)
    return coef[1:], np.sqrt(np.diag(cov))[1:], (1 - rss / tss) if tss > 0 else np.nan


def gradient_table(rows: list[dict], genes: list[str]) -> dict[str, np.ndarray]:
    """Joint selection gradients per generation: w/w̄ on every gene standardised in the cohort (C1.1)."""
    out = {c: [] for c in ("gen", "from", "to", "n", "gene", "beta", "se", "t", "r2")}
    for k, r in enumerate(rows):
        Z, w = r["cohort"]["Z"], r["cohort"]["w"]
        sd = Z.std(axis=0)
        keep = sd > 0
        beta, se = np.full(len(genes), np.nan), np.full(len(genes), np.nan)
        r2 = np.nan
        if keep.any() and w.mean() > 0:
            X = (Z[:, keep] - Z[:, keep].mean(axis=0)) / sd[keep]
            b, s, r2 = ols(w / w.mean(), X)
            beta[keep], se[keep] = b, s
        for j, g in enumerate(genes):
            for c, v in (("gen", k), ("from", r["from"]), ("to", r["to"]), ("n", r["n"]), ("gene", g),
                         ("beta", beta[j]), ("se", se[j]), ("t", beta[j] / se[j] if se[j] > 0 else np.nan), ("r2", r2)):
                out[c].append(v)
    return arrays(out)


# ---------------------------------------------------------------- people and winners (C5.5)
def people_table(run: Run, genes: list[str], burn: float, adult_age: float = 18,
                 complete_years: float = 60) -> dict[str, np.ndarray]:
    """One row per person ever seen in the yearly snapshots (see the module doc); run None = no row."""
    if run is None:
        out = {"id": np.zeros(0, np.int64), "sex": np.zeros(0, np.int64), "birth": np.zeros(0), "adult": np.zeros(0, bool),
               "w": np.zeros(0, np.int64), "wealth": np.zeros(0), "H": np.zeros(0), "eligible": np.zeros(0, bool)}
        return out | {"g_" + g: np.zeros(0) for g in genes}
    G = E.genomes(run)
    adults = E.reached_adult(run)
    kids = run.children
    births = run.birth_year
    y = run.yearly
    end = float(run.daily["year"][-1])
    ids = np.array(sorted(G), dtype=np.int64)
    first = {int(i): r[0] for i, r in run.rows_by_id.items()}
    sex = np.array([int(y["sex"][first[i]]) if "sex" in y else -1 for i in ids])
    birth = np.array([births.get(int(i), np.nan) for i in ids])
    adult = np.array([int(i) in adults for i in ids])
    w = np.array([sum(1 for k in kids.get(int(i), []) if k in adults) for i in ids])
    grown = np.asarray(y["age"]) >= adult_age
    rank = within_group_rank(np.asarray(y["money_pc"], float) + np.asarray(y.get("K_pc", 0.0), float), y["year"])
    wealth, H = np.full(len(ids), np.nan), np.full(len(ids), np.nan)
    pos = {int(i): j for j, i in enumerate(ids)}
    for col, arr in ((rank, wealth), (np.asarray(y["H_mean"], float), H)):
        u, m = group_mean(np.asarray(y["id"])[grown], col[grown])
        for i, v in zip(u.tolist(), m.tolist()):
            if int(i) in pos:
                arr[pos[int(i)]] = v
    eligible = adult & (birth >= burn) & (birth <= end - complete_years) & np.isfinite(wealth) & np.isfinite(H)
    out = {"id": ids, "sex": sex, "birth": birth, "adult": adult, "w": w.astype(np.int64),
           "wealth": wealth, "H": H, "eligible": eligible}
    M = np.array([G[int(i)] for i in ids]) if len(ids) else np.zeros((0, len(genes)))
    for j, g in enumerate(genes):
        out["g_" + g] = M[:, j]
    return out


def top(x: np.ndarray, m: int, rng) -> np.ndarray:
    """Indices of the m largest values of x, ties at the cut broken at random."""
    order = np.lexsort((rng.random(len(x)), -np.asarray(x, float)))
    return np.sort(order[:m])


def winners_table(people: dict, top_share: float, tie_seed: int, min_cohort: int) -> dict[str, np.ndarray]:
    """MODEL C5.5 over the eligible people: trait shifts of each criterion's winners, overlaps, Spearman ρ."""
    ok = np.asarray(people["eligible"], bool)
    n = int(ok.sum())
    out = {c: [] for c in ("kind", "a", "b", "value", "se", "chance", "n", "m")}
    if n < max(2, min_cohort):
        return arrays(out)
    m = max(1, int(round(top_share * n)))
    rng = np.random.default_rng(tie_seed)
    crit = {c: np.asarray(people[CRITERION_COL[c]], float)[ok] for c in CRITERIA}
    win = {c: top(crit[c], m, rng) for c in CRITERIA}

    def add(kind, a, b, value, se=np.nan, chance=np.nan):
        for c, v in (("kind", kind), ("a", a), ("b", b), ("value", value), ("se", se), ("chance", chance),
                     ("n", n), ("m", m)):
            out[c].append(v)

    se = np.sqrt((n - m) / (m * (n - 1))) if n > 1 else np.nan
    for c in CRITERIA:
        for tr in TRAITS:
            if "g_" + tr not in people:
                continue
            T = sigmoid(np.asarray(people["g_" + tr], float)[ok])
            sd = T.std()
            add("trait", c, tr, (T[win[c]].mean() - T.mean()) / sd if sd > 0 else np.nan, se)
    c = m / n                                            # the chance overlap; its se is hypergeometric (C5.5)
    se_o = np.sqrt(c * (1 - c) * (n - m) / (m * (n - 1))) if n > 1 else np.nan
    for i, a in enumerate(CRITERIA):
        for b in CRITERIA[i + 1:]:
            add("overlap", a, b, len(np.intersect1d(win[a], win[b])) / m, se_o, chance=c)
            ra, rb = rank01(crit[a]), rank01(crit[b])
            add("spearman", a, b, float(np.corrcoef(ra, rb)[0, 1]) if ra.std() > 0 and rb.std() > 0 else np.nan)
    return arrays(out)


def overlap(table: dict, a: str, b: str) -> float:
    k = (table["kind"] == "overlap") & (((table["a"] == a) & (table["b"] == b)) | ((table["a"] == b) & (table["b"] == a)))
    return float(table["value"][k][0]) if k.any() else float("nan")


# ---------------------------------------------------------------- all of it
def compute(run: Run, s: dict, burn: float, adult_age: float = 18, with_rows: bool = False):
    """The four tables of the digest v4 for one run (s = the digest settings); with_rows also returns
    the generations of evolution.generations (the hypothesis tests of MODEL C5.6 reuse them)."""
    genes = E.genes_in(run)
    if not genes or "type" not in run.events:          # a run without genomes or events: empty tables
        rows, people = [], people_table(None, genes, burn)
    else:
        cy = float(s.get("complete_years", 60))
        rows, _, _ = E.generations(run, float(s["gen_years"]), 0, min_cohort=int(s["min_cohort"]), complete_years=cy)
        people = people_table(run, genes, burn, adult_age, cy)
    tables = {"genes": gene_table(rows, genes), "gradients": gradient_table(rows, genes), "people": people,
              "winners": winners_table(people, float(s["winners_top"]), int(s["tie_seed"]), int(s["min_cohort"]))}
    return (tables, rows) if with_rows else tables
