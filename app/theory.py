"""Theory against the runs (T7, docs/MODEL.md C6): a rule's closed-form prediction drawn under what
the runs of the current world did, one faint line per seed. Nothing is fitted to the runs.

Each prediction is prediction(cfg, runs, settings) -> a curve board (docs/APP.md 8.5) with "say"
and "legend"; runs = [(seed, run folder)] of the current world (digested runs only). The theory
uses the formulas of MODEL.md C6, written once here.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pyarrow.parquet as pq



def _clean(a):
    return [None if v is None or not np.isfinite(v) else float(v) for v in np.asarray(a, float)]


def _seed(se, label, y, x=None):
    out = {"label": label, "y": _clean(y), "role": "seed", "seed": se}
    if x is not None:
        out["x"] = _clean(x)
    return out


# ---------------------------------------------------------------- C6.1 neutral gene variance
def variance_path(V0: float, Ne, mu: float, sigma_m: float) -> np.ndarray:
    """V_{k+1} = V_k (1 - 1/N_e,k) + mu sigma_m^2 from V_0 (MODEL.md C6.1); len(Ne) + 1 values."""
    out = [float(V0)]
    for n in Ne:
        out.append(out[-1] * (1.0 - 1.0 / float(n)) + mu * sigma_m ** 2)
    return np.array(out)


def v_star(Ne, mu: float, sigma_m: float) -> float:
    """V* = harmonic mean of N_e x mu sigma_m^2 (MODEL.md C6.1)."""
    Ne = np.asarray(Ne, float)
    return float(Ne.size / np.sum(1.0 / Ne) * mu * sigma_m ** 2)


def genes_prediction(cfg, runs, settings) -> dict:
    neutral = list(settings["theory"]["neutral_genes"])
    mu, sm = float(cfg.genetics.mu), float(cfg.genetics.sigma_mut)
    series, V0s, Nes, seeds = [], [], [], []
    for seed, run_dir in runs:
        path = Path(run_dir) / "digest" / "genes.parquet"
        if not path.exists():
            continue
        g = pq.read_table(path, columns=["gen", "gene", "V", "Ne"]).to_pandas()
        if g.empty:
            continue
        seeds.append(seed)
        ne = g.drop_duplicates("gen").sort_values("gen")["Ne"].to_numpy(float)
        Nes.append(ne)
        for gene in neutral:
            mine = g[g.gene == gene].sort_values("gen")
            if mine.empty:
                continue
            V0s.append(float(mine.V.iloc[0]))
            series.append(_seed(seed, f"seed {seed}, gene {gene}", mine.V.to_numpy(float), mine.gen.to_numpy(float)))
    if not series:
        raise LookupError("No run of this world has gene generations in its digest yet.")
    K = min(len(n) for n in Nes)
    ne = np.array([len(Nes) / sum(1.0 / n[k] for n in Nes) for k in range(K)])   # harmonic mean over seeds
    path = variance_path(float(np.mean(V0s)), ne[:-1], mu, sm)
    vs = v_star(ne, mu, sm)
    x = np.arange(K, dtype=float)
    out = {"x": _clean(x), "xlabel": "generation (30 years each; 0 = the founders)", "ylabel": "variance of a neutral gene",
           "xint": True, "ymin": 0.0, "ymax": 1.2,
           "series": [{"label": "theory: V′ = V (1 − 1/Nₑ) + μσₘ²", "y": _clean(path), "role": "main"}, *series],
           "lines": [{"y": vs, "label": f"V* = Nₑ μ σₘ² = {vs:.2f}"}], "seeds": seeds}
    drift = abs(path[-1] - path[0])
    runs_last = [s["y"][-1] for s in series if s["y"] and s["y"][-1] is not None]
    out["say"] = (f"Theory: from V₀ = {path[0]:.2f} the variance should drift towards V* = {vs:.2f} (Nₑ ≈ {ne.mean():.0f}, "
                  f"μ = {mu:g}, σₘ = {sm:g}), so in {K - 1} generations it moves by only {drift:.3f}. "
                  f"The runs' neutral genes end between {min(runs_last):.2f} and {max(runs_last):.2f}.")
    out["legend"] = (f"The thick line is the prediction of MODEL.md C6.1, started at the founders' measured variance and "
                     f"stepped with each generation's measured Nₑ; the dashed line is its fixed point V*. Each faint line is "
                     f"the variance of a dormant gene ({', '.join(neutral)}: inherited, used by no rule) in one seed's digest.")
    return out


# ---------------------------------------------------------------- C6.2 Malthusian population
def malthus_band(cfg, p_ratio) -> tuple[float, float] | None:
    """N* = N_ref (p*/p0)^(1/eta) for p*/p0 in p_ratio (MODEL.md C6.2); None when eta = 0."""
    eta = float(cfg.malthus.eta) if "malthus" in cfg else 0.0
    if eta <= 0:
        return None
    lo, hi = (float(cfg.malthus.N_ref) * float(r) ** (1.0 / eta) for r in p_ratio)
    return lo, hi


def food_price_prediction(cfg, runs, settings) -> dict:
    band = malthus_band(cfg, settings["theory"]["p_ratio"])
    series, seeds, years = [], [], None
    for seed, run_dir in runs:
        path = Path(run_dir) / "digest" / "yearly_totals.parquet"
        if not path.exists():
            continue
        t = pq.read_table(path, columns=["year", "pop"]).to_pandas().sort_values("year")
        seeds.append(seed)
        series.append(_seed(seed, f"seed {seed}", t["pop"].to_numpy(float), t["year"].to_numpy(float)))
        years = t["year"].to_numpy(float) if years is None or t["year"].size > years.size else years
    if not series:
        raise LookupError("No run of this world has yearly totals in its digest yet.")
    by = [dict(zip(s["x"], s["y"])) for s in series]
    mean = [float(np.mean([b[y] for b in by if b.get(y) is not None])) if any(b.get(y) is not None for b in by) else None
            for y in years]
    out = {"x": _clean(years), "xlabel": "year", "ylabel": "people alive N", "xint": True, "ymin": 0.0,
           "series": [{"label": "mean of the seeds", "y": mean, "role": "main"}, *series], "seeds": seeds,
           "lines": [{"y": float(cfg.malthus.N_ref), "label": "N_ref: food at the base price"}]}
    late = [v for v in mean[len(mean) * 2 // 3:] if v is not None]
    if band is None:
        out["say"] = "This world has no Malthusian limit (η = 0): the price never rises, so the theory predicts no ceiling."
    else:
        lo, hi = band
        out["band"] = {"lo": [lo] * len(years), "hi": [hi] * len(years)}
        r = settings["theory"]["p_ratio"]
        where = "inside" if late and lo <= np.mean(late) <= hi else "below" if late and np.mean(late) < lo else "above"
        out["say"] = (f"Theory (A10): the population stops where food costs p*/p₀ ≈ {r[0]:g}–{r[1]:g}, so N* ≈ {lo:.0f}–{hi:.0f} "
                      f"(N_ref = {float(cfg.malthus.N_ref):g}, η = {float(cfg.malthus.eta):g}). Over the last third of the years the "
                      f"seeds' mean is {np.mean(late):.0f}: {where} the band.")
    out["legend"] = ("The shaded band is the Malthusian ceiling of MODEL.md C6.2 (A10's hand estimate, made for births that ignore "
                     "money); each faint line is one seed's population, the thick line their mean; the dashed line is N_ref.")
    return out


# ---------------------------------------------------------------- C6.3 Gompertz survival
def survival(cfg, ages) -> np.ndarray:
    """S(a) = exp(-(a_G / b_G)(e^(b_G a) - 1)): Gompertz survival without starvation (MODEL.md A7, C6.3)."""
    mc = cfg.mortality
    return np.exp(-(mc.a_G / mc.b_G) * np.expm1(mc.b_G * np.asarray(ages, float)))


def mortality_prediction(cfg, runs, settings) -> dict:
    from summary import burn_years
    a0, a1 = settings["theory"]["ages"]
    ages = np.arange(int(a0), int(a1) + 1, dtype=float)
    S = survival(cfg, ages)
    series, seeds, n_dead = [], [], []
    for seed, run_dir in runs:
        path = Path(run_dir) / "events.parquet"
        if not path.exists():
            continue
        import json
        meta = json.loads((Path(run_dir) / "meta.json").read_text(encoding="utf-8"))
        burn = burn_years(float(meta.get("years") or 0), settings["summary"])
        e = pq.read_table(path, columns=["type", "value", "year"], filters=[("type", "=", "death")])
        age = e.column("value").to_numpy()[e.column("year").to_numpy() >= burn]
        if not age.size:
            continue
        seeds.append(seed)
        n_dead.append(age.size)
        series.append(_seed(seed, f"seed {seed}", [(age >= a).mean() for a in ages]))
    if not series:
        raise LookupError("No run of this world still has its events (deaths) on disk.")
    med = float(np.interp(0.5, S[::-1], ages[::-1]))
    out = {"x": _clean(ages), "xlabel": "age", "ylabel": "share reaching this age",
           "xint": True, "ymin": 0.0, "ymax": 1.0,
           "series": [{"label": "theory: Gompertz survival S(a)", "y": _clean(S), "role": "main"}, *series],
           "lines": [{"x": med, "label": f"median {med:.0f}"}], "seeds": seeds}
    meds = [float(np.interp(0.5, np.array(s["y"][::-1], float), ages[::-1])) for s in series]
    out["say"] = (f"Theory (A7): without starvation half of a stationary population dies before {med:.0f}. In the runs, "
                  f"half of the {sum(n_dead):,} dead after the burn-in died before {min(meds):.0f}–{max(meds):.0f}"
                  + (" (starvation and a growing population pull the runs below the curve)." if max(meds) < med - 1 else "."))
    out["legend"] = ("The thick line is the survival curve of the model's Gompertz hazard (MODEL.md C6.3); each faint line is, in one "
                     "seed, the share of the people who died after the burn-in who had reached that age. The runs are only "
                     "comparable when the population is nearly stationary.")
    return out
