"""Do the two lucks obey the same laws? (MODEL.md A15, check 4)

    python analysis/luck_check.py [seeds] [years] [n0] [workers]

Each seed is run twice, with one sequence (stream) and with personal dice: same founders, other
luck. For each outcome the paired differences d_s = personal - stream give t = mean(d) / (sd(d) / sqrt(n)).
Chosen before looking: the lucks agree if |t| < 3 for the five outcomes.
"""
from __future__ import annotations

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

OUTCOMES = ("births", "deaths", "population", "happiness", "gini")


def gini(x):
    x = np.sort(np.asarray(x, float))
    return float(2 * (np.arange(1, x.size + 1) * x).sum() / (x.size * x.sum()) - (x.size + 1) / x.size)


def paired_t(a, b):
    d = np.asarray(b, float) - np.asarray(a, float)
    se = d.std(ddof=1) / np.sqrt(d.size)
    return float(d.mean()), float(se), float(d.mean() / se) if se else 0.0


def one(job):
    from lifesim.config import load
    from lifesim.sim import World
    seed, kind, years, n0 = job
    cfg = load(ROOT / "config" / "default.yaml", [f"sim.n0={n0}", f"sim.luck={kind}"])
    w = World(cfg, seed)
    seconds = w.run(years)
    d = {k: np.array(v, float) for k, v in w.log.daily.items()}
    ids = w.st.alive_ids()
    hh = w.st.p.hh[ids]
    n = np.bincount(hh, minlength=w.st.hh.n)
    py = d["pop"].sum() / 365.0                                  # person-years lived
    return job, seconds, {"births": 1000 * d["births"].sum() / py, "deaths": 1000 * d["deaths"].sum() / py,
                          "population": d["pop"].mean(), "happiness": d["mean_H"].mean(),
                          "gini": gini(w.st.hh.m[hh] / n[hh])}


def main(seeds=12, years=60, n0=400, workers=8):
    jobs = [(s, k, years, n0) for s in range(1, seeds + 1) for k in ("stream", "personal")]
    R, T = {}, {"stream": 0.0, "personal": 0.0}
    with ProcessPoolExecutor(workers) as ex:
        for (s, k, *_), sec, out in ex.map(one, jobs):
            R[s, k] = out
            T[k] += sec / seeds
    print(f"{seeds} seeds, {years} years, n0 = {n0}; seconds per run: stream {T['stream']:.0f}, personal {T['personal']:.0f}")
    print("| outcome | stream | personal | difference | t |\n|---|---|---|---|---|")
    worst = 0.0
    for key in OUTCOMES:
        a, b = ([R[s, k][key] for s in range(1, seeds + 1)] for k in ("stream", "personal"))
        m, se, t = paired_t(a, b)
        worst = max(worst, abs(t))
        print(f"| {key} | {np.mean(a):.4g} | {np.mean(b):.4g} | {m:+.3g} ± {se:.2g} | {t:+.2f} |")
    print("AGREE" if worst < 3 else "DISAGREE", f"(largest |t| = {worst:.2f}, limit 3)")


if __name__ == "__main__":
    main(*(int(x) for x in sys.argv[1:]))
