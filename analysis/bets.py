"""The Betting Book's math (G1, docs/ANALYSIS.md "The Betting Book"). Pure functions.

A world = the list of one number's values, one per seed. worlds[0] is the known one (the default).
"""
from __future__ import annotations

import math

import numpy as np


def pooled_sd(worlds) -> float | None:
    """s = √(Σ (n_k − 1) s_k² / Σ (n_k − 1)); None when no world has two seeds or no seed varies."""
    ss = sum(((np.asarray(w, float) - np.mean(w)) ** 2).sum() for w in worlds if len(w) > 1)
    df = sum(len(w) - 1 for w in worlds if len(w) > 1)
    s = math.sqrt(ss / df) if df else 0.0
    return s if s > 1e-12 else None


def miss(guess, means, s) -> float | None:
    """(1/K) Σ |g_k − m_k| / s."""
    return None if s is None else float(np.mean(np.abs(np.asarray(guess, float) - np.asarray(means, float))) / s)


def floor(ns) -> float:
    """What the true means would score: (1/K) Σ √(2 / (π n_k))."""
    return float(np.mean([math.sqrt(2 / (math.pi * n)) for n in ns]))


def judge(guess, worlds) -> dict:
    """worlds[0] = the known world, worlds[k] = the one guess[k − 1] is about."""
    if len(worlds) != len(guess) + 1:
        raise ValueError("one guess per world after the first")
    mean = [float(np.mean(w)) for w in worlds]
    s = pooled_sd(worlds)
    return {"mean": mean, "n": [len(w) for w in worlds], "spread": s,
            "sd": [float(np.std(w, ddof=1)) if len(w) > 1 else None for w in worlds],
            "score": miss(guess, mean[1:], s), "nothing": miss([mean[0]] * len(guess), mean[1:], s),
            "floor": floor([len(w) for w in worlds[1:]])}
