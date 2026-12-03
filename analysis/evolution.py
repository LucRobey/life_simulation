"""Evolution of the genome in a run: who is selected? (MODEL.md A2 and C1.)

For each generation (parents born in a window of `gen_years` years who reached 18):
  w_i  = number of their children who reached 18 (fitness)
  Price equation:  Δz̄ = Cov(w, z)/w̄  +  E(w·Δz)/w̄       (selection + transmission, exact)
  Lande–Arnold gradient:  β = Cov(w/w̄, z) / Var(z)
  z-score of selection = selection term / its s.e. under no selection, sqrt(Var(w)·V/n)/w̄.
  Neutral benchmark for the total change: under pure drift, Δz̄ has s.d. ≈ sqrt(V / N_e), with N_e estimated from the
  variance in the number of gene copies each parent transmits (each child copies a gene from a
  given parent with probability 1/2): copies_i ~ Binomial(w_i, 1/2),
  N_e = N · E[copies]² / Var[copies]  (haploid Wright–Fisher with variable offspring numbers).
  A |z-score| above ~3 means real selection, not chance.

Usage: python analysis/evolution.py runs/<run> [--gen-years 30] [--burn 0]
Writes runs/<run>/report/evolution.png and prints a table.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from load import Run  # noqa: E402

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

TRAIT_GENES = list("IDAWPCG")
LOVE_GENES = ["b_age", "b_gap", "b_wealth", "b_wage", "b_happy", "b_similar", "theta"]
FAMILY_GENES = ["d_child", "altruism"]
GENES = TRAIT_GENES + LOVE_GENES + FAMILY_GENES   # trimmed to what a run actually logged (genes_in)
NAMES = {"I": "intelligence", "D": "discipline", "A": "ambition", "W": "chaleur", "P": "patience",
         "C": "contentement", "G": "goût du travail",
         "b_age": "attirance pour l'âge (+ = plus âgé)", "b_gap": "attirance pour l'écart d'âge",
         "b_wealth": "attirance pour la richesse", "b_wage": "attirance pour le salaire",
         "b_happy": "attirance pour le bonheur", "b_similar": "attirance pour la ressemblance",
         "theta": "exigence (seuil)", "d_child": "désir d'enfant δ", "altruism": "altruisme α"}


def genes_in(run: Run) -> list[str]:
    """Genes present in this run's logs (older runs only have the 7 trait genes)."""
    return [g for g in GENES if "g_" + g in run.yearly]


def price(z: np.ndarray, w: np.ndarray, z_kids_mean: np.ndarray) -> dict:
    """Price decomposition. z: parents' genes; w: fitness; z_kids_mean: mean gene of each parent's
    counted children (any value where w == 0). Returns selection, transmission and total change."""
    z = np.asarray(z, float)
    w = np.asarray(w, float)
    wbar = w.mean()
    dz = np.where(w > 0, np.asarray(z_kids_mean, float) - z, 0.0)
    selection = np.mean((w - wbar) * (z - z.mean())) / wbar
    transmission = np.mean(w * dz) / wbar
    total = np.sum(w * (z + dz)) / w.sum() - z.mean()
    return {"selection": selection, "transmission": transmission, "total": total}


def genomes(run: Run) -> dict[int, np.ndarray]:
    """First observed genome of each person (from the yearly snapshots)."""
    y = run.yearly
    cols = [y["g_" + g] for g in genes_in(run)]
    out = {}
    for row, pid in enumerate(y["id"].tolist()):
        if pid not in out:
            out[pid] = np.array([c[row] for c in cols])
    return out


def reached_adult(run: Run) -> set[int]:
    e = run.events
    m = e["type"] == "leave_home"
    adults = set(e["person"][m].tolist())
    # founders are adults from the start
    y = run.yearly
    first = {}
    for pid, age in zip(y["id"].tolist(), y["age"].tolist()):
        first.setdefault(pid, age)
    adults |= {p for p, a in first.items() if a >= 18}
    return adults


def generations(run: Run, gen_years: float = 30, burn: float = 0, sex: int | None = None, min_cohort: int = 50):
    """Price decomposition per generation (MODEL.md C1.1). sex = 0 (women) or 1 (men) restricts the
    parents. Each row also keeps its cohort: res["cohort"] = {ids, Z (parents' genes), w, zk}."""
    G = genomes(run)
    if sex is not None:
        y = run.yearly
        keep = set(y["id"][y["sex"] == sex].tolist())
        G_all = G
        G = {k: v for k, v in G_all.items() if k in keep}
    adults = reached_adult(run)
    births = run.birth_year
    kids = run.children
    end = float(run.daily["year"][-1])
    rows = []
    start = min(births.values()) if births else 0.0
    t = max(start, burn - 40)
    while t + gen_years <= end - 60:   # children of the cohort must have had time to reach 18
        cohort = [p for p, b in births.items() if t <= b < t + gen_years and p in adults and p in G]
        t0 = t
        t += gen_years
        if len(cohort) < min_cohort:
            continue
        Z = np.array([G[p] for p in cohort])
        w = np.zeros(len(cohort))
        zk = np.zeros_like(Z)
        for i, p in enumerate(cohort):
            Gk = G_all if sex is not None else G
            ks = [k for k in kids.get(p, []) if k in adults and k in Gk]
            w[i] = len(ks)
            if ks:
                zk[i] = np.mean([Gk[k] for k in ks], axis=0)
        if w.sum() == 0:          # nobody's children counted yet: no selection to measure
            continue
        # gene copies transmitted: c_i | w_i ~ Binomial(w_i, 1/2) -> E[c] = E[w]/2, Var[c] = E[w]/4 + Var(w)/4
        ec, vc = w.mean() / 2, w.mean() / 4 + w.var() / 4
        Ne = len(cohort) * ec ** 2 / max(vc, 1e-9)   # Var(Δz̄) = V·Var(c)/(N·E[c]²) = V/N_e
        res = {"from": t0, "to": t0 + gen_years, "n": len(cohort), "wbar": w.mean(), "var_w": w.var(), "Ne": Ne,
               "cohort": {"ids": cohort, "Z": Z, "w": w, "zk": zk}}
        for j, g in enumerate(genes_in(run)):
            pr = price(Z[:, j], w, zk[:, j])
            V = Z[:, j].var()
            sd_drift = np.sqrt(V / Ne)
            # s.e. of the selection term Cov(w, z)/w̄ when w and z are independent (no selection)
            se_sel = np.sqrt(w.var() * V / len(cohort)) / w.mean()
            res[g] = {**pr, "V": V, "mean": Z[:, j].mean(), "sd_drift": sd_drift, "se_sel": se_sel,
                      "z": pr["selection"] / se_sel if se_sel > 0 else np.nan,
                      "gradient": np.cov(w / w.mean(), Z[:, j])[0, 1] / V if V > 0 else np.nan}
        rows.append(res)
    return rows, G, births


