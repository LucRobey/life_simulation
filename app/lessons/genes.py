"""The genes lesson (docs/MODEL.md C9.9): which characters spread?"""
from __future__ import annotations

import math

import numpy as np

from .. import notions as N
from ..notions import S, board
from . import kit
from .kit import Lesson, Try, new, num, with_guess


def lost(n):
    """(1/2)^n: the chance that none of n children copies a gene only one parent carries, mutations left out (A2)."""
    return 0.5 ** np.asarray(n, float)


def wander(G, N_: float, V: float = 1.0):
    """σ_G = sqrt(G V / N): the typical distance an idle gene's mean moves in G generations of N parents (C1)."""
    return np.sqrt(np.asarray(G, float) * V / N_)


def generations(run_dir) -> dict:
    import digest
    try:
        d = digest.read_part(run_dir, "genes")
    except FileNotFoundError:
        raise LookupError("This run's digest is older than the app: compute it again.") from None
    if not d["gen"].size:
        raise LookupError("This run is too short: no two generations have grown up yet.")
    return d


def gene_name(g: str) -> str:
    from selection import GENE_NAMES
    return GENE_NAMES.get(g, g)


def look(cfg, run_dir, year) -> dict:
    d = generations(run_dir)
    last = d["gen"] == d["gen"].max()
    traits = last & np.isin(d["gene"], list("IDAWPCG"))
    k = np.flatnonzero(traits)[np.argmax(np.abs(d["D"][traits]))]
    name, idle = str(d["gene"][k]), "W"
    pick = lambda g: d["D"][d["gene"] == g][np.argsort(d["gen"][d["gene"] == g])]                     # noqa: E731
    x = np.sort(d["gen"][d["gene"] == name])
    series = [(gene_name(name), pick(name))] + ([(f"dashed: {gene_name(idle)}", pick(idle))] if name != idle else [])
    say = (f"In {num(x[-1])} generations, the gene of {gene_name(name)} moved the most among the characters: {'up' if d['D'][k] > 0 else 'down'} by {num(abs(d['D'][k]))}. "
           + (f"The gene of warmth: {num(abs(pick(idle)[-1]))}." if name != idle else ""))
    return {"claim": "She has her father's temper and her mother's laugh.", "say": say.strip(),
            "board": board(x, series, "generation (30 years each)", f"move of the average gene: {gene_name(name)}", xint=True)}


def build(cfg) -> list[dict]:
    mu, sm = float(cfg.genetics.mu), float(cfg.genetics.sigma_mut)
    return [
        {"title": "From parents to child", "rule": "genes", "steps": [
            {"tex": r"g_{\text{child}} = " + new(r"g_{\text{mother}} \ \text{or}\ g_{\text{father}}"), "words": "a child's gene = the mother's or the father's",
             "say": "For each gene, a coin flip decides who is copied. It is a copy, never a mix: a child of extremes is not average."},
            {"tex": r"g_{\text{child}} = g_{\text{mother}} \ \text{or}\ g_{\text{father}} " + new(r"+\ \text{mutation}"), "words": "a child's gene = the mother's or the father's, sometimes a little changed",
             "say": f"{num(100 * mu)} times in 100 the copy slips a little (by about {num(sm)}). It is the only source of anything new."}]},
        {"title": "From gene to character", "rule": "genes", "steps": [
            {"tex": "T = " + new(r"\sigma(g)"), "words": "a character = its gene, brought between 0 and 1",
             "say": "A gene can be any number. The curve σ turns it into a character between 0 and 1: discipline, patience, warmth…"},
            {"tex": new(r"\bar g_{\text{next}} - \bar g") + r" = \text{selection} + \text{luck}", "words": "how the average gene moves = selection + luck",
             "say": "Nobody rewards a character. It spreads if its carriers raise more children than others, or by luck."}]}]


def try_lost(cfg, settings, v, guess) -> dict:
    n = max(0, round(S(v, "n", 3)))
    x = np.arange(0, max(int(settings["kids"]), n) + 1)
    answer = 100 * float(lost(n))
    say = (f"{num(answer, 1)} times in 100 no child has it, and it is gone for ever. "
           "Its worth had nothing to do with it: only coins were flipped.")
    return {"answer": answer, "say": say,
            "board": board(x, [("the gene is lost", 100 * lost(x))], "children", "times in 100 that the gene is lost", xint=True, ymax=100, bars=True,
                           lines=[{"x": n, "label": ""}, *with_guess(guess, answer, 100, axis="y", digits=1)])}


