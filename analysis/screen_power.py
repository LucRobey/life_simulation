"""What the screen can see (docs/ANALYSIS.md "What the screen can see", findings/F-009). Pure functions, plus

    python analysis/screen_power.py [runs_dir] [plot.png]

which prints, from the summaries of the screen's runs: each headline number's seed spread and smallest visible shift,
then λ₂ against what a world with no memory gives. It reads summaries only and runs no world.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analysis"))

from bets import pooled_sd                                   # noqa: E402
from screen import _flat, effect, folder, values             # noqa: E402
from summary import lambda2_of                               # noqa: E402

MEMORY = ("lambda2", "rank_corr_parent_child")               # the two measures of the memory of origin in summary.json


def visible(s: float, n_lo: int, n_hi: int, k: float) -> float:
    """The smallest |m⁺ − m⁻| the screen flags beyond luck: k · s · √(1/n⁻ + 1/n⁺)."""
    return k * s * math.sqrt(1 / n_lo + 1 / n_hi)


def seeds_needed(d: float, pairs: float, k: float) -> int:
    """Seeds per world for a shift d of the rank correlation to be beyond luck, when a run's spread is the counting
    noise of its pairs alone, 1/√pairs: the smallest n with k · √(2/n) / √pairs ≤ d."""
    return math.ceil(2 * (k / (d * math.sqrt(pairs))) ** 2 - 1e-9)


def linked(n: int, rho: float, draws: int, rng) -> tuple[np.ndarray, np.ndarray]:
    """λ₂ and rank correlation of n parent–child pairs, `draws` times, when the two ranks follow a Gaussian link of
    correlation rho (rho = 0: no memory at all). Fifths are taken within the sample, as load.mobility_pairs does."""
    lam, rc = np.empty(draws), np.empty(draws)
    for i in range(draws):
        a = rng.standard_normal(n)
        b = rho * a + math.sqrt(1 - rho * rho) * rng.standard_normal(n)
        ra, rb = np.argsort(np.argsort(a)), np.argsort(np.argsort(b))
        lam[i] = lambda2_of(ra * 5 // n, rb * 5 // n)
        rc[i] = np.corrcoef(ra, rb)[0, 1]
    return lam, rc


def floor_constant(ns, draws: int, rng) -> float:
    """c of the floor: with no memory the mean λ₂ of n pairs is c / √n. The mean of λ₂ · √n over ns."""
    return float(np.mean([linked(int(n), 0.0, draws, rng)[0].mean() * math.sqrt(n) for n in ns]))


def read(runs_dir, screen: dict, default: dict) -> dict:
    """{"default": [summary per seed], "knobs": {knob: ([summaries at x⁻], [summaries at x⁺])}}; a run without a summary
    is left out. The placebo is one of the knobs, as in the app's screen."""
    def world(knob, v):
        out = []
        for seed in screen["seeds"]:
            f = Path(runs_dir) / folder(knob, v, screen["years"], seed) / "summary.json"
            if f.exists():
                out.append(json.loads(f.read_text(encoding="utf-8")))
        return out
    knobs = {}
    for knob in screen["knobs"]:
        lo, hi = values(default[knob], screen["factor"])
        knobs[knob] = (world(knob, lo), world(knob, hi))
    return {"default": world(None, None), "knobs": knobs}


def table(data: dict, key: str, k: float, min_seeds: int, placebo: str | None = None) -> dict:
    """One number of summary.json over the screen: its default mean, pooled seed spread s (over every world, the placebo's
    too, as app/panels/screen.py), smallest visible shift and, per knob but the placebo, the shift m⁺ − m⁻ and
    screen.effect's cell. Knobs ranked by |E|."""
    get = lambda runs: [float(r[key]) for r in runs if r.get(key) is not None]   # noqa: E731
    mid = get(data["default"])
    worlds = [mid] + [get(w) for pair in data["knobs"].values() for w in pair]
    s = pooled_sd([w for w in worlds if len(w) >= min_seeds])
    rows = []
    for knob, (lo, hi) in data["knobs"].items():
        lo, hi = get(lo), get(hi)
        if lo and hi and knob != placebo:
            rows.append({"knob": knob, "shift": float(np.mean(hi) - np.mean(lo))} | effect(lo, mid, hi, s, k))
    rows.sort(key=lambda r: -abs(r["E"]))
    n = len(mid)
    return {"key": key, "mean": float(np.mean(mid)), "s": s, "visible": visible(s, n, n, k), "rows": rows,
            "df": sum(len(w) - 1 for w in worlds if len(w) >= min_seeds)}


