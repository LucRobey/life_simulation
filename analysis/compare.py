"""Compare several runs side by side (one experiment = one knob, several values).

Usage: python analysis/compare.py runs/phi1.6 runs/phi2.0 runs/phi2.5 [--burn 30]
Prints a table of key outcomes (after burn-in) and writes compare.png next to the first run's
parent folder.
"""
import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from load import Run, gini, mobility_pairs  # noqa: E402

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402


def outcomes(path, burn):
    r = Run(path)
    d, y = r.daily, r.yearly
    keep = d["year"] >= burn
    yk = (y["year"] >= burn)
    adult = yk & (y["age"] >= 18) & (y["age"] < 65)
    worker_effort = y["effort_mean"][adult]
    # yearly Gini of money per capita
    ginis = [gini(y["money_pc"][y["year"] == yr]) for yr in np.unique(y["year"][yk])]
    # wealth incl. possessions
    ginis_K = [gini((y["money_pc"] + y["K_pc"])[y["year"] == yr]) for yr in np.unique(y["year"][yk])]
    deaths = d["deaths"][keep].sum()
    starv = d["deaths_starvation"][keep].sum()
    out = {
        "Phi": r.param("Phi"),
        "final pop": int(d["pop"][-1]),
        "mean H": d["mean_H"][keep].mean(),
        "mean hunger": d["mean_hunger"][keep].mean(),
        "% starvation deaths": 100.0 * starv / max(deaths, 1),
        "mean effort (18-64)": worker_effort.mean(),
        "median lambda": float(np.median(y["lambda_mean"][adult])),
        "Gini money": float(np.mean(ginis)),
        "Gini money+K": float(np.mean(ginis_K)),
        "food share": float((y["hh_food_year"][adult] / np.maximum(
            y["hh_food_year"][adult] + y["hh_comfort_year"][adult], 1e-9)).mean()),
    }
    try:
        mp = mobility_pairs(r)
        n_pairs = len(mp["id"])
        out["n parent-child pairs"] = n_pairs
        if n_pairs > 50:
            out["rank corr parent-child"] = float(np.corrcoef(mp["parent_rank"], mp["child_rank"])[0, 1])
            P = np.zeros((5, 5))
            for a, b in zip(mp["parent_q"], mp["child_q"]):
                P[int(a), int(b)] += 1
            P /= np.maximum(P.sum(axis=1, keepdims=True), 1)
            ev = np.sort(np.abs(np.linalg.eigvals(P)))[::-1]
            out["|lambda2| mobility"] = float(ev[1])
        else:
            out["rank corr parent-child"] = float("nan")
            out["|lambda2| mobility"] = float("nan")
    except Exception as exc:  # not enough generations
        out["n parent-child pairs"] = 0
        print(f"[compare] mobility skipped for {path}: {exc}")
    return out, r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--burn", type=float, default=30)
    args = ap.parse_args()
    rows, runs = [], []
    for p in args.runs:
        o, r = outcomes(p, args.burn)
        rows.append(o)
        runs.append(r)
    keys = list(rows[0].keys())
    print("| " + " | ".join(["outcome"] + [Path(p).name for p in args.runs]) + " |")
    print("|" + "---|" * (len(args.runs) + 1))
    for k in keys:
        vals = [row[k] for row in rows]
        fmt = [f"{v:.3f}" if isinstance(v, float) else str(v) for v in vals]
        print(f"| {k} | " + " | ".join(fmt) + " |")

    fig, axes = plt.subplots(1, 3, figsize=(15, 4))
    for p, r in zip(args.runs, runs):
        d = r.daily
        yrs = d["year"]
        sm = lambda x: np.convolve(x, np.ones(365) / 365, mode="valid")  # noqa: E731  (no edge artefacts)
        ys = yrs[182: 182 + len(yrs) - 364]
        axes[0].plot(yrs, d["pop"], label=Path(p).name)
        axes[1].plot(ys, sm(d["mean_H"]), label=Path(p).name)
        axes[2].plot(ys, sm(d["mean_effort"]), label=Path(p).name)
    for ax, t in zip(axes, ["Population", "Mean happiness (1-year average)", "Mean effort of workers"]):
        ax.set_title(t, loc="left", fontweight="bold")
        ax.set_xlabel("year")
        ax.legend(frameon=False)
    fig.tight_layout()
    out = Path(args.runs[0]).parent / "compare.png"
    fig.savefig(out, dpi=110)
    print(f"[compare] wrote {out}")


if __name__ == "__main__":
    main()
