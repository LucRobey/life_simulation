"""Leslie-matrix analysis of a run: are the waves demographic echoes?

The female population by single year of age n_a(t) evolves as n(t+1) = L n(t):
  L[0, a]   = f_a · s_0    daughters born per woman of age a, surviving their first year
  L[a+1, a] = s_a          probability a woman of age a survives one year
f_a is measured in the run (after burn-in); s_a comes from the Gompertz law of the config.
Eigenvalues: λ1 (real) = yearly growth factor; λ2 = |λ2| e^{iθ} gives waves of period 2π/θ
that shrink by |λ2|/λ1 each year relative to the trend.

Usage: python analysis/leslie.py runs/<run> [--burn 30]
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from load import Run  # noqa: E402

AMAX = 100


def leslie(run: Run, burn: float):
    y, e = run.yearly, run.events
    aG, bG = run.param("a_G"), run.param("b_G")
    ages = np.arange(AMAX + 1)
    cum = lambda x: aG / bG * (np.exp(bG * x) - 1.0)  # noqa: E731  cumulative Gompertz hazard
    s = np.exp(-(cum(ages + 1.0) - cum(ages)))        # one-year survival

    # women-years at each age (yearly snapshots after burn-in)
    k = (y["year"] >= burn) & (y["sex"] == 0)
    wy = np.bincount(np.floor(y["age"][k]).astype(int), minlength=AMAX + 1)[: AMAX + 1].astype(float)
    # births by mother's age (age at the event)
    b = (e["type"] == "birth") & (e["year"] >= burn)
    mothers = e["other"][b]
    bday = {}
    by = y["id"], y["year"], y["age"]
    # birth year of every person from snapshots: year - age
    for i, yr, ag in zip(*by):
        bday.setdefault(int(i), yr + 1 - ag)
    mage = np.array([yr - bday.get(int(m), np.nan) for m, yr in zip(mothers, e["year"][b])])
    mage = mage[np.isfinite(mage)]
    births = np.bincount(np.floor(mage).astype(int), minlength=AMAX + 1)[: AMAX + 1].astype(float)
    f = np.where(wy > 0, births / np.maximum(wy, 1), 0.0) * 0.5   # daughters per woman-year

    L = np.zeros((AMAX + 1, AMAX + 1))
    L[0, :] = f * s[0]
    L[np.arange(1, AMAX + 1), np.arange(AMAX)] = s[:-1]
    ev = np.linalg.eigvals(L)
    ev = ev[np.argsort(-np.abs(ev))]
    lam1 = ev[0].real
    comp = ev[1:][np.abs(ev[1:].imag) > 1e-9]
    lam2 = comp[0]
    period = 2 * np.pi / abs(np.angle(lam2))
    damp = abs(lam2) / lam1
    mean_age = (np.arange(AMAX + 1) * f * np.cumprod(np.r_[1, s[:-1]])).sum() / (f * np.cumprod(np.r_[1, s[:-1]])).sum()
    return {"lambda1": lam1, "growth_pct_per_year": 100 * (lam1 - 1), "lambda2_abs": abs(lam2),
            "period_years": period, "damping_per_year": damp,
            "half_life_years": np.log(0.5) / np.log(damp), "mean_age_at_birth": mean_age,
            "TFR": 2 * f.sum(), "fertility": f.tolist()}


def observed_period(run: Run, start=10):
    d = run.daily
    yrs = np.floor(d["year"]).astype(int)
    births = np.bincount(yrs, weights=d["births"])[start:-1]
    t = np.arange(births.size)
    trend = np.polyval(np.polyfit(t, births, 2), t)
    x = births - trend
    ac = [np.corrcoef(x[:-lag], x[lag:])[0, 1] for lag in range(1, min(70, x.size - 10))]
    lag = int(np.argmax(ac[15:]) + 16)     # first strong positive peak after 15 years
    return {"observed_period_years": lag, "autocorr_at_peak": float(ac[lag - 1])}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("--burn", type=float, default=30)
    a = ap.parse_args()
    r = Run(a.run)
    out = leslie(r, a.burn)
    out.update(observed_period(r))
    print(json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in out.items() if k != "fertility"}, indent=2))


if __name__ == "__main__":
    main()