def main(argv=None) -> int:
    import yaml
    from settings import app_settings
    argv = sys.argv[1:] if argv is None else argv
    runs_dir = Path(argv[0]) if argv else ROOT / "runs"
    st = app_settings()
    sc, k, need = st["screen"], float(st["screen"]["beyond"]), int(st["compare"]["min_seeds"])
    default = _flat(yaml.safe_load((ROOT / "config" / "default.yaml").read_text(encoding="utf-8")))
    data = read(runs_dir, sc, default)
    every = data["default"] + [r for pair in data["knobs"].values() for w in pair for r in w]
    print(f"{len(every)} runs, {1 + 2 * len(data['knobs'])} worlds, {sc['years']} years, k = {k:g}")

    print("\nnumber: default mean | seed spread s | smallest visible shift (share of the default) | beyond luck | bent | mean |E|")
    tabs = {key: table(data, key, k, need, sc.get("placebo")) for key in list(st["catalog"]["headline"]) + ["rank_corr_parent_child"]}
    for key, t in tabs.items():
        r = t["rows"]
        print(f"  {key}: {t['mean']:.4g} | {t['s']:.4g} (df {t['df']}) | {t['visible']:.4g} ({100 * t['visible'] / t['mean']:.0f} %) | "
              f"{sum(x['beyond'] for x in r)} of {len(r)} | {sum(x['bent'] for x in r)} | {np.mean([abs(x['E']) for x in r]):.2f}")
        print("    " + "; ".join(f"{x['knob']} {x['shift']:+.3g} (E {x['E']:+.1f}{', bent' if x['bent'] else ''})" for x in r[:6]))
    print(f"  a knob that does nothing: mean |E| = {math.sqrt(2 / len(data['default'])) * math.sqrt(2 / math.pi):.2f}")

    n = np.array([r["n_pairs"] for r in every], float)
    lam, rc = (np.array([r[key] for r in every], float) for key in MEMORY)
    rng = np.random.default_rng(1)
    ns = np.array([250, 350, 500, 700, 900, 1100])
    draws = {int(m): linked(int(m), 0.0, 3000, rng)[0] for m in ns}
    c = float(np.mean([draws[int(m)].mean() * math.sqrt(m) for m in ns]))
    med = int(np.median(n))
    print(f"\npairs per run: {n.min():.0f} to {n.max():.0f}, median {med}; counting noise of the rank correlation 1/sqrt(n) = {1 / math.sqrt(med):.4f}")
    print(f"over the runs: lambda2 mean {lam.mean():.4f} sd {lam.std(ddof=1):.4f}; rank correlation mean {rc.mean():.4f} sd {rc.std(ddof=1):.4f}")
    print(f"share of the rank correlation's seed variance that counting explains: {(1 / med) / tabs['rank_corr_parent_child']['s'] ** 2:.2f}")
    print(f"the floor: with no memory, mean lambda2 = {c:.2f} / sqrt(n) = {c / math.sqrt(med):.3f} at n = {med}")
    print(f"lambda2 minus its floor over the runs: mean {np.mean(lam - c / np.sqrt(n)):+.4f}")

    print("\nGaussian link rho -> true lambda2 (2,000,000 pairs) | at the median n: mean lambda2, sd | mean rank correlation, sd")
    for rho in (0.0, 0.05, 0.08, 0.10, 0.15, 0.20, 0.30):
        true = linked(2_000_000, rho, 1, rng)[0][0]
        L, R = linked(med, rho, 3000, rng)
        print(f"  {rho:.2f} -> {true:.3f} | {L.mean():.3f}, {L.std():.3f} | {R.mean():.3f}, {R.std():.3f}")

    print("\nknob: shift of lambda2 | shift of its floor (from the pairs alone) | shift of the rank correlation | pairs at x-, x+")
    shifts = []
    for row in tabs["lambda2"]["rows"]:
        lo, hi = data["knobs"][row["knob"]]
        fl = np.mean([c / math.sqrt(r["n_pairs"]) for r in hi]) - np.mean([c / math.sqrt(r["n_pairs"]) for r in lo])
        rcs = next(x["shift"] for x in tabs["rank_corr_parent_child"]["rows"] if x["knob"] == row["knob"])
        shifts.append((row["knob"], row["shift"], float(fl)))
        if len(shifts) <= 6:
            print(f"  {row['knob']}: {row['shift']:+.3f} | {fl:+.3f} | {rcs:+.3f} | "
                  f"{np.mean([r['n_pairs'] for r in lo]):.0f}, {np.mean([r['n_pairs'] for r in hi]):.0f}")
    seen, fl = np.array([x[1] for x in shifts]), np.array([x[2] for x in shifts])
    print(f"correlation of the two shifts over {len(shifts)} knobs: {np.corrcoef(seen, fl)[0, 1]:.2f}")

    print("\nseeds per world to see a shift d of the rank correlation:")
    for pairs in (med, 3400):
        print(f"  {pairs} pairs per run: " + "; ".join(f"d = {d}: {seeds_needed(d, pairs, k)}" for d in (0.10, 0.05, 0.03)))

    if len(argv) > 1:
        plot(argv[1], n, lam, ns, draws, c, shifts, tabs["lambda2"]["visible"])
        print("\nplot:", argv[1])
    return 0


