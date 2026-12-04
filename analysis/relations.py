"""One column against another: the relation explorer (docs/ANALYSIS.md "P4", APP.md 9.9, M10).

Pure functions on arrays; app/panels/relations.py picks the observations (group, years, one per
household when both columns are household ones) and caches the answers.

- binned: B equal-count bins of x (edges = quantiles of x over the observations); per bin the mean
  of x (geometric on a log axis), ȳ_b, its cluster-robust se
      se_b² = G_b/(G_b − 1) · Σ_g (Σ_{obs of g in b} (y − ȳ_b))² / n_b²
  (the observations of one person, or household, are summed before squaring), the band
  ȳ_b ± 1.96 se_b, n_b and G_b.
- slope: OLS y = a + β u + e, u = x or ln x, with the same clustered variance
      Var β̂ = G/(G − 1) · Σ_g (Σ_{obs of g} ũ ê)² / (Σ ũ²)²,  ũ = u − ū;  z = β̂ / se.
- log_axis: no x below 0 and, over the x > 0, q99 / q1 > relation.log_ratio and the median would fall in
  the first of `bins` equal bins between q1 and q99 (the zeros are then left out; the rule of B3).
"""
from __future__ import annotations

import numpy as np

Z95 = 1.96


def _cluster_sum(cluster: np.ndarray, v: np.ndarray) -> np.ndarray:
    """Σ over each cluster of v (one number per cluster)."""
    _, inv = np.unique(cluster, return_inverse=True)
    return np.bincount(np.asarray(inv).ravel(), weights=v)


def clustered_se(y, cluster) -> tuple[float, float, int, int]:
    """(ȳ, cluster-robust se, n, G) of one bin: se² = G/(G−1) Σ_g (Σ (y − ȳ))² / n²."""
    y = np.asarray(y, float)
    n = y.size
    if n == 0:
        return np.nan, np.nan, 0, 0
    m = float(y.mean())
    s = _cluster_sum(np.asarray(cluster), y - m)
    G = s.size
    if G < 2:
        return m, np.nan, n, G
    return m, float(np.sqrt(G / (G - 1) * (s ** 2).sum() / n ** 2)), n, G


def equal_count_bins(x, bins: int) -> np.ndarray:
    """Bin index 0..bins-1 of each x: edges = the quantiles k/bins of x (ties stay in one bin)."""
    x = np.asarray(x, float)
    edges = np.quantile(x, np.linspace(0, 1, bins + 1))
    return np.clip(np.searchsorted(edges[1:-1], x, side="right"), 0, bins - 1)


def log_axis(x, ratio: float = 20, bins: int = 15) -> bool:
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    if x.size == 0 or x.min() < 0:
        return False
    x = x[x > 0]                                  # on a log axis the zeros are left out (ANALYSIS.md P4)
    if x.size == 0:
        return False
    q1, q50, q99 = np.quantile(x, [0.01, 0.5, 0.99])
    return bool(q1 > 0 and q99 / q1 > ratio and q50 < q1 + (q99 - q1) / bins)


def binned(x, y, cluster, bins: int = 15, log: bool = False) -> dict:
    """The curve of the relation explorer: per equal-count bin of x, {x, y, se, lo, hi, n, people}."""
    x, y, cluster = np.asarray(x, float), np.asarray(y, float), np.asarray(cluster)
    ok = np.isfinite(x) & np.isfinite(y) & ((x > 0) if log else True)
    x, y, cluster = x[ok], y[ok], cluster[ok]
    out = {k: [] for k in ("x", "y", "se", "lo", "hi", "n", "people")}
    if x.size < 2:
        return out
    b = equal_count_bins(x, min(bins, x.size))
    for k in np.unique(b):
        m = b == k
        yb, se, n, G = clustered_se(y[m], cluster[m])
        xb = float(np.exp(np.log(x[m]).mean())) if log else float(x[m].mean())
        for key, v in (("x", xb), ("y", yb), ("se", se), ("lo", yb - Z95 * se), ("hi", yb + Z95 * se),
                       ("n", n), ("people", G)):
            out[key].append(v)
    return out


def slope(x, y, cluster, log: bool = False) -> dict:
    """{b, se, z, n, G}: OLS of y on x (or ln x) with the cluster-robust se of the module doc."""
    x, y, cluster = np.asarray(x, float), np.asarray(y, float), np.asarray(cluster)
    ok = np.isfinite(x) & np.isfinite(y) & ((x > 0) if log else True)
    u, y, cluster = (np.log(x[ok]) if log else x[ok]), y[ok], cluster[ok]
    n = u.size
    if n < 3:
        return {"b": None, "se": None, "z": None, "n": n, "G": 0}
    ut = u - u.mean()
    suu = float(ut @ ut)
    if suu <= 0:
        return {"b": None, "se": None, "z": None, "n": n, "G": 0}
    b = float(ut @ y) / suu
    e = y - y.mean() - b * ut
    s = _cluster_sum(cluster, ut * e)
    G = s.size
    if G < 2:
        return {"b": b, "se": None, "z": None, "n": n, "G": G}
    se = float(np.sqrt(G / (G - 1) * (s ** 2).sum()) / suu)
    return {"b": b, "se": se, "z": b / se if se > 0 else None, "n": n, "G": G}
