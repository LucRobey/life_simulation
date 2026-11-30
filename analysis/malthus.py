"""Malthusian experiment: population, food price, who starves (MODEL.md A10, findings F-003).

Usage: python analysis/malthus.py runs/A runs/B ... [--last 100]
Prints equilibrium statistics over the last `last` years and writes malthus.png next to the runs.
"""
import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from load import Run  # noqa: E402

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402


def yearly(d, col, how="mean"):
    yr = np.floor(d["year"]).astype(int)
    s = np.bincount(yr, weights=d[col])
    if how == "sum":
        return s[:-1]
    return (s / np.bincount(yr))[:-1]


def stats(path, last):
    r = Run(path)
    d, e = r.daily, r.events
    end = d["year"][-1]
    k = d["year"] >= end - last
    dead = (e["type"] == "death") & (e["year"] >= end - last)
    age, cause = e["value"][dead], e["info"][dead]
    starv = cause == "starvation"
    out = {
        "run": Path(path).name,
        "zeta": r.param("zeta"), "eta": r.param("eta", 0.0),
        "N (mean, last years)": d["pop"][k].mean(),
        "p_food / p0": (d["p_food"][k].mean() if "p_food" in d else 1.0),
        "births / 1000 / yr": 1000 * d["births"][k].sum() / last / d["pop"][k].mean(),
        "deaths: % starvation": 100 * starv.mean(),
        "  starving: % children (<18)": 100 * (age[starv] < 18).mean() if starv.any() else 0,
        "  starving: % adults 18-64": 100 * ((age[starv] >= 18) & (age[starv] < 65)).mean() if starv.any() else 0,
        "  starving: % retired 65+": 100 * (age[starv] >= 65).mean() if starv.any() else 0,
        "mean age at death": age.mean(),
        "mean age at death if reached 65": age[age >= 65].mean(),
        "mean happiness H": d["mean_H"][k].mean(),
        "mean hunger": d["mean_hunger"][k].mean(),
        "mean effort": d["mean_effort"][k].mean(),
    }
    return out, r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--last", type=float, default=100)
    a = ap.parse_args()
    rows, runs = [], []
    for p in a.runs:
        o, r = stats(p, a.last)
        rows.append(o)
        runs.append(r)
    keys = list(rows[0].keys())
    print("| " + " | ".join(keys[:1] + [str(r["run"]) for r in rows]) + " |")
    print("|" + "---|" * (len(rows) + 1))
    for kk in keys[1:]:
        vals = [r[kk] for r in rows]
        print(f"| {kk} | " + " | ".join(f"{v:.2f}" if isinstance(v, float) else str(v) for v in vals) + " |")

    fig, ax = plt.subplots(1, 3, figsize=(16, 4.2))
    for r, row in zip(runs, rows):
        d = r.daily
        x = np.arange(len(yearly(d, "pop")))
        ax[0].plot(x, yearly(d, "pop"), lw=1.8, label=row["run"])
        if "p_food" in d:
            ax[1].plot(x, yearly(d, "p_food"), lw=1.8, label=row["run"])
        else:
            ax[1].plot(x, np.ones_like(x, dtype=float), lw=1.2, ls=":", label=row["run"] + " (prix fixe)")
        ax[2].plot(x, yearly(d, "deaths_starvation", "sum"), lw=1.2, label=row["run"])
    ax[0].set_title("Population", loc="left", fontweight="bold")
    ax[1].set_title("Prix de la nourriture (× prix de base)", loc="left", fontweight="bold")
    ax[1].axhline(1.2, color="#c2185b", ls="--", lw=1)
    ax[1].text(2, 1.22, "pension = 1,2 jour de nourriture", color="#c2185b", fontsize=8)
    ax[2].set_title("Morts de faim par an", loc="left", fontweight="bold")
    for a_ in ax:
        a_.set_xlabel("année")
        a_.spines[["top", "right"]].set_visible(False)
    ax[0].legend(frameon=False, fontsize=8)
    fig.tight_layout()
    out = Path(a.runs[0]).parent / "malthus.png"
    fig.savefig(out, dpi=110)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
