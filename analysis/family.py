"""Family experiment (MODEL.md A12, A13; findings F-005): world A (altruism off) vs B (on).

Usage: python analysis/family.py --A runs/altA_s42 runs/altA_s7 --B runs/altB_s42 runs/altB_s7
Prints, per world (seeds pooled): selection on the family and love genes (Stouffer Z), couples'
wealth correlation over time, wealth persistence parent -> child, birth spacing, who cares in
couples, parents vs childless happiness, population; writes family.png next to the runs.
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).parent))
from evolution import generations, genes_in  # noqa: E402
from load import Run, mobility_pairs  # noqa: E402

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

GENES = ["d_child", "altruism", "b_age", "b_wealth", "b_wage", "b_happy", "theta"]


def corr(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    return float(np.corrcoef(a, b)[0, 1]) if len(a) > 10 and a.std() > 0 and b.std() > 0 else np.nan


def couples_wealth(path, window=100):
    t = {k: np.asarray(v) for k, v in pq.read_table(Path(path) / "pairs.parquet").to_pydict().items()}
    wa, wb = ("wealth_a", "wealth_b") if "wealth_a" in t else ("money_a", "money_b")
    yr = t["day"] / 365.0
    out = []
    for s in np.arange(0, yr.max(), window):
        k = (yr >= s) & (yr < s + window)
        out.append((s + window / 2, corr(np.log1p(t[wa][k]), np.log1p(t[wb][k]))))
    return out


def spacing(run):
    """Share of birth intervals shorter than 2 years (same mother), and the share expected if births
    were a Poisson process with the same mean rate per year of exposure (exponential intervals)."""
    e = run.events
    b = e["type"] == "birth"
    mothers, years = e["other"][b], e["year"][b]
    order = np.lexsort((years, mothers))
    m, y = mothers[order], years[order]
    same = m[1:] == m[:-1]
    gaps = (y[1:] - y[:-1])[same]
    if gaps.size < 20:
        return np.nan, np.nan
    rate = 1.0 / gaps.mean()
    return float((gaps < 2).mean()), float(1 - np.exp(-rate * 2))


def care_by_wage(run, burn=100):
    """Correlation, within couples with a care load, between a partner's care share and their wage
    advantage over the partner (negative = the lower earner cares more)."""
    y = run.yearly
    k = (y["year"] >= burn) & (y["partner"] >= 0) & (y["care_mean"] > 0)
    key = dict(zip(zip(y["year"][k].tolist(), y["id"][k].tolist()), zip(y["care_mean"][k], y["wage_mean"][k])))
    share, adv = [], []
    for yr, i, pt in zip(y["year"][k].tolist(), y["id"][k].tolist(), y["partner"][k].tolist()):
        if (yr, pt) in key and i < pt:
            ci, wi = key[(yr, i)]
            cp, wp = key[(yr, pt)]
            if ci + cp > 0:
                share.append(ci / (ci + cp))
                adv.append(wi - wp)
    return corr(share, adv), len(share)


def happiness_parents(run, burn=100):
    y = run.yearly
    k = (y["year"] >= burn) & (y["age"] >= 30) & (y["age"] < 65)
    par = y["n_children"][k] > 0
    return float(y["H_mean"][k][par].mean()), float(y["H_mean"][k][~par].mean())


def world(paths, label):
    print(f"\n================ world {label} ({', '.join(Path(p).name for p in paths)})")
    Z = {g: [] for g in GENES}
    change = {g: [] for g in GENES}
    stats = []
    for p in paths:
        r = Run(p)
        rows, _, _ = generations(r)
        present = genes_in(r)
        for g in GENES:
            if g in present and rows:
                Z[g] += [x[g]["z"] for x in rows]
                change[g].append(rows[-1][g]["mean"] - rows[0][g]["mean"])
        mp = mobility_pairs(r)
        rank_corr = corr(mp["parent_rank"], mp["child_rank"]) if len(mp["id"]) > 50 else np.nan
        sp, sp_exp = spacing(r)
        cw, ncw = care_by_wage(r)
        hp, hc = happiness_parents(r)
        d = r.daily
        last = d["year"] >= d["year"][-1] - 200
        stats.append({"N (last 200 y)": d["pop"][last].mean(), "N s.d. (last 200 y)": d["pop"][last].std(),
                      "p_food": d["p_food"][last].mean(), "rank corr parent-child": rank_corr,
                      "births < 2 y apart": sp, "  (if random)": sp_exp,
                      "corr(care share, wage adv.)": cw, "H parents 30-64": hp, "H childless 30-64": hc,
                      "starvation % of deaths": 100 * np.mean(r.events["info"][(r.events["type"] == "death")
                                                                                  & (r.events["year"] >= 100)] == "starvation")})
    print("gene       mean change per seed        Stouffer Z")
    for g in GENES:
        if Z[g]:
            z = np.array(Z[g])
            print(f"{g:9s}  {' '.join(f'{c:+.2f}' for c in change[g]):24s}  {np.nansum(z) / np.sqrt(np.isfinite(z).sum()):+6.1f}")
    for k in stats[0]:
        print(f"{k:28s} " + "  ".join(f"{s[k]:8.3f}" for s in stats))
    return Z, change, stats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--A", nargs="+", required=True)
    ap.add_argument("--B", nargs="+", required=True)
    a = ap.parse_args()
    world(a.A, "A (altruism off)")
    world(a.B, "B (altruism on)")
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.2))
    for paths, col, lab in ((a.A, "#888888", "A : sans altruisme"), (a.B, "#5b4fd6", "B : avec altruisme")):
        for i, p in enumerate(paths):
            r = Run(p)
            rows, _, _ = generations(r)
            x = [0.5 * (g["from"] + g["to"]) for g in rows]
            kw = {"color": col, "lw": 1.6, "label": lab if i == 0 else None}
            axes[0].plot(x, [g["b_wealth"]["mean"] for g in rows], **kw)
            if "altruism" in genes_in(r):
                axes[1].plot(x, [g["altruism"]["mean"] for g in rows], **kw)
            cwl = couples_wealth(p)
            axes[2].plot([c[0] for c in cwl], [c[1] for c in cwl], marker="o", **kw)
    for ax, t in zip(axes, ["Gène β_wealth moyen (+ = préfère plus riche)", "Gène d'altruisme α moyen",
                            "Corrélation des richesses dans le couple"]):
        ax.set_title(t, loc="left", fontweight="bold", fontsize=10)
        ax.set_xlabel("année")
        ax.axhline(0, color="#ccc", lw=0.8)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].legend(frameon=False, fontsize=9)
    fig.tight_layout()
    out = Path(a.A[0]).parent / "family.png"
    fig.savefig(out, dpi=110)
    print(f"\nwrote {out}")


if __name__ == "__main__":
    main()
