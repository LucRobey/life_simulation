"""Compare founding modes (MODEL.md A1, D-014; findings F-007): births, pairs, famine, waves.

Usage: python analysis/founders_check.py --stable runs/fstable_s42 ... --young runs/fyoung_s42 ...
Prints per run: births per year in the first 60 years (mean, coefficient of variation), the largest
detrended autocorrelation of births at lags 25-40 years (an echo shows as a strong peak), pairs per
year in the first 10 years, starvation deaths in the first 10 years; writes founders.png.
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


def per_year(e, kind, info=None, exclude_info=None):
    m = e["type"] == kind
    if info is not None:
        m &= e["info"] == info
    if exclude_info is not None:
        m &= e["info"] != exclude_info
    yrs = np.floor(e["year"][m]).astype(int)
    yrs = yrs[yrs >= 0]
    return np.bincount(yrs)


def stats(path):
    r = Run(path)
    e, d = r.events, r.daily
    n_years = int(d["year"][-1])
    births = np.bincount(np.floor(e["year"][e["type"] == "birth"]).astype(int), minlength=n_years)[:n_years]
    pop = np.bincount(np.floor(d["year"]).astype(int), weights=d["pop"])[:n_years] / 365
    rate = 1000 * births / pop
    pairs = per_year(e, "pair", exclude_info="founder")     # couples formed after day 0
    pairs = np.r_[pairs, np.zeros(max(0, 10 - pairs.size))]
    starv = per_year(e, "death", "starvation")
    starv = np.r_[starv, np.zeros(max(0, 10 - starv.size))]
    x = rate[1:]
    t = np.arange(x.size)
    x = x - np.polyval(np.polyfit(t, x, 2), t)
    ac = [np.corrcoef(x[:-k], x[k:])[0, 1] for k in range(25, 41)]
    return {"births/1000 years 1-60 (mean)": rate[1:61].mean(),
            "births/1000 years 1-60 (CV)": rate[1:61].std() / rate[1:61].mean(),
            "max echo autocorr (lags 25-40)": float(np.max(ac)),
            "pairs in years 0-9 (mean/yr)": pairs[:10].mean(),
            "pairs in year 0": pairs[0],
            "starvation deaths years 0-9": starv[:10].sum()}, rate


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stable", nargs="+", required=True)
    ap.add_argument("--young", nargs="+", required=True)
    a = ap.parse_args()
    fig, ax = plt.subplots(figsize=(11, 4))
    allrows = []
    for paths, col, lab in ((a.young, "#999999", "fondateurs jeunes (v1)"), (a.stable, "#5b4fd6", "fondateurs stables (D-014)")):
        for i, p in enumerate(paths):
            s, rate = stats(p)
            allrows.append((Path(p).name, s))
            ax.plot(np.arange(rate.size), rate, color=col, lw=1.4, label=lab if i == 0 else None)
    names = list(allrows[0][1])
    print(f"{'':36s}" + "".join(f"{n:>14s}" for n, _ in allrows))
    for k in names:
        print(f"{k:36s}" + "".join(f"{s[k]:14.3f}" for _, s in allrows))
    ax.set_title("Naissances pour 1000 habitants, par an", loc="left", fontweight="bold")
    ax.set_xlabel("année")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False)
    fig.tight_layout()
    out = Path(a.stable[0]).parent / "founders.png"
    fig.savefig(out, dpi=110)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
