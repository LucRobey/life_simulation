"""Catching up (docs/ANALYSIS.md "Catching up", findings/F-011). Pure functions, plus

    python analysis/catchup.py [runs_dir] [img_dir]

which prints, on the runs of `catchup` (config/app.yaml): how often a poor, able child passes a rich, coasting one at
each age, what a rich home is worth at equal character, what leaving home does to it, and where the wage lead comes
from. It reads logs and runs no world. With img_dir it also draws the three plots of F-011.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT / "analysis", ROOT / "src"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from character import PLACEBOS, TRAITS, standardise          # noqa: E402
from load import Run, rank01, within_group_rank              # noqa: E402

YEARLY = ["year", "id", "age", "mother", "n_hh", "money_pc", "K_pc", "wage_mean", "effort_mean", "skill", "edu", *TRAITS]
NEVER = -10**6                                               # years since leaving, for someone who never left
PARTS = ("skill", "diploma", "effort", "rest")


# ---------------------------------------------------------------- how often
def _family_se(infl, fam) -> float:
    """√ Σ_f (Σ_{i in f} infl_i)²: the errors of one family are added before squaring."""
    _, inv = np.unique(np.asarray(fam), return_inverse=True)
    return float(np.sqrt((np.bincount(inv, weights=infl) ** 2).sum()))


def _share_below(a, b) -> np.ndarray:
    """For each a: the share of b below it, ties counting one half."""
    b = np.sort(np.asarray(b, float))
    return (np.searchsorted(b, a, "left") + np.searchsorted(b, a, "right")) / (2.0 * len(b))


def chance(x, y, fam_x, fam_y) -> dict:
    """C = P(x > y) + ½ P(x = y) over all the pairs, with its se by family."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    u, v = _share_below(x, y), 1.0 - _share_below(y, x)      # v: the share of x that beats each y
    C = float(u.mean())
    infl = np.r_[(u - C) / len(x), (v - C) / len(y)]
    return {"C": C, "se": _family_se(infl, np.r_[np.asarray(fam_x), np.asarray(fam_y)]), "nx": len(x), "ny": len(y)}


def first_even(ages, C):
    """The first age with C ≥ ½, None if there is none."""
    return next((a for a, c in zip(ages, C) if c >= 0.5), None)


# ---------------------------------------------------------------- the head start
def head_start(R, origin, traits: dict, fam) -> dict:
    """OLS R = c + h · origin + Σ b_T · T̃ + noise: h, its se by family, b and t = b / se per trait (order TRAITS)."""
    R = np.asarray(R, float)
    X = np.column_stack([np.ones(len(R)), np.asarray(origin, float)] + [standardise(traits[t]) for t in TRAITS])
    inv = np.linalg.inv(X.T @ X)
    b = inv @ X.T @ R
    infl = (X @ inv) * (R - X @ b)[:, None]
    se = np.array([_family_se(infl[:, j], fam) for j in range(X.shape[1])])
    return {"h": float(b[1]), "se": float(se[1]), "b": b[2:], "t": b[2:] / se[2:], "n": len(R)}


def slope(y, x, fam) -> dict:
    """OLS slope of y on x, its se by family."""
    x, y = np.asarray(x, float) - np.mean(x), np.asarray(y, float) - np.mean(y)
    b = float(x @ y / (x @ x))
    return {"b": b, "se": _family_se(x * (y - b * x) / (x @ x), fam)}


# ---------------------------------------------------------------- leaving home
def years_since(year, leave_day) -> np.ndarray:
    """Whole years between leaving home and the yearly row, written at the end of day 365 (year + 1) − 1: −1 is the
    last row before leaving, 0 the first after it. leave_day < 0: NEVER."""
    d = np.asarray(leave_day)
    tau = np.floor((365 * (np.asarray(year) + 1) - 1 - d) / 365).astype(int)
    return np.where(d >= 0, tau, NEVER)


