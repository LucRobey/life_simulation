"""Draw a family tree around one person: ancestors above, descendants below.

    python analysis/family_tree.py runs/<run> <person_id> [--up 2 --down 3] [--out file.png]

Nodes are colored by adult wealth quintile (mean within-year rank of money_pc over ages 25–64;
gray = never observed as an adult) and labeled with id and birth–death years.
"""
from __future__ import annotations

import argparse
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch, Patch  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from load import Run  # noqa: E402

# sequential single-hue ramp (light -> dark blue) for quintiles 1..5
QCOLORS = ["#cfe0f6", "#9cc0ec", "#5f97de", "#2a78d6", "#14498a"]
QTEXT = ["#0b0b0b", "#0b0b0b", "#0b0b0b", "#ffffff", "#ffffff"]
UNKNOWN = "#e4e3df"


def _layout(run: Run, pid: int, up: int, down: int):
    pos: dict[int, tuple[float, float]] = {}
    edges: list[tuple[int, int]] = []

    # descendants: leaves get consecutive x; parents centered over their children
    counter = [0.0]

    def place_down(p, g):
        kids = run.children.get(p, []) if g < down else []
        kids = [k for k in kids if k not in pos]
        if not kids:
            x = counter[0]
            counter[0] += 1
        else:
            xs = []
            for k in kids:
                pos.setdefault(k, None)  # reserve to avoid loops
                xs.append(place_down(k, g + 1))
                edges.append((p, k))
            x = sum(xs) / len(xs)
        pos[p] = (x, -g)
        return x

    root_x = place_down(pid, 0)
    width = max(counter[0], 1)

    # ancestors: binary heap above the root
    def place_up(p, x, k, spread):
        if k >= up:
            return
        mother, father = run.parents.get(p, (-1, -1))
        for par, dx in ((mother, -spread), (father, +spread)):
            if par >= 0 and par not in pos:
                pos[par] = (x + dx, k + 1)
                edges.append((par, p))
                place_up(par, x + dx, k + 1, spread / 2)

    place_up(pid, root_x, 0, max(1.0, width / 4, 2 ** (up - 1)))
    return pos, edges


def _gen_label(v):
    up = {1: "parents", 2: "grandparents", 3: "great-grandparents"}
    down = {-1: "children", -2: "grandchildren", -3: "great-grandchildren"}
    if v == 0:
        return "this person"
    return up.get(v) or down.get(v) or (f"{v} generations up" if v > 0 else f"{-v} generations down")


def draw_tree(run, pid: int, up: int = 2, down: int = 3, title: str | None = None):
    run = run if isinstance(run, Run) else Run(run)
    pid = int(pid)
    pos, edges = _layout(run, pid, up, down)
    xs = [p[0] for p in pos.values()]
    ys = [p[1] for p in pos.values()]
    span_x = max(xs) - min(xs) + 1
    span_y = max(ys) - min(ys) + 1
    fig_w = min(max(6, span_x * 1.25), 40)
    fig, ax = plt.subplots(figsize=(fig_w, max(3, span_y * 1.4)))
    for a, b in edges:
        (x0, y0), (x1, y1) = pos[a], pos[b]
        ym = (y0 + y1) / 2
        ax.plot([x0, x0, x1, x1], [y0, ym, ym, y1], color="#9a9893", lw=1.2, zorder=1)
    for p, (x, y) in pos.items():
        q = run.quintile_of(p)
        fc = QCOLORS[q] if q is not None else UNKNOWN
        tc = QTEXT[q] if q is not None else "#0b0b0b"
        by = run.birth_year.get(p)
        d = run.death_of.get(p)
        span = (f"{by:.0f}" if by is not None else "?") + "–" + (f"{d[0]:.0f}" if d else "")
        rows = run.rows_by_id.get(p)
        sx = "" if rows is None else ("♀" if run.yearly["sex"][rows[0]] == 0 else "♂")
        box = FancyBboxPatch((x - 0.42, y - 0.24), 0.84, 0.48, boxstyle="round,pad=0.02,rounding_size=0.08",
                             fc=fc, ec="#0b0b0b" if p == pid else "#ffffff", lw=2.2 if p == pid else 1.0,
                             zorder=2)
        ax.add_patch(box)
        ax.text(x, y + 0.07, f"#{p}{sx}", ha="center", va="center", fontsize=8.5, color=tc,
                weight="bold", zorder=3)
        ax.text(x, y - 0.11, span, ha="center", va="center", fontsize=7.5, color=tc, zorder=3)
    ax.set_xlim(min(xs) - 0.7, max(xs) + 0.7)
    ax.set_ylim(min(ys) - 0.6, max(ys) + 0.6)
    ax.set_yticks(sorted(set(ys)))
    ax.set_yticklabels([_gen_label(v) for v in sorted(set(ys))], fontsize=8, color="#52514e")
    ax.set_xticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    handles = [Patch(fc=c, ec="none", label=f"Q{i + 1}") for i, c in enumerate(QCOLORS)]
    handles.append(Patch(fc=UNKNOWN, ec="none", label="no adult data"))
    ax.legend(handles=handles, title="Adult wealth quintile (Q5 = richest)", loc="upper left",
              bbox_to_anchor=(1.0, 1.0), fontsize=8, title_fontsize=8, frameon=False)
    ax.set_title(title or f"Family tree of #{pid} ({up} generations up, {down} down)",
                 loc="left", fontsize=11)
    fig.tight_layout()
    return fig


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("pid", type=int)
    ap.add_argument("--up", type=int, default=2)
    ap.add_argument("--down", type=int, default=3)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    run = Run(a.run)
    fig = draw_tree(run, a.pid, a.up, a.down)
    out = a.out or os.path.join(run.path, "report", f"tree_{a.pid}.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    fig.savefig(out, dpi=130)
    print(f"family tree written to {out}")


if __name__ == "__main__":
    main()
