"""The Atlas's math (B9, docs/ANALYSIS.md "The Atlas"). Pure functions; a world = the list of one number's values, one per seed."""
from __future__ import annotations

import math

import numpy as np

from bets import pooled_sd


def mean_range(m: int) -> float:
    """R(M) = ∫ [1 − Φ^M − (1 − Φ)^M] dz: the mean range of M independent normal numbers of sd 1."""
    z = np.linspace(-9, 9, 3601)
    phi = np.array([0.5 * (1 + math.erf(v / math.sqrt(2))) for v in z])
    f = 1 - phi ** m - (1 - phi) ** m
    return float(((f[1:] + f[:-1]) / 2).sum() * (z[1] - z[0]))


def moved(worlds, min_seeds: int) -> dict:
    """{spread s, span (max m − min m) / s, luck R(M) · mean(1/√n)} over the worlds with min_seeds seeds."""
    ok = [w for w in worlds if len(w) >= min_seeds]
    s = pooled_sd(ok)
    if len(ok) < 2:
        return {"spread": s, "span": None, "luck": None}
    m = [float(np.mean(w)) for w in ok]
    return {"spread": s, "span": None if s is None else (max(m) - min(m)) / s,
            "luck": mean_range(len(ok)) * float(np.mean([1 / math.sqrt(len(w)) for w in ok]))}


def tips(xs, worlds, s, min_seeds: int, min_values: int, spreads: float) -> list[list[float]]:
    """The steps [x_k, x_{k+1}] where |m_{k+1} − m_k| > spreads · s, between neighbours that both have min_seeds seeds."""
    if s is None or len(xs) < min_values:
        return []
    return [[a, b] for a, b, u, v in zip(xs, xs[1:], worlds, worlds[1:])
            if min(len(u), len(v)) >= min_seeds and abs(np.mean(v) - np.mean(u)) > spreads * s]


def twist(grid, min_seeds: int) -> dict:
    """Two knobs ("Two knobs"): grid[i][j] = a world's values. {spread s, rows and cols: the span of each knob's averages,
    twist rms(c_ij) / s, luck}; all None but s unless every world has min_seeds seeds."""
    flat = [w for row in grid for w in row]
    s = pooled_sd([w for w in flat if len(w) >= min_seeds])
    n_i, n_j = len(grid), len(grid[0])
    if s is None or min(n_i, n_j) < 2 or any(len(w) < min_seeds for w in flat):
        return {"spread": s, "rows": None, "cols": None, "twist": None, "luck": None}
    m = np.array([[np.mean(w) for w in row] for row in grid])
    a, b = m.mean(1), m.mean(0)
    c = m - a[:, None] - b[None, :] + m.mean()
    luck = math.sqrt((1 - 1 / n_i) * (1 - 1 / n_j) * float(np.mean([1 / len(w) for w in flat])))
    return {"spread": s, "rows": float(np.ptp(a)) / s, "cols": float(np.ptp(b)) / s,
            "twist": float(np.sqrt((c ** 2).mean())) / s, "luck": luck}
