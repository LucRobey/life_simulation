"""Love market analysis (MODEL.md A11, findings F-004): how couples and preferences evolve.

Usage: python analysis/love.py runs/<run> [runs/<run2> ...] [--window 50]
Prints, per window of years: couples formed, age correlation, mean |age gap|, share of couples
where the woman is past 42 at pairing, wage / wealth / happiness correlations; then the selection
z-scores of the preference genes per generation, for men and women separately; writes love.png.
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).parent))
from evolution import LOVE_GENES, NAMES, generations, genes_in  # noqa: E402
from load import Run  # noqa: E402

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402


def corr(a, b):
    return float(np.corrcoef(a, b)[0, 1]) if len(a) > 10 and a.std() > 0 and b.std() > 0 else np.nan


def couples_table(path, window):
    t = {k: np.asarray(v) for k, v in pq.read_table(Path(path) / "pairs.parquet").to_pydict().items()}
    yr = t["day"] / 365.0
    wa, wb = ("wealth_a", "wealth_b") if "wealth_a" in t else ("money_a", "money_b")   # older runs: money only
    age_w = np.where(t["sex_a"] == 0, t["age_a"], t["age_b"])
    age_m = np.where(t["sex_a"] == 0, t["age_b"], t["age_a"])
    rows = []
    for s in np.arange(0, yr.max() + 1e-9, window):
        k = (yr >= s) & (yr < s + window)
        if k.sum() < 10:
            continue
        rows.append({"from": s, "n": int(k.sum()),
                     "corr_age": corr(t["age_a"][k], t["age_b"][k]),
                     "gap": float(np.abs(t["age_a"][k] - t["age_b"][k]).mean()),
                     "woman_past_42": float((age_w[k] > 42).mean()),
                     "man_minus_woman": float((age_m[k] - age_w[k]).mean()),
                     "corr_wage": corr(t["wage_a"][k], t["wage_b"][k]),
                     "corr_wealth": corr(np.log1p(t[wa][k]), np.log1p(t[wb][k])),
                     "corr_H": corr(t["H_a"][k], t["H_b"][k]),
                     "similarity": float(t["similarity"][k].mean())})
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--window", type=float, default=50)
    a = ap.parse_args()
    fig, axes = plt.subplots(2, 3, figsize=(16, 8))
    for path in a.runs:
        name = Path(path).name
        rows = couples_table(path, a.window)
        print(f"\n=== {name}: couples formed, per {a.window:.0f}-year window")
        print("  from    n   corr(age)  |gap|  woman>42  man−woman  corr(wage) corr(wealth) corr(H)")
        for r in rows:
            print(f"  {r['from']:4.0f} {r['n']:5d}   {r['corr_age']:+.2f}    {r['gap']:5.1f}   {100 * r['woman_past_42']:5.1f}%   "
                  f"{r['man_minus_woman']:+5.1f}     {r['corr_wage']:+.2f}      {r['corr_wealth']:+.2f}      {r['corr_H']:+.2f}")
        x = np.array([r["from"] + a.window / 2 for r in rows])
        axes[0, 0].plot(x, [100 * r["woman_past_42"] for r in rows], marker="o", label=name)
        axes[0, 1].plot(x, [r["corr_age"] for r in rows], marker="o", label=name)
        axes[0, 2].plot(x, [r["corr_wealth"] for r in rows], marker="o", label=name)
        run = Run(path)
        genes = [g for g in genes_in(run) if g in LOVE_GENES]
        gens_all, _, _ = generations(run)
        xg = np.array([0.5 * (g["from"] + g["to"]) for g in gens_all])
        for gname, ax in (("b_age", axes[1, 0]), ("theta", axes[1, 1]), ("b_wealth", axes[1, 2])):
            if gname in genes:
                ax.plot(xg, [g[gname]["mean"] for g in gens_all], marker="o", label=name)
        if not gens_all:
            print("\n  (no complete generation yet: run longer to measure selection)")
            continue
        print(f"\n  selection z-scores per generation (|z| > 3 = real selection), all / men / women:")
        by_sex = {s: generations(run, sex=s)[0] for s in (1, 0)}
        for gname in genes:
            zs = [g[gname]["z"] for g in gens_all]
            zm = [g[gname]["z"] for g in by_sex[1]]
            zw = [g[gname]["z"] for g in by_sex[0]]
            means = [g[gname]["mean"] for g in gens_all]
            print(f"  {gname:9s} mean {means[0]:+.2f} -> {means[-1]:+.2f} | z all: " + " ".join(f"{z:+.1f}" for z in zs))
            print(f"  {'':9s}                   | z men: " + " ".join(f"{z:+.1f}" for z in zm))
            print(f"  {'':9s}                   | z women: " + " ".join(f"{z:+.1f}" for z in zw))
    titles = ["Couples où la femme a plus de 42 ans (%)", "Corrélation des âges dans le couple",
              "Corrélation des richesses dans le couple", "Gène β_age moyen (− = préfère plus jeune)",
              "Gène θ moyen (exigence)", "Gène β_wealth moyen (+ = préfère plus riche)"]
    for ax, t in zip(axes.ravel(), titles):
        ax.set_title(t, loc="left", fontweight="bold", fontsize=10)
        ax.set_xlabel("année")
        ax.axhline(0, color="#bbb", lw=0.8)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0, 0].legend(frameon=False, fontsize=8)
    fig.tight_layout()
    out = Path(a.runs[0]).parent / "love.png"
    fig.savefig(out, dpi=110)
    print(f"\nwrote {out}")


if __name__ == "__main__":
    main()