def gift_values(money, info) -> np.ndarray:
    """Money + goods of `gift` events (goods are in the info, "goods=237.1")."""
    return np.asarray(money, float) + np.array([float(str(i).split("=")[1]) for i in info])


# ---------------------------------------------------------------- the wage lead
def wage_split(cfg, a: dict, b: dict) -> dict:
    """The gap of mean ln w between groups a and b ({"w", "S", "E", "e"} per person), shared between effort (ln X),
    skill and diploma (ln B, mean of the two orders), and what is left (yearly means inside a logarithm)."""
    kS, kE = cfg.economy.kappa_S, cfg.education.kappa_E
    lnB = lambda S, E: float(np.log(1.0 + kS * S + kE * E))                              # noqa: E731
    lnX = lambda g: float(np.log(0.5 + 0.5 * np.asarray(g["e"], float)).mean())          # noqa: E731
    Sa, Ea, Sb, Eb = (float(np.mean(g[k])) for g in (a, b) for k in ("S", "E"))
    out = {"total": float(np.log(a["w"]).mean() - np.log(b["w"]).mean()), "effort": lnX(a) - lnX(b),
           "skill": 0.5 * (lnB(Sa, Eb) - lnB(Sb, Eb) + lnB(Sa, Ea) - lnB(Sb, Ea)),
           "diploma": 0.5 * (lnB(Sb, Ea) - lnB(Sb, Eb) + lnB(Sa, Ea) - lnB(Sa, Eb))}
    out["rest"] = out["total"] - out["effort"] - out["skill"] - out["diploma"]
    return out


# ---------------------------------------------------------------- who
def wealth_rank(y: dict) -> np.ndarray:
    """The within-year percentile rank of money + possessions per member, over everyone alive (as the digest)."""
    return within_group_rank(np.asarray(y["money_pc"], float) + np.asarray(y["K_pc"], float), y["year"])


def children(y: dict, burn: float, origin_age: int) -> dict:
    """Everyone whose row at origin_age is in a year ≥ burn, by id: id, fam (the mother), o (the percentile rank of
    their wealth rank among these children) and the traits."""
    k = np.flatnonzero((np.asarray(y["age"]) == origin_age) & (np.asarray(y["year"]) >= burn))
    k = k[np.argsort(np.asarray(y["id"])[k])]
    ids, mother = np.asarray(y["id"])[k], np.asarray(y["mother"])[k]
    return {"id": ids, "fam": np.where(mother >= 0, mother, -1 - ids), "o": rank01(np.asarray(y["rank"])[k]),
            **{t: np.asarray(y[t], float)[k] for t in TRAITS}}


def groups(kids: dict, tail: float) -> tuple[np.ndarray, np.ndarray]:
    """(poor and able, rich and coasting) as masks over the children."""
    o, I, D = kids["o"], kids["I"], kids["D"]                # noqa: E741
    return (o < tail) & (I > np.median(I)) & (D > np.median(D)), (o > 1 - tail) & (D < np.median(D))


