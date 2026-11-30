"""Heredity (MODEL.md A2, decision D-008). The one place where genes are made and passed on.

Genes live on the real line; the observable trait is sigmoid(gene) in (0, 1).
Inheritance is Mendelian (haploid, free recombination): for each gene the child copies the
mother's or the father's value with probability 1/2, then mutates with probability mu.
Pure functions: they take the RNG and arrays, and return arrays.
"""
import numpy as np


def sigmoid(g):
    return 1.0 / (1.0 + np.exp(-g))


def founder_genomes(rng, cfg, n: int, k: int) -> np.ndarray:
    return rng.normal(0.0, cfg.genetics.sigma_founder, size=(n, k))


def inherit(rng, cfg, g_mother: np.ndarray, g_father: np.ndarray) -> np.ndarray:
    """Child genomes from parents' genomes (rows = children)."""
    gc = cfg.genetics
    from_mother = rng.random(g_mother.shape) < 0.5
    child = np.where(from_mother, g_mother, g_father)
    mutates = rng.random(child.shape) < gc.mu
    child = child + mutates * rng.normal(0.0, gc.sigma_mut, size=child.shape)
    return child
