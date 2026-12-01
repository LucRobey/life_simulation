"""Heredity (MODEL.md A2, decision D-008). The one place where genes are made and passed on.

Genes live on the real line; the observable trait is sigmoid(gene) in (0, 1).
Inheritance is Mendelian (haploid, free recombination): for each gene the child copies the
mother's or the father's value with probability 1/2, then mutates with probability mu.
Pure functions: they take the RNG and arrays, and return arrays.
"""
import numpy as np

from .state import GENES, GI, TRAITS


def sigmoid(g):
    return 1.0 / (1.0 + np.exp(-g))


def founder_genomes(rng, cfg, n: int) -> np.ndarray:
    """Founders: trait genes ~ N(0, sigma_founder^2); preference genes ~ N(0, sigma_pref^2);
    pickiness theta ~ N(theta0, sigma_pref^2) (MODEL.md A2, A11)."""
    gc = cfg.genetics
    g = np.empty((n, len(GENES)))
    nt = len(TRAITS)
    g[:, :nt] = rng.normal(0.0, gc.sigma_founder, size=(n, nt))
    g[:, nt:] = rng.normal(0.0, gc.sigma_pref, size=(n, len(GENES) - nt))
    g[:, GI["theta"]] += gc.theta0
    g[:, GI["d_child"]] = rng.normal(gc.g0_delta, gc.sigma_founder, size=n)   # desire (A12)
    g[:, GI["altruism"]] = rng.normal(gc.g0_alpha, gc.sigma_founder, size=n)  # altruism (A13)
    return g


def altruism(genome: np.ndarray) -> np.ndarray:
    """Altruism alpha = sigmoid(gene): how much one's children count (MODEL.md A13)."""
    return sigmoid(genome[:, GI["altruism"]])


def desire(genome: np.ndarray) -> np.ndarray:
    """Desire for children delta = sigmoid(gene) (MODEL.md A12)."""
    return sigmoid(genome[:, GI["d_child"]])


def traits_of(genome: np.ndarray) -> np.ndarray:
    """Observable traits = sigmoid of the trait genes."""
    return sigmoid(genome[:, :len(TRAITS)])


def inherit(rng, cfg, g_mother: np.ndarray, g_father: np.ndarray) -> np.ndarray:
    """Child genomes from parents' genomes (rows = children)."""
    gc = cfg.genetics
    from_mother = rng.random(g_mother.shape) < 0.5
    child = np.where(from_mother, g_mother, g_father)
    mutates = rng.random(child.shape) < gc.mu
    child = child + mutates * rng.normal(0.0, gc.sigma_mut, size=child.shape)
    return child