def plot(path, n, lam, ns, draws, c, shifts, vis) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(12.5, 4.8))
    a, b = ax
    xs = np.linspace(ns.min(), ns.max(), 60)
    q = np.array([[np.quantile(draws[int(m)], p) for p in (.05, .95)] for m in ns])
    a.fill_between(ns, q[:, 0], q[:, 1], color="#bbbbbb", alpha=.5, lw=0, label="no memory at all: 5–95 % of λ₂")
    a.plot(xs, c / np.sqrt(xs), color="#555555", lw=1.5, label=f"no memory: mean λ₂ = {c:.2f} / √n")
    a.scatter(n, lam, s=14, color="#2a6f97", alpha=.75, lw=0, label=f"the screen's {len(n)} runs")
    a.set_xlabel("parent–child pairs in the run, n")
    a.set_ylabel("λ₂ of the run")
    a.set_title("λ₂ of every run against what no memory gives", fontsize=11)
    a.set_ylim(0, .25)
    a.legend(frameon=False, fontsize=9)
    seen, fl = np.array([x[1] for x in shifts]), np.array([x[2] for x in shifts])
    b.axhspan(-vis, vis, color="#dddddd", lw=0, label=f"within luck: |shift| < {vis:.3f}")
    b.plot([-.05, .05], [-.05, .05], color="#555555", lw=1, ls="--", label="shift = what the change of n alone gives")
    b.scatter(fl, seen, s=22, color="#c1121f", lw=0)
    for knob, y, x in shifts[:4]:
        b.annotate(knob.split(".")[1], (x, y), textcoords="offset points", xytext=(5, 3), fontsize=8)
    b.set_xlabel("shift of the floor between half and double (from n alone)")
    b.set_ylabel("shift of λ₂ seen")
    b.set_title("Each knob: its shift of λ₂ against its shift of the floor", fontsize=11)
    b.set_ylim(-.1, .1)
    b.legend(frameon=False, fontsize=9, loc="lower right")
    for x in ax:
        x.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=130)


if __name__ == "__main__":
    raise SystemExit(main())