# ---------------------------------------------------------------- the real runs
def study(run_dir, st: dict) -> dict:
    """Everything F-011 reads from one run."""
    from lifesim.config import Cfg
    from summary import burn_years
    c = st["catchup"]
    run = Run(str(run_dir), yearly_columns=YEARLY)
    cfg, y = Cfg(run.config), run.yearly
    y["rank"] = wealth_rank(y)
    kids = children(y, burn_years(float(run.meta["years"]), st["summary"]), int(c["origin_age"]))
    n, ids = len(kids["id"]), kids["id"]
    masks = dict(zip(("poor", "rich"), groups(kids, float(c["tail"]))))
    low, high = kids["o"] < c["tail"], kids["o"] > 1 - c["tail"]

    def place(who):                                          # a person's index among the children, -1 if not one
        j = np.minimum(np.searchsorted(ids, who), n - 1)
        return np.where(ids[j] == who, j, -1)

    left, gifts, births = run.ev("leave_home"), run.ev("gift"), run.ev("birth")
    day = np.full(n, -1, np.int64)
    j = place(left["person"])
    day[j[j >= 0]] = left["day"][j >= 0]
    born = np.full(n, np.nan)
    j = place(births["person"])
    born[j[j >= 0]] = births["day"][j >= 0]
    left_age = np.where(day >= 0, (day - born) / 365.0, np.nan)
    gift = np.zeros(n)
    j = place(gifts["person"])
    gift[j[j >= 0]] = gift_values(gifts["value"], gifts["info"])[j >= 0]

    j = place(y["id"])
    r = {k: y[k][j >= 0] for k in ("year", "age", "rank", "wage_mean", "effort_mean", "skill", "edu", "n_hh")}
    j = j[j >= 0]
    tau = years_since(r["year"], day[j])

    def h_of(m):
        k = j[m]
        return head_start(r["rank"][m], kids["o"][k], {t: kids[t][k] for t in TRAITS}, kids["fam"][k])

    def pairs(m, col, a, b):
        x, z = m & a[j], m & b[j]
        return chance(r[col][x], r[col][z], kids["fam"][j[x]], kids["fam"][j[z]])

    ages = list(range(int(c["ages"][0]), int(c["ages"][1]) + 1))
    at = {a: r["age"] == a for a in ages}
    worked = r["wage_mean"] > 0
    out = {"name": Path(run_dir).name, "n": n, "n_poor": int(masks["poor"].sum()), "n_rich": int(masks["rich"].sum()),
           "ages": ages, "wealth": [pairs(at[a], "rank", masks["poor"], masks["rich"]) for a in ages],
           "h": [h_of(at[a]) for a in ages]}
    wa = int(c["wage_age"])
    out["wages"] = [pairs(at[a] & worked, "wage_mean", masks["poor"], masks["rich"]) if a >= 22 else None for a in ages]
    m = at[wa] & worked
    out["wage"] = pairs(m, "wage_mean", masks["poor"], masks["rich"])
    out["wage_all"] = pairs(m, "wage_mean", low, high)
    out["wealth_all"] = pairs(at[wa], "rank", low, high)
    side = lambda g: {k: r[v][m & g[j]] for k, v in (("w", "wage_mean"), ("S", "skill"), ("E", "edu"), ("e", "effort_mean"))}   # noqa: E731
    out["split"] = wage_split(cfg, side(masks["poor"]), side(masks["rich"]))
    out["split_all"] = wage_split(cfg, side(low), side(high))
    # leaving home: the same ages, at home or gone; then each person's own date
    young = (r["age"] >= c["leaver_ages"][0]) & (r["age"] <= c["leaver_ages"][1])
    out["home"], out["gone"] = h_of(young & (tau < 0)), h_of(young & (tau >= 0))
    taus = np.arange(int(c["event_years"][0]), int(c["event_years"][1]) + 1)
    inside = (tau >= taus[0]) & (tau <= taus[-1])
    whole = np.bincount(j[inside], minlength=n) == len(taus)                 # the people seen at every τ
    out["taus"] = taus
    out["event"] = [h_of((tau == t) & whole[j]) for t in taus]
    gone = day >= 0
    out["gift"] = slope(gift[gone], kids["o"][gone], kids["fam"][gone])
    fifth = np.minimum((kids["o"][gone] * 5).astype(int), 4)
    out["gift_by_fifth"] = np.bincount(fifth, weights=gift[gone]) / np.bincount(fifth)
    # added after the results (ANALYSIS "Added after the results")
    early, late = left_age < c["late_from"] - 1, left_age >= c["late_from"]
    out["split_ages"] = list(range(16, 27))
    out["early"], out["late"] = ([h_of((r["age"] == a) & g[j]) for a in out["split_ages"]] for g in (early, late))
    out["size"] = {a: [float(r["n_hh"][at[a] & masks[g][j]].mean()) for g in ("poor", "rich")] for a in ages if a % 10 == 0}
    return out


