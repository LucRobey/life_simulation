"""The experiment room's math (M20, docs/ANALYSIS.md "The experiment room"). Pure functions.

Pairs of twin worlds give one difference each, d_s = X_twin - X_base. Two tests, "more than luck" and "worth noticing",
give one of four answers.
"""
from __future__ import annotations

import math

import numpy as np

ANSWERS = ("moved", "little", "nothing", "unclear")


def false_alarm(pairs: int, k: float = 3) -> float:
    """F(S) = P(|T| > k), T Student's t with S - 1 degrees of freedom: how often a rule that does nothing looks real."""
    n = pairs - 1
    x = np.linspace(0, k, 4001)
    c = math.exp(math.lgamma((n + 1) / 2) - math.lgamma(n / 2)) / math.sqrt(n * math.pi)
    y = c * (1 + x * x / n) ** (-(n + 1) / 2)
    return float(1 - 2 * ((y[1:] + y[:-1]) / 2 * np.diff(x)).sum())


def judge(base, twin, m: float, k: float = 3, tell: float = 4) -> dict:
    """One value per pair in each world -> {answer, d, mean, sd, e, lo, hi, most, m, pairs, need, false_alarm}.
    most = the largest change still allowed, |mean| + k e. need = S*, or None when it is not above S."""
    base, twin = np.asarray(base, float), np.asarray(twin, float)
    if base.shape != twin.shape or base.size < 2:
        raise ValueError("at least two pairs")
    d = twin - base
    n, mean, sd = d.size, float(d.mean()), float(d.std(ddof=1))
    e = sd / math.sqrt(n)
    most = abs(mean) + k * e
    if abs(mean) > k * e:
        answer = "moved" if abs(mean) >= m else "little"
    else:
        answer = "nothing" if most < m else "unclear"
    need = math.ceil((tell * sd / m) ** 2 - 1e-9) if m > 0 else None
    return {"answer": answer, "d": [float(x) for x in d], "mean": mean, "sd": sd, "e": e, "lo": mean - k * e, "hi": mean + k * e,
            "most": most, "m": m, "pairs": n, "need": need if need and need > n else None, "false_alarm": false_alarm(n, k)}


def guess_word(g: float, lo: float, hi: float) -> str:
    """What a guessed change is worth against I = [lo, hi]: allowed, big, small or direction."""
    if lo <= g <= hi:
        return "allowed"
    if lo <= 0 <= hi:
        return "big"
    side = 1 if lo > 0 else -1
    if g * side < 0:
        return "direction"
    return "big" if abs(g) > max(abs(lo), abs(hi)) else "small"