def plot(run_path, G, births, rows, out, genes=None):
    genes = genes or TRAIT_GENES
    ids = np.array(list(G.keys()))
    by = np.array([births.get(i, np.nan) for i in ids])
    Z = np.array([G[i] for i in ids])
    ok = np.isfinite(by)
    by, Z = by[ok], Z[ok]
    bins = np.arange(np.floor(by.min() / 10) * 10, by.max() + 10, 10)
    mid = 0.5 * (bins[:-1] + bins[1:])
    ncol = 4
    nrow = int(np.ceil((len(genes) + 1) / ncol))
    fig, axes = plt.subplots(nrow, ncol, figsize=(15, 3.25 * nrow), sharex=True)
    for ax in axes.ravel()[len(genes):]:
        ax.axis("off")
    for ax, (j, g) in zip(axes.ravel(), enumerate(genes)):
        m, se, v = [], [], []
        for a, b in zip(bins[:-1], bins[1:]):
            s = (by >= a) & (by < b)
            if s.sum() >= 20:
                m.append(Z[s, j].mean())
                se.append(Z[s, j].std() / np.sqrt(s.sum()))
                v.append(Z[s, j].var())
            else:
                m.append(np.nan)
                se.append(np.nan)
                v.append(np.nan)
        m, se = np.array(m), np.array(se)
        ax.fill_between(mid, m - 2 * se, m + 2 * se, color="#c9c4f2")
        ax.plot(mid, m, color="#5b4fd6", lw=2, label="moyenne du gène")
        ax2 = ax.twinx()
        ax2.plot(mid, v, color="#d9822b", lw=1.2, ls="--", label="variance")
        ax2.set_ylim(0, 2)
        ax.axhline(0, color="#bbb", lw=0.8)
        lim = max(0.6, float(np.nanmax(np.abs(m) + 2 * se)) * 1.1 if np.isfinite(m).any() else 0.6)
        ax.set_ylim(-lim, lim)
        ax.set_title(f"{g} — {NAMES[g]}", loc="left", fontsize=9, fontweight="bold")
        ax.spines["top"].set_visible(False)
    ax = axes.ravel()[len(genes)]
    ax.axis("off")
    ax.text(0, 0.85, "Gène moyen par décennie de naissance\n(bande = ±2 erreurs standard)", fontsize=10)
    ax.text(0, 0.55, "violet : moyenne (axe gauche)\norange pointillé : variance (axe droit)", fontsize=9)
    ax.text(0, 0.25, "Sans sélection, la moyenne erre au hasard\n(dérive) et la variance reste ≈ stable.", fontsize=9)
    for a in axes[-1]:
        a.set_xlabel("année de naissance")
    fig.suptitle("Évolution du génome", x=0.01, ha="left", fontweight="bold")
    fig.tight_layout()
    fig.savefig(out, dpi=110)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("--gen-years", type=float, default=30)
    ap.add_argument("--burn", type=float, default=0)
    a = ap.parse_args()
    r = Run(a.run)
    rows, G, births = generations(r, a.gen_years, a.burn)
    for res in rows:
        print(f"\nGeneration born {res['from']:.0f}–{res['to']:.0f}: n = {res['n']}, mean surviving children w̄ = {res['wbar']:.2f}, "
              f"Var(w) = {res['var_w']:.2f}, N_e ≈ {res['Ne']:.0f}")
        print("  gene  mean    V     selection  transmission  total Δz̄   drift s.d.  z(sel)  gradient   (z = selection / its s.e.)")
        for g in genes_in(r):
            x = res[g]
            flag = "  <-- selected" if abs(x["z"]) > 3 else ""
            print(f"  {g:9s} {x['mean']:+.3f}  {x['V']:.3f}   {x['selection']:+.4f}    {x['transmission']:+.4f}     {x['total']:+.4f}"
                  f"     {x['sd_drift']:.4f}   {x['z']:+5.1f}   {x['gradient']:+.3f}{flag}")
    out = Path(a.run) / "report"
    out.mkdir(parents=True, exist_ok=True)
    plot(a.run, G, births, rows, out / "evolution.png", genes_in(r))
    print(f"\nwrote {out / 'evolution.png'}")


if __name__ == "__main__":
    main()