def _row(vals, fmt="{:+.3f}") -> str:
    v = np.asarray(vals, float)
    return f"{fmt.format(v.mean())} (" + ", ".join(fmt.format(x) for x in v) + ")"


def report(S: list[dict], title: str) -> None:
    print(f"\n==== {title}: " + ", ".join(s["name"] for s in S))
    print(f"children {[s['n'] for s in S]}, poor and able {[s['n_poor'] for s in S]}, rich and coasting {[s['n_rich'] for s in S]}")
    print("age: C wealth (per run) [largest se] | head start h (per run) [largest se]")
    for i, a in enumerate(S[0]["ages"]):
        if a <= 25 or a % 5 == 0:
            w = "" if S[0]["wages"][i] is None else f" | C wage {_row([s['wages'][i]['C'] for s in S], '{:.2f}')}"
            print(f"  {a}: {_row([s['wealth'][i]['C'] for s in S], '{:.2f}')} [{max(s['wealth'][i]['se'] for s in S):.3f}]"
                  f" | {_row([s['h'][i]['h'] for s in S])} [{max(s['h'][i]['se'] for s in S):.3f}]{w}")
    print("first age at even odds:", [first_even(s["ages"], [c["C"] for c in s["wealth"]]) for s in S])
    ts = np.array([[h["t"][TRAITS.index(p)] for p in PLACEBOS] for s in S for i, h in enumerate(s["h"]) if s["ages"][i] % 10 == 0])
    print(f"placebos W and C, one age in ten: {ts.size} t values, sd {ts.std():.2f}, largest {np.abs(ts).max():.2f}")
    for k, t in (("home", "still at home"), ("gone", "gone")):
        print(f"same ages, {t}: h {_row([s[k]['h'] for s in S])} se {max(s[k]['se'] for s in S):.3f}, rows {[s[k]['n'] for s in S]}")
    print(f"years since leaving, the same people ({[s['event'][0]['n'] for s in S]}): h")
    for i, t in enumerate(S[0]["taus"]):
        print(f"  {t:+d}: {_row([s['event'][i]['h'] for s in S])} [{max(s['event'][i]['se'] for s in S):.3f}]")
    print("gift by fifth of origin:", np.round(np.mean([s["gift_by_fifth"] for s in S], 0), 1),
          "| slope on origin z", [round(s["gift"]["b"] / s["gift"]["se"], 1) for s in S])
    print(f"at the wage age, chance of a higher wage: {_row([s['wage']['C'] for s in S], '{:.2f}')}; "
          f"poorest fifth against richest fifth: wage {_row([s['wage_all']['C'] for s in S], '{:.2f}')}, "
          f"wealth {_row([s['wealth_all']['C'] for s in S], '{:.2f}')}")
    for k, t in (("split", "poor able minus rich coasting"), ("split_all", "poorest fifth minus richest fifth")):
        print(f"gap of ln wage, {t}: " + " | ".join(f"{p} {_row([s[k][p] for s in S])}" for p in ("total", *PARTS)))
    print(f"added after the results: h by age, left young {[s['early'][0]['n'] for s in S]} | left late {[s['late'][0]['n'] for s in S]}")
    for i, a in enumerate(S[0]["split_ages"]):
        print(f"  {a}: " + " | ".join(f"{_row([s[k][i]['h'] for s in S])} [{max(s[k][i]['se'] for s in S):.3f}]" for k in ("early", "late")))
    print("  people per household, poor able / rich coasting: " + ", ".join(
        f"{a}: {np.mean([s['size'][a][0] for s in S]):.2f} / {np.mean([s['size'][a][1] for s in S]):.2f}" for a in S[0]["size"]))


BLUE, ORANGE, INK, GREY = "#257de0", "#f47230", "#1a1a1a", "#878787"


