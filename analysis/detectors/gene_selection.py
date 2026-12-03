"""Which genes were selected? One card per gene with |pooled Z| >= z_flag, and one card for the
genes that stay within drift (MODEL.md C1.1, read from digest/genes.parquet)."""
from __future__ import annotations

import numpy as np

from selection import GENE_NAMES, GENE_SYMBOLS

from .cards import card, signed

NAME, VERSION = "gene_selection", 1
NOTION = {"d_child": "children", "altruism": "gifts", **{g: "love" for g in
          ("b_age", "b_gap", "b_wealth", "b_wage", "b_happy", "b_similar", "theta")}}


def name(g: str) -> str:
    sym = GENE_SYMBOLS.get(g)
    return f"{GENE_NAMES.get(g, g)} ({sym})" if sym else GENE_NAMES.get(g, g)


def summary(genes: dict) -> dict[str, dict]:
    """Per gene: pooled Z, generations K, D and σ at the last generation, r_drift (from genes.parquet)."""
    out = {}
    for g in dict.fromkeys(genes["gene"].tolist()):
        m = genes["gene"] == g
        out[g] = {"Z": float(genes["Z"][m][0]), "K": int(genes["K"][m][0]), "r_drift": float(genes["r_drift"][m][0]),
                  "D": float(genes["D"][m][-1]), "sigma": float(genes["sigma"][m][-1])}
    return out


def detect(tables: dict, settings: dict) -> list[dict]:
    s = settings["digest"]
    flag, L = float(s["z_flag"]), s["gen_years"]
    genes = tables["genes"]
    if not len(genes["gene"]):
        return []
    per = summary(genes)
    K = max(x["K"] for x in per.values())
    if K < 2:
        return [card(NAME, VERSION, "untestable", verdict="not testable yet",
                     title="Selection on genes cannot be measured yet",
                     text=f"Fewer than 2 generations of at least {s['min_cohort']} parents whose children "
                          f"could reach 18 in this run.",
                     why="Every run is checked for selection on its genes.", score=0.0, notions=["genes"],
                     lens="P1", shape="funnelBoard", data={"K": K}, links=[{"panel": "P1", "args": {}}])]
    cards, calm = [], []
    for g, x in per.items():
        if not np.isfinite(x["Z"]) or abs(x["Z"]) < flag:
            calm.append(g)
            continue
        way = "for" if x["Z"] > 0 else "against"
        title = f"{name(g)[0].upper() + name(g)[1:]} was selected {way}"
        band = (f"{x['r_drift']:.1f}× the drift band" if np.isfinite(x["r_drift"]) else "no drift band yet")
        text = (f"Z = {signed(x['Z'])} over {x['K']} generations of {L:g} years: parents with a "
                f"{'higher' if x['Z'] > 0 else 'lower'} gene had more children who reached 18. Its mean moved "
                f"{signed(x['D'], 2)} since the founders, {band} (chance alone stays inside ±2σ = ±{2 * x['sigma']:.2f} "
                f"about 95 % of the time).")
        if np.isfinite(x["r_drift"]) and x["r_drift"] < 1:
            text += " The mean stayed inside the band: the selection is real but small next to drift and transmission."
        cards.append(card(NAME, VERSION, g, verdict="supported", title=title, text=text,
                          why=f"|Z| = {abs(x['Z']):.1f} is at least {flag:g}, the flag for selection.",
                          score=min(1.0, abs(x["Z"]) / 6), notions=["genes"] + ([NOTION[g]] if g in NOTION else []),
                          lens="P1", shape="funnelBoard", data={"gene": g, **x},
                          links=[{"panel": "P1", "args": {"gene": g}}]))
    if calm:
        biggest = max(calm, key=lambda g: abs(per[g]["Z"]) if np.isfinite(per[g]["Z"]) else 0)
        n = len(calm)
        title = (f"The other {n} genes stay within drift" if cards else f"All {n} genes stay within drift")
        text = (f"{', '.join(name(g) for g in calm)}: each |Z| is below {flag:g} over {K} generations "
                f"(the largest, {name(biggest)}, has Z = {signed(per[biggest]['Z'])}). Their means wander as chance alone would.")
        cards.append(card(NAME, VERSION, "drift", verdict="supported", title=title, text=text,
                          why="The genes not flagged for selection, kept together.", score=0.1,
                          notions=["genes"], lens="P1", shape="zBars",
                          data={"genes": calm, "Z": {g: per[g]["Z"] for g in calm}, "K": K},
                          links=[{"panel": "P1", "args": {"gene": biggest}}]))
    return cards