def try_drift(cfg, settings, v, guess) -> dict:
    G, parents = max(1, round(S(v, "G", 10))), max(2.0, S(v, "N", 300))
    x = np.linspace(0, max(int(settings["generations"]), G), 101)
    answer = float(wander(G, parents))
    say = (f"About {num(answer)}, without any reason. Four times more parents would halve it; four times more generations would double it. "
           f"To call it more than luck, a gene should have moved by {num(2 * answer)} or more.")
    return {"answer": answer, "say": say,
            "board": board(x, [("the typical distance", wander(x, parents)), ("dashed: luck goes further 1 time in 20", 2 * wander(x, parents))], "generations",
                           "distance moved by luck", xint=True, ymax=max(1.05 * guess, 2.1 * float(wander(x[-1], parents))),
                           lines=[{"x": G, "label": ""}, *with_guess(guess, answer, max(1.05 * guess, 2.1 * float(wander(x[-1], parents))), axis="y")])}


def check(cfg, runs, settings, burn: float) -> dict:
    """The moves of the idle genes since the founders, over the drift σ_k (C9.9)."""
    app = settings["app"]
    idle, flag = list(app["theory"]["neutral_genes"]), float(app["digest"]["z_flag"])
    seeds, missing = kit.gather(runs, lambda run_dir: generations(run_dir))
    K = min(int(d["gen"].max()) for d in seeds) + 1
    if K < 2:
        raise LookupError("This run is too short: a gene needs two generations to move.")
    rms = lambda rows: np.sqrt(np.mean(np.square(rows), axis=0))                                      # noqa: E731

    def of(d, gene, col):
        k = d["gene"] == gene
        return d[col][k][np.argsort(d["gen"][k])][:K].astype(float)

    moves = np.array([of(d, g, "D") for d in seeds for g in idle])
    luck = np.array([of(d, g, "sigma") for d in seeds for g in idle])
    y, law = rms(moves), rms(luck)
    seen = {"y": y, "lo": np.min(np.abs(moves), axis=0), "hi": np.max(np.abs(moves), axis=0)}
    inside = float(np.mean(np.abs(moves[:, 1:]) <= 2 * luck[:, 1:]))
    Z = {}
    for d in seeds:
        for g in np.unique(d["gene"]):
            Z.setdefault(str(g), []).append(float(d["Z"][d["gene"] == g][0]))
    moved = [(g, z) for g, z in Z.items() if len(z) == len(seeds) and min(abs(v) for v in z) >= flag and len({v > 0 for v in z}) == 1]
    moved.sort(key=lambda m: -min(abs(v) for v in m[1]))
    names = [f"{gene_name(g)} ({'spreads' if z[0] > 0 else 'fades'})" for g, z in moved]
    where = "in every seed" if len(seeds) > 1 else "here"
    say = (f"The idle genes stayed within twice the formula's distance {num(100 * inside, 0)} % of the time (luck alone: about 95 %). "
           + (f"Moved by more than luck {where}: {', '.join(names)}." if names else f"No gene was moved by more than luck {where}."))
    note = (f"The genes of {' and '.join(gene_name(g) for g in idle)} change nothing in anyone's life, except a taste for likeness in love. {len(moves)} histories ({len(idle)} genes, {len(seeds)} "
            f"seed{'s' if len(seeds) > 1 else ''}): few, so the dots are rough. Whiskers go from the smallest move to the largest.{missing}")
    out = board(np.arange(K), [], "generations since the founders", "distance moved by an idle gene", xint=True, ymax=1.05 * float(max(seen["hi"].max(), law.max())))
    return {"board": out | {"series": [kit.measured("the idle genes", seen, dots=True), kit.formula(law)]}, "say": say, "note": note, "n": [len(moves)] * K}


GENES = Lesson(
    settings="genes", look=look, build=build, check=check, derivations=["genes.lost", "genes.drift"],
    tries=[
        Try("A mother carries a gene that nobody else has, and it is a good one. She has three children. "
            "How many times in 100 is the gene gone with her?",
            {"lo": 0, "hi": 100, "value": 30, "unit": "of 100"},
            [{"key": "n", "label": "Children", "lo": 0, "hi": 8, "step": 1, "value": 3}], try_lost),
        Try("A gene does nothing at all. Each generation copies the genes of 300 parents, by luck. After ten generations, how far has its average "
            "typically moved? (1 is the ordinary spread between two people.)",
            {"lo": 0, "hi": 1, "value": 0.5, "unit": "", "step": 0.01},
            [{"key": "N", "label": "Parents", "lo": 50, "hi": 1000, "step": 10, "value": 300},
             {"key": "G", "label": "Generations", "lo": 1, "hi": 20, "step": 1, "value": 10}], try_drift)])