def plots(base: list[dict], comp: list[dict], out: Path) -> list[Path]:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    out.mkdir(parents=True, exist_ok=True)
    files = []

    def line(ax, x, rows, col, label):
        """The mean of the runs, and a wash from the lowest run to the highest."""
        v = np.asarray(rows, float)
        ax.fill_between(x, v.min(0), v.max(0), color=col, alpha=0.13, lw=0)
        ax.plot(x, v.mean(0), color=col, lw=2, label=label)

    def done(fig, name):
        for a in fig.axes:
            a.spines[["top", "right"]].set_visible(False)
            a.grid(axis="y", color="#e6e6e6", lw=0.8)
            a.set_axisbelow(True)
        fig.tight_layout()
        fig.savefig(out / name, dpi=130)
        plt.close(fig)
        files.append(out / name)

    ages = base[0]["ages"]
    fig, a = plt.subplots(figsize=(9, 4.6))
    k = [i for i, w in enumerate(base[0]["wages"]) if w is not None]
    line(a, [ages[i] for i in k], [[s["wages"][i]["C"] for i in k] for s in base], ORANGE, "higher wage")
    line(a, ages, [[c["C"] for c in s["wealth"]] for s in base], BLUE, "more wealth")
    a.axhline(0.5, color=GREY, lw=1.5, ls=(0, (6, 4)))
    a.text(ages[-1], 0.485, "even odds, 0.5", color=GREY, fontsize=9, va="top", ha="right")
    a.set(ylim=(0, 1), xlabel="age", ylabel="chance",
          title="Chance that a poor, able child is ahead of a rich, coasting one (band: the three runs)")
    a.legend(frameon=False, loc="lower right", bbox_to_anchor=(1, 0.08))
    done(fig, "F-011-chance.png")

    fig, a = plt.subplots(figsize=(9, 4.6))
    line(a, ages, [[h["h"] for h in s["h"]] for s in base], BLUE, "skill does not compound (α = 0)")
    line(a, ages, [[h["h"] for h in s["h"]] for s in comp], ORANGE, "skill compounds (α = 1)")
    a.axhline(0, color=INK, lw=0.8)
    a.set(xlabel="age", ylabel="wealth rank, richest home minus poorest",
          title="What a rich home is worth at the same character (band: the three runs)")
    a.legend(frameon=False)
    done(fig, "F-011-head-start.png")

    fig, (a, b) = plt.subplots(1, 2, figsize=(12.5, 4.6), sharey=True)
    line(a, base[0]["taus"], [[h["h"] for h in s["event"]] for s in base], BLUE, None)
    a.axvline(-0.5, color=GREY, lw=1.5, ls=(0, (6, 4)))
    a.text(-0.3, 0.6, "leaves home", color=GREY, fontsize=9)
    a.set(xlabel="years since the person's own leaving date", ylabel="wealth rank, richest home minus poorest",
          title="The same people, before and after leaving")
    x = base[0]["split_ages"]
    line(b, x, [[h["h"] for h in s["early"]] for s in base], BLUE, "left before 19")
    line(b, x, [[h["h"] for h in s["late"]] for s in base], ORANGE, "left at 20 or later (students)")
    b.set(xlabel="age", title="By age, for those who left early and late")
    b.legend(frameon=False)
    for ax in (a, b):
        ax.axhline(0, color=INK, lw=0.8)
    done(fig, "F-011-leaving.png")
    return files


def main(argv=None) -> int:
    from settings import app_settings
    argv = sys.argv[1:] if argv is None else argv
    runs_dir = Path(argv[0]) if argv else ROOT / "runs"
    st = app_settings()
    base, comp = ([study(runs_dir / r, st) for r in st["catchup"][k]] for k in ("runs", "runs_compounding"))
    print("each number: mean (one value per run)")
    report(base, "the default world, alpha = 0")
    report(comp, "skill compounds, alpha = 1")
    if len(argv) > 1:
        for f in plots(base, comp, Path(argv[1])):
            print("plot:", f)
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
