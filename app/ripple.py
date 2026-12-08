"""The ripple (T5, docs/MODEL.md C7): move one parameter, recompute each downstream rule once for
the run's typical person, in breadth-first order from the moved rule, and compare with the same
pass under the run's config. One pass, no feedback: an arrow back to a rule already computed is
not followed, and a rule not reachable from the moved one is not recomputed.
"""
from __future__ import annotations

import math
from collections import deque

from . import notions as N
from .typical import typical


def order(start: str) -> tuple[list[tuple[str, int]], list[dict]]:
    """[(rule, distance)] breadth-first from start along the registry's arrows (ties in the
    registry's order, rules without a ripple measure left out), and the arrows followed: from a
    rule at distance d to a rule first reached at d + 1."""
    ids = [n.id for n in N.NOTIONS if n.ripple is not None]
    out_of = {i: [e["to"] for e in N.edges() if e["from"] == i and e["to"] in ids] for i in ids}
    dist, queue = {start: 0}, deque([start])
    while queue:
        a = queue.popleft()
        for b in sorted(out_of[a], key=ids.index):
            if b not in dist:
                dist[b] = dist[a] + 1
                queue.append(b)
    seq = sorted(dist.items(), key=lambda kv: (kv[1], ids.index(kv[0])))
    followed = [{"from": a, "to": b} for a in ids if a in dist for b in out_of[a]
                if b in dist and dist[b] == dist[a] + 1]
    return seq, followed


def start_values(x: dict, cfg) -> dict:
    """x⁰: the typical person plus the variables the pass carries (C7)."""
    x = dict(x, traits=dict(x["traits"]), g=dict(x["g"]))
    k = cfg.needs.k0 * (1.5 - x["traits"]["D"])
    from lifesim.systems import labor
    F = float(labor.fatigue_star(cfg, k, x["e"], x["t"]))
    x.update(w=x["w_med"], M=x["m"] + x["y"], lam_bar=x["lam"], F=min(1.0, max(0.0, F)))
    return x


def one_pass(seq, cfg, x0: dict, opts: dict) -> dict:
    """{rule: y} for the rules of seq, each computed once reading x as it stands."""
    x, ys = dict(x0), {}
    for rid, _ in seq:
        y, updates = N.BY_ID[rid].ripple(cfg, x, opts)
        ys[rid] = float(y)
        x.update(updates)
    return ys


def shift(y0: float, y1: float) -> float:
    """The symmetric relative change r = (y1 - y0) / max(|y0|, |y1|), 0 when both are 0
    (or when a value is not a number)."""
    if not (math.isfinite(y0) and math.isfinite(y1)):
        return 0.0
    d = max(abs(y0), abs(y1))
    return 0.0 if d == 0 else (y1 - y0) / d


def num(v: float):
    return v if math.isfinite(v) else None


def ripple(start: str, base_cfg, moved_cfg, x: dict, opts: dict) -> dict:
    seq, followed = order(start)
    x0 = start_values(x, base_cfg)
    before, after = one_pass(seq, base_cfg, x0, opts), one_pass(seq, moved_cfg, x0, opts)
    th = float(opts["threshold"])
    rows = []
    for rid, d in seq:
        r = shift(before[rid], after[rid])
        rows.append({"id": rid, "title": N.BY_ID[rid].title, "dist": d, "before": num(before[rid]), "after": num(after[rid]),
                     "r": r, "sign": "up" if r >= th else "down" if r <= -th else "",
                     "measure": N.BY_ID[rid].ripple_measure})
    return {"from": start, "order": rows, "edges": followed, "threshold": th}


def rule_ripple(notion_id: str, query: dict, run_dir, settings: dict, base_cfg) -> dict:
    """GET /api/rules/<id>/ripple: the parameters of the rule's sliders moved from the run's config."""
    n = N.BY_ID[notion_id]
    if n.ripple is None:
        raise KeyError(f"{n.title} is a measure of the run, not a rule: nothing ripples from it.")
    if run_dir is None:
        raise LookupError("There is no run yet to take a typical person from.")
    allowed = {p.key for p in n.params}
    values = {k: float(v) for k, v in query.items() if k in allowed}
    x = typical(run_dir, query.get("year"), base_cfg)
    out = ripple(notion_id, base_cfg, N.cfg_with(values, base_cfg), x, settings["ripple"])
    out["year"] = x["year"]
    out["typical"] = {k: v for k, v in x.items() if not isinstance(v, dict)}
    out["moved"] = values
    return out
