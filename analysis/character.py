"""Character and work (docs/ANALYSIS.md "Character and work", findings/F-010). Pure functions, plus

    python analysis/character.py [runs_dir] [img_dir]

which prints, on the runs of `character.runs` (config/app.yaml): what one sd of each trait is worth in lifetime
happiness, wealth rank and descendants, whether those outcomes reward the same character, and whether work is done for
pleasure or for money. It reads logs and digests and runs no world. With img_dir it also draws the three plots of F-010.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT / "analysis", ROOT / "src"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from load import Run, group_mean, within_group_rank          # noqa: E402
from lifesim.genetics import sigmoid                         # noqa: E402
from lifesim.systems import labor                            # noqa: E402
from lifesim.systems.weights import need_weights             # noqa: E402

TRAITS = list("IDAWPCG")
PLACEBOS = ("W", "C")                                        # inherited, read by no rule (MODEL A2)
OUTCOMES = {"happiness": "H", "wealth": "wealth", "descendants": "w"}      # columns of digest/people.parquet
YEARLY = ["year", "id", "age", "school", "wage_mean", "effort_mean", "care_mean", "H_mean", "lambda_mean",
          "D", "A", "G", "g_d_child"]


# ---------------------------------------------------------------- which characters
def demean_by(x, groups) -> np.ndarray:
    """x minus the mean of its group."""
    x = np.asarray(x, float)
    _, inv = np.unique(np.asarray(groups), return_inverse=True)
    return x - (np.bincount(inv, weights=x) / np.bincount(inv))[inv]


def standardise(x) -> np.ndarray:
    x = np.asarray(x, float)
    return (x - x.mean()) / x.std()


def directions(people: dict, traits=TRAITS, outcomes=OUTCOMES, cohort_years: float | None = None) -> dict:
    """One OLS per outcome of the standardised outcome on the standardised traits T = σ(g), over the eligible people:
    {"n", "traits", outcome: {"b", "se", "t"}}. b = sd of the outcome per sd of the trait, the others held fixed.
    cohort_years: outcomes and traits first lose their mean over the people born in the same window of that length."""
    ok = np.asarray(people["eligible"], bool)
    traits = [t for t in traits if "g_" + t in people]
    n, groups = int(ok.sum()), 1
    prep = lambda v: np.asarray(v, float)                    # noqa: E731
    if cohort_years:
        cohort = np.floor(np.asarray(people["birth"], float)[ok] / cohort_years)
        groups = len(np.unique(cohort))
        prep = lambda v: demean_by(v, cohort)                # noqa: E731
    X = np.column_stack([standardise(prep(sigmoid(np.asarray(people["g_" + t], float)[ok]))) for t in traits])
    X1 = np.column_stack([np.ones(n), X])
    inv = np.linalg.inv(X1.T @ X1)
    out = {"n": n, "traits": traits}
    for name, col in outcomes.items():
        y = standardise(prep(np.asarray(people[col], float)[ok]))
        b = inv @ X1.T @ y
        res = y - X1 @ b
        df = n - len(traits) - groups                        # the cohort means cost one degree of freedom each
        se = np.sqrt(res @ res / df * np.diag(inv)) if df > 0 else np.full(len(b), np.nan)
        with np.errstate(divide="ignore", invalid="ignore"):
            out[name] = {"b": b[1:], "se": se[1:], "t": b[1:] / se[1:]}
    return out


def cosine(a, b) -> float:
    a, b = np.asarray(a, float), np.asarray(b, float)
    return float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b)))


def split(b_h, b_r) -> tuple[float, np.ndarray]:
    """b_h = c · b_r + r with r ⊥ b_r: (c, r)."""
    b_h, b_r = np.asarray(b_h, float), np.asarray(b_r, float)
    c = float(b_h @ b_r / (b_r @ b_r))
    return c, b_h - c * b_r


def app_overlaps(run_dir, s_digest: dict) -> dict:
    """{(a, b): (the top-share overlap recomputed from digest/people.parquet, the one stored in winners.parquet, the
    overlap chance gives)}: the two must be equal, or this script and the app do not look at the same people."""
    import digest
    import selection
    again = selection.winners_table(digest.read_part(run_dir, "people"), float(s_digest["winners_top"]),
                                    int(s_digest["tie_seed"]), int(s_digest["min_cohort"]))
    stored = digest.read_part(run_dir, "winners")
    out = {}
    for i, a in enumerate(selection.CRITERIA):
        for b in selection.CRITERIA[i + 1:]:
            k = (stored["kind"] == "overlap") & (stored["a"] == a) & (stored["b"] == b)
            out[(a, b)] = (selection.overlap(again, a, b), selection.overlap(stored, a, b), float(stored["chance"][k][0]))
    return out


# ---------------------------------------------------------------- work
def rest_weight(cfg, A, delta) -> np.ndarray:
    """ω_F of an adult with ambition A and desire for children δ (weights.need_weights)."""
    A = np.asarray(A, float)
    traits = np.zeros((A.size, len(TRAITS)))
    traits[:, TRAITS.index("A")] = A
    return need_weights(cfg, traits, np.asarray(delta, float), np.ones(A.size, bool))["F"]


def _ck(cfg, D):
    """c · k: the fatigue one unit of load leads to, c = f_work / r_rest, k = k₀ (1.5 − D)."""
    return cfg.needs.f_work / cfg.needs.r_rest * cfg.needs.k0 * (1.5 - np.asarray(D, float))


def direct_payoff(cfg, e, care, D, G, om_F) -> np.ndarray:
    """g(e; t) = ln(1 + j e) + ω_F [φ(F*(e + t)) − φ(F*(t))]: the effort rule's U(e) − U(0) when money is worth nothing,
    and the change of ln H between working at e and not working (ANALYSIS). Fatigue from the model's own functions."""
    k = cfg.needs.k0 * (1.5 - np.asarray(D, float))
    cost = lambda x: labor.fatigue_cost(cfg, labor.fatigue_star(cfg, k, x, np.asarray(care, float)))   # noqa: E731
    return np.log1p(cfg.effort.j0 * np.asarray(G, float) * e) + om_F * (cost(np.asarray(e, float)) - cost(0.0))


def _room(cfg, care, D) -> np.ndarray:
    """The largest effort whose fatigue stays inside the logarithm: min(1, 0.99 / (c k) − t), never below 0."""
    return np.clip(0.99 / _ck(cfg, D) - np.asarray(care, float), 0.0, 1.0)


def free_effort(cfg, care, D, G, om_F) -> np.ndarray:
    """e° = [j (1 + ε − c k t) − ω_F c k] / [j c k (1 + ω_F)], clipped to [0, room]: where g(e; t) peaks."""
    ck, j, t = _ck(cfg, D), cfg.effort.j0 * np.asarray(G, float), np.asarray(care, float)
    num = j * (1.0 + cfg.needs.eps - ck * t) - om_F * ck
    den = j * ck * (1.0 + om_F)
    with np.errstate(divide="ignore", invalid="ignore"):
        e = np.where(den > 0, num / den, 0.0)
    return np.clip(e, 0.0, _room(cfg, care, D))


def first_unit_pleasant(cfg, care, D, G, om_F) -> np.ndarray:
    """g′(0) > 0 with room to work: j (1 + ε − c k t) > ω_F c k."""
    ck, j = _ck(cfg, D), cfg.effort.j0 * np.asarray(G, float)
    return (j * (1.0 + cfg.needs.eps - ck * np.asarray(care, float)) > om_F * ck) & (_room(cfg, care, D) > 0)


def money_share(e, e0) -> float:
    """M = Σ max(e − e°, 0) / Σ e: the share of all the work done that is beyond the free effort."""
    e = np.asarray(e, float)
    return float(np.maximum(e - np.asarray(e0, float), 0.0).sum() / e.sum())


def worker_years(y: dict, cfg, burn: float, ages) -> dict:
    """The yearly rows of full work after the burn-in: ages[0] ≤ age < ages[1], not at school, a wage above 0."""
    age = np.asarray(y["age"])
    m = ((age >= ages[0]) & (age < ages[1]) & (np.asarray(y["school"]) == 0) & (np.asarray(y["wage_mean"]) > 0)
         & (np.asarray(y["year"]) >= burn))
    get = lambda c: np.asarray(y[c], float)[m]               # noqa: E731
    w = {"id": np.asarray(y["id"])[m], "year": np.asarray(y["year"])[m], "age": age[m], "e": get("effort_mean"),
         "care": get("care_mean"), "H": get("H_mean"), "lam": get("lambda_mean"), "D": get("D"), "A": get("A"),
         "G": get("G"), "delta": sigmoid(get("g_d_child"))}
    w["om_F"] = rest_weight(cfg, w["A"], w["delta"])
    return w


def work_table(w: dict, cfg) -> dict:
    """Per worker-year: free effort with the care load carried (e0) and with none (e0_alone), whether the first unit
    is pleasant (same two cases), the direct payoff g of the work done, the effort given for money."""
    args = (w["D"], w["G"], w["om_F"])
    none = np.zeros_like(w["care"])
    e0 = free_effort(cfg, w["care"], *args)
    return {"e0": e0, "e0_alone": free_effort(cfg, none, *args),
            "pleasant": first_unit_pleasant(cfg, w["care"], *args), "pleasant_alone": first_unit_pleasant(cfg, none, *args),
            "g": direct_payoff(cfg, w["e"], w["care"], *args), "money": np.maximum(w["e"] - e0, 0.0)}


def _enough(ids, min_years: int) -> np.ndarray:
    """Rows of the people with at least min_years rows."""
    _, inv, n = np.unique(np.asarray(ids), return_inverse=True, return_counts=True)
    return n[inv] >= min_years


def _corr(x, y) -> float:
    return float(np.corrcoef(x, y)[0, 1]) if len(x) > 1 and np.std(x) > 0 and np.std(y) > 0 else float("nan")


def between(ids, e, H, min_years: int, age=None) -> dict:
    """Between people: OLS slope b of a person's mean happiness on their mean effort (people with min_years rows).
    age: e and H first lose their mean over the rows of the same age, so two people seen at different ages compare."""
    if age is not None:
        e, H = demean_by(e, age), demean_by(H, age)
    keep = _enough(ids, min_years)
    _, x = group_mean(np.asarray(ids)[keep], np.asarray(e, float)[keep])
    _, y = group_mean(np.asarray(ids)[keep], np.asarray(H, float)[keep])
    n = len(x)
    xc, yc = x - x.mean(), y - y.mean()
    b = float(xc @ yc / (xc @ xc))
    res = yc - b * xc
    se = float(np.sqrt(res @ res / (n - 2) / (xc @ xc))) if n > 2 else float("nan")
    return {"b": b, "se": se, "n": n, "r": _corr(x, y), "x": x, "y": y}


def within(ids, e, H, min_years: int, age=None, hold=None) -> dict:
    """Within one life: slope b of H − (the person's mean) on e − (the person's mean), over the rows of the people with
    min_years rows; se with a person's residuals added before squaring. age: e and H first lose their mean over the
    rows of the same age. hold: a third column held fixed (e and H lose what its own within-life moves explain)."""
    cols = [np.asarray(v, float) for v in ((e, H) if hold is None else (e, H, hold))]
    if age is not None:
        cols = [demean_by(v, age) for v in cols]
    keep = _enough(ids, min_years)
    ids = np.asarray(ids)[keep]
    x, y, *h = (demean_by(v[keep], ids) for v in cols)
    if h:
        x, y = (v - (h[0] @ v) / (h[0] @ h[0]) * h[0] for v in (x, y))
    sxx = float(x @ x)
    b = float(x @ y / sxx)
    _, inv = np.unique(ids, return_inverse=True)
    score = np.bincount(inv, weights=x * (y - b * x))
    return {"b": b, "se": float(np.sqrt(score @ score) / sxx), "n": int(inv.max()) + 1, "rows": int(len(x)),
            "r": _corr(x, y), "x": x, "y": y}


def by_need(year, lam, cols: dict, groups: int) -> dict:
    """Rows cut into `groups` groups by the within-year rank of λ (low need first): n and the mean of each column."""
    g = np.minimum((within_group_rank(lam, year) * groups).astype(int), groups - 1)
    out = {"n": np.bincount(g, minlength=groups)}
    for name, v in cols.items():
        out[name] = np.bincount(g, weights=np.asarray(v, float), minlength=groups) / np.maximum(out["n"], 1)
    return out


def by_age(age, cols: dict, bands) -> dict:
    """n and the mean of each column in the age bands [bands[k], bands[k + 1])."""
    k = np.digitize(np.asarray(age), bands[1:-1])
    out = {"n": np.bincount(k, minlength=len(bands) - 1)}
    for name, v in cols.items():
        out[name] = np.bincount(k, weights=np.asarray(v, float), minlength=len(bands) - 1) / np.maximum(out["n"], 1)
    return out


def binned(x, y, edges) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Mean of x, mean of y and count in each bin of x (edges; empty bins give nan)."""
    k = np.clip(np.digitize(x, edges) - 1, 0, len(edges) - 2)
    n = np.bincount(k, minlength=len(edges) - 1)
    with np.errstate(divide="ignore", invalid="ignore"):
        return (np.bincount(k, weights=x, minlength=len(n)) / n, np.bincount(k, weights=y, minlength=len(n)) / n, n)


# ---------------------------------------------------------------- the real runs
def study(run_dir, st: dict) -> dict:
    """Everything F-010 reads from one run."""
    import digest
    from lifesim.config import Cfg
    ch, sm = st["character"], st["summary"]
    run = Run(str(run_dir), yearly_columns=YEARLY)
    cfg = Cfg(run.config)
    people = digest.read_part(run_dir, "people")
    burn = min(float(sm["burn_years_max"]), float(sm["burn_share"]) * float(run.meta["years"]))
    w = worker_years(run.yearly, cfg, burn, ch["work_ages"])
    t = work_table(w, cfg)
    my = int(ch["min_years"])
    # a person's mean effort over their worker-years, as a fourth outcome of the eligible people (why the traits pay)
    pid, ebar = group_mean(w["id"], w["e"])
    pos = np.searchsorted(pid, people["id"])
    has = (pos < len(pid)) & (pid[np.minimum(pos, len(pid) - 1)] == people["id"])
    with_e = dict(people, effort=np.where(has, ebar[np.minimum(pos, len(pid) - 1)], np.nan),
                  eligible=np.asarray(people["eligible"], bool) & has)
    return {"name": Path(run_dir).name, "cfg": cfg, "burn": burn, "w": w, "t": t,
            "dir": directions(people), "dir_cohort": directions(people, cohort_years=float(ch["cohort_years"])),
            "dir_effort": directions(with_e, outcomes={"effort": "effort"}),
            "overlaps": app_overlaps(run_dir, st["digest"]),
            "between": between(w["id"], w["e"], w["H"], my), "within": within(w["id"], w["e"], w["H"], my),
            "within_age": within(w["id"], w["e"], w["H"], my, age=w["age"]),
            # added after the results (ANALYSIS "Added after the results")
            "between_age": between(w["id"], w["e"], w["H"], my, age=w["age"]),
            "between_full": between(w["id"], w["e"], w["H"], int(ch["full_life_years"])),
            "within_care": within(w["id"], w["e"], w["H"], my, age=w["age"], hold=w["care"]),
            "care_on_e": within(w["id"], w["e"], w["care"], my, age=w["age"]),
            "ages": by_age(w["age"], {"e": w["e"], "care": w["care"], "H": w["H"], "lam": w["lam"], "g": t["g"]},
                           list(ch["age_bands"])),
            "dir_work": directions(_work_people(w, my), outcomes={"happiness at work": "H", "care": "care"}),
            "need": by_need(w["year"], w["lam"], {"e": w["e"], "e0": t["e0"], "beyond": w["e"] - t["e0"], "g": t["g"],
                                                 "H": w["H"], "care": w["care"]}, int(ch["need_groups"]))}


def _work_people(w: dict, min_years: int) -> dict:
    """One row per person with min_years worker-years: their mean happiness and care load over those years, and the
    traits the regression of `directions` reads (only D, A and G are in the worker-years)."""
    keep = _enough(w["id"], min_years)
    ids, first = np.unique(w["id"][keep], return_index=True)
    out = {"eligible": np.ones(len(ids), bool), "birth": np.zeros(len(ids))}
    for t in ("D", "A", "G"):
        T = w[t][keep][first]
        out["g_" + t] = np.log(T / (1.0 - T))
    for c in ("H", "care"):
        out[c] = group_mean(w["id"][keep], w[c][keep])[1]
    return out


def _row(vals, fmt="{:+.3f}") -> str:
    v = np.asarray(vals, float)
    return f"{fmt.format(v.mean())} (sd {v.std(ddof=1) if len(v) > 1 else float('nan'):.3f}; " + ", ".join(fmt.format(x) for x in v) + ")"


def main(argv=None) -> int:
    from settings import app_settings
    argv = sys.argv[1:] if argv is None else argv
    runs_dir = Path(argv[0]) if argv else ROOT / "runs"
    st = app_settings()
    S = [study(runs_dir / name, st) for name in st["character"]["runs"]]
    print("runs:", ", ".join(s["name"] for s in S), "| each number: mean (sd over the runs; one value per run)")

    print(f"\n== which characters: {', '.join(str(s['dir']['n']) for s in S)} people (MODEL C5.5)")
    for key, title in (("dir", "sd of the outcome per sd of the trait, the six others held fixed"),
                       ("dir_cohort", "the same within the birth decade")):
        print(f"\n{title}")
        for o in OUTCOMES:
            print(f"  {o}")
            for j, tr in enumerate(TRAITS):
                print(f"    {tr}  b {_row([s[key][o]['b'][j] for s in S])}  t " + ", ".join(f"{s[key][o]['t'][j]:+.1f}" for s in S))
    for key in ("dir", "dir_cohort"):
        ts = np.array([s[key][o]["t"][TRAITS.index(p)] for s in S for o in OUTCOMES for p in PLACEBOS])
        print(f"\nplacebos W and C ({key}): {len(ts)} t values, sd {ts.std():.2f}, largest |t| {np.abs(ts).max():.2f}")
    print("\ncosine between two outcomes' directions (two random directions in 7 dimensions: mean 0, sd 0.38)")
    names = list(OUTCOMES)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            print(f"  {a} / {b}: {_row([cosine(s['dir'][a]['b'], s['dir'][b]['b']) for s in S], '{:+.2f}')}"
                  f" | within the birth decade {_row([cosine(s['dir_cohort'][a]['b'], s['dir_cohort'][b]['b']) for s in S], '{:+.2f}')}")
    sp = [split(s["dir"]["happiness"]["b"], s["dir"]["wealth"]["b"]) for s in S]
    print(f"\nhappiness = c x wealth + r, r orthogonal to wealth: c {_row([c for c, _ in sp], '{:+.2f}')}")
    for j, tr in enumerate(TRAITS):
        print(f"    r_{tr} {_row([r[j] for _, r in sp])}")
    print("\nthe same people as the app: top-share overlap recomputed | stored in winners.parquet | chance")
    for s in S:
        print(f"  {s['name']}: " + "; ".join(f"{a}/{b} {x:.3f} | {y:.3f} | {c:.3f}" for (a, b), (x, y, c) in s["overlaps"].items()))
    print("\na person's mean effort on the seven traits (sd per sd)")
    for j, tr in enumerate(TRAITS):
        print(f"    {tr}  b {_row([s['dir_effort']['effort']['b'][j] for s in S])}")

    print(f"\n== work: worker-years {', '.join(str(len(s['w']['e'])) for s in S)}; people with {st['character']['min_years']} "
          f"of them {', '.join(str(s['between']['n']) for s in S)}; years from {S[0]['burn']:.0f}")
    stat = lambda f, fmt="{:+.3f}": _row([f(s) for s in S], fmt)                        # noqa: E731
    print(f"  mean effort e: {stat(lambda s: s['w']['e'].mean(), '{:.3f}')}")
    print(f"  mean care load t: {stat(lambda s: s['w']['care'].mean(), '{:.3f}')}")
    print(f"  mean free effort e°: {stat(lambda s: s['t']['e0'].mean(), '{:.3f}')} | with no care load {stat(lambda s: s['t']['e0_alone'].mean(), '{:.3f}')}")
    print(f"  first unit of work pleasant: {stat(lambda s: s['t']['pleasant'].mean(), '{:.3f}')} | with no care load {stat(lambda s: s['t']['pleasant_alone'].mean(), '{:.3f}')}")
    print(f"  share of worker-years with e > e° + 0.05: {stat(lambda s: (s['w']['e'] > s['t']['e0'] + 0.05).mean(), '{:.3f}')}")
    print(f"  work for money M: {stat(lambda s: money_share(s['w']['e'], s['t']['e0']), '{:.3f}')}")
    print(f"  direct payoff g of the work done, in ln H: mean {stat(lambda s: s['t']['g'].mean())} | median {stat(lambda s: np.median(s['t']['g']))}")
    print(f"  share of worker-years with g < 0: {stat(lambda s: (s['t']['g'] < 0).mean(), '{:.3f}')}")
    print(f"  for scale, sd of ln H over the worker-years: {stat(lambda s: np.log(s['w']['H']).std(), '{:.3f}')}")
    print(f"  the joy term ln(1 + j e) alone: mean {stat(lambda s: np.log1p(s['cfg'].effort.j0 * s['w']['G'] * s['w']['e']).mean())}")
    rk = lambda a: np.argsort(np.argsort(a))                                             # noqa: E731
    print(f"  rank correlation of effort and happiness over the worker-years: {stat(lambda s: _corr(rk(s['w']['e']), rk(s['w']['H'])), '{:+.2f}')}")
    def slopes(rows):
        for key, title in rows:
            print(f"  {title}: b {stat(lambda s: s[key]['b'])} | z " + ", ".join(f"{s[key]['b'] / s[key]['se']:+.1f}" for s in S)
                  + f" | r {stat(lambda s: s[key]['r'], '{:+.2f}')}")
    slopes((("between", "between people: slope of mean H on mean e"), ("within", "within one life: slope of H on e"),
            ("within_age", "within one life, age removed")))
    print("\n  by need for money (within-year fifths of lambda, low need first): mean e | e° | e - e° | g | H | care")
    for q in range(len(S[0]["need"]["n"])):
        print(f"    {q + 1}: " + " | ".join(f"{np.mean([s['need'][c][q] for s in S]):+.3f}" for c in ("e", "e0", "beyond", "g", "H", "care"))
              + "   (e - e° per run: " + ", ".join(f"{s['need']['beyond'][q]:+.3f}" for s in S) + ")")
    print("\n  by thirds of engagement G (all runs): mean e | e° | g | H | share g < 0")
    G = np.concatenate([s["w"]["G"] for s in S])
    cut = np.quantile(G, [1 / 3, 2 / 3])
    for q in range(3):
        m = [np.digitize(s["w"]["G"], cut) == q for s in S]
        print(f"    {q + 1}: " + " | ".join(f"{np.mean([f(s, k) for s, k in zip(S, m)]):+.3f}" for f in (
            lambda s, k: s["w"]["e"][k].mean(), lambda s, k: s["t"]["e0"][k].mean(), lambda s, k: s["t"]["g"][k].mean(),
            lambda s, k: s["w"]["H"][k].mean(), lambda s, k: (s["t"]["g"][k] < 0).mean())))

    full = st["character"]["full_life_years"]
    print("\n== added after the results")
    print("  by age band: mean e | care | H | lambda | g")
    bands = st["character"]["age_bands"]
    for q in range(len(bands) - 1):
        print(f"    {bands[q]}-{bands[q + 1] - 1}: " + " | ".join(f"{np.mean([s['ages'][c][q] for s in S]):+.3f}" for c in ("e", "care", "H", "lam", "g")))
    print(f"  people with {full} worker-years: {', '.join(str(s['between_full']['n']) for s in S)}")
    slopes((("between_age", "between people, age removed"), ("between_full", f"between people with {full} worker-years, nothing removed"),
            ("within_care", "within one life, age removed, care held fixed"),
            ("care_on_e", "within one life, age removed: slope of care on e")))
    print("  over the people with worker-years, sd per sd of the trait (D, A and G together)")
    for o in ("happiness at work", "care"):
        print(f"    {o}: " + "; ".join(f"{tr} {_row([s['dir_work'][o]['b'][j] for s in S])}" for j, tr in enumerate(S[0]["dir_work"]["traits"])))

    if len(argv) > 1:
        out = Path(argv[1])
        out.mkdir(parents=True, exist_ok=True)
        for f in plots(S, out):
            print("plot:", f)
    return 0


TRAIT_LABEL = {"I": "intelligence", "D": "discipline", "A": "ambition", "W": "warmth", "P": "patience",
               "C": "contentment", "G": "engagement"}
BLUE, ORANGE, AQUA, INK, GREY = "#257de0", "#f47230", "#00b894", "#1a1a1a", "#878787"


def plots(S: list[dict], out: Path) -> list[Path]:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    files = []

    def done(fig, name):
        for a in fig.axes:
            a.spines[["top", "right"]].set_visible(False)
        fig.tight_layout()
        fig.savefig(out / name, dpi=130)
        plt.close(fig)
        files.append(out / name)

    # 1. what one sd of a trait is worth; happiness against wealth
    fig, (a, b) = plt.subplots(1, 2, figsize=(13, 4.4), gridspec_kw={"width_ratios": [1.7, 1]})
    coef = {o: np.array([s["dir"][o]["b"] for s in S]) for o in OUTCOMES}
    for k, (o, col) in enumerate(zip(OUTCOMES, (BLUE, ORANGE, AQUA))):
        x = np.arange(len(TRAITS)) + (k - 1) * 0.26
        a.bar(x, coef[o].mean(0), 0.235, color=col, label={"wealth": "wealth rank"}.get(o, o))
        for row in coef[o]:
            a.plot(x, row, "o", ms=3.2, color=INK, zorder=3)
    for p in PLACEBOS:
        a.axvspan(TRAITS.index(p) - 0.5, TRAITS.index(p) + 0.5, color="#efefef", zorder=0)
    a.axhline(0, color=GREY, lw=0.8)
    a.set_xticks(range(len(TRAITS)), [TRAIT_LABEL[t] + ("\n(read by no rule)" if t in PLACEBOS else "") for t in TRAITS], fontsize=8.5)
    a.set_ylabel("sd of the outcome per sd of the trait")
    a.set_title("What one sd of a trait is worth (bars: mean of the runs; dots: each run)", fontsize=10)
    a.legend(frameon=False, fontsize=9)
    lim = 1.15 * max(np.abs(coef["happiness"]).max(), np.abs(coef["wealth"]).max())
    b.plot([-lim, lim], [-lim, lim], color=GREY, lw=0.8, ls="--")
    b.axhline(0, color=GREY, lw=0.6)
    b.axvline(0, color=GREY, lw=0.6)
    for j, t in enumerate(TRAITS):
        b.plot(coef["wealth"][:, j], coef["happiness"][:, j], "o", ms=3.2, color=GREY)
        b.plot(coef["wealth"][:, j].mean(), coef["happiness"][:, j].mean(), "o", ms=7, color=BLUE)
        if t not in PLACEBOS:
            b.annotate(TRAIT_LABEL[t], (coef["wealth"][:, j].mean(), coef["happiness"][:, j].mean()), textcoords="offset points",
                       xytext=(8, -12 if t == "P" else 4), fontsize=8.5)
    b.annotate("warmth, contentment\n(read by no rule)", (0, 0), textcoords="offset points", xytext=(-8, 8), fontsize=8.5, ha="right")
    b.set_xlim(-0.6 * lim, lim)
    b.set_ylim(-0.6 * lim, lim)
    b.set_xlabel("worth in wealth rank")
    b.set_ylabel("worth in happiness")
    b.set_title("On the dashed line a trait pays the same in both", fontsize=10)
    done(fig, "F-010-traits.png")

    # 2. the discipline-engagement plane: free effort, and the effort given
    cfg = S[0]["cfg"]
    D = np.concatenate([s["w"]["D"] for s in S])
    G = np.concatenate([s["w"]["G"] for s in S])
    om = float(np.mean(np.concatenate([s["w"]["om_F"] for s in S])))
    edges = np.linspace(0, 1, 21)
    iD, iG = np.clip(np.digitize(D, edges) - 1, 0, 19), np.clip(np.digitize(G, edges) - 1, 0, 19)
    cnt = np.zeros((20, 20))
    np.add.at(cnt, (iG, iD), 1)
    fig, ax = plt.subplots(1, 2, figsize=(12.5, 4.9), sharey=True)
    xs = np.linspace(0, 1, 200)
    line = om * _ck(cfg, xs) / (cfg.effort.j0 * (1 + cfg.needs.eps))
    for a, val, title in ((ax[0], np.concatenate([s["t"]["e0_alone"] for s in S]), "Free effort e° with no care load: what one would give for nothing"),
                          (ax[1], np.concatenate([s["w"]["e"] for s in S]), "The effort given")):
        tot = np.zeros((20, 20))
        np.add.at(tot, (iG, iD), val)
        with np.errstate(invalid="ignore", divide="ignore"):
            grid = np.where(cnt >= 30, tot / cnt, np.nan)
        im = a.imshow(grid, origin="lower", extent=(0, 1, 0, 1), vmin=0, vmax=1, cmap="Blues", aspect="auto")
        a.plot(xs, line, color=INK, lw=1.4, ls="--")
        a.set_xlim(0, 1)
        a.set_ylim(0, 1)
        a.set_xlabel("discipline D")
        a.set_title(title, fontsize=10)
    ax[0].set_ylabel("engagement G")
    ax[0].annotate("below the dashed line the first\nunit of work already costs:\nfree effort is zero", (0.3, 0.3), fontsize=9, ha="center", va="center")
    fig.colorbar(im, ax=ax, label="effort (mean of the worker-years in the cell)", fraction=0.03, pad=0.02)
    for a in fig.axes[:2]:
        a.spines[["top", "right"]].set_visible(False)
    fig.savefig(out / "F-010-plane.png", dpi=130, bbox_inches="tight")
    plt.close(fig)
    files.append(out / "F-010-plane.png")

    # 3. happiness against effort: between people, within one life, and by need for money
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(16, 4.4))
    for s, col in zip(S, (BLUE, ORANGE, AQUA)):
        bw = s["between_full"]
        x, y, n = binned(bw["x"], bw["y"], np.quantile(bw["x"], np.linspace(0, 1, 13)))
        a.plot(x, y, "o-", ms=4, lw=1.2, color=col, label=s["name"])
        wi = s["within_age"]
        x, y, n = binned(wi["x"], wi["y"], np.quantile(wi["x"], np.linspace(0, 1, 13)))
        b.plot(x, y, "o-", ms=4, lw=1.2, color=col)
    a.set_xlabel("a person's mean effort over their working years")
    a.set_ylabel("the person's mean happiness, same years")
    a.set_title("Between people with a whole working life (12 groups per run)", fontsize=10)
    a.legend(frameon=False, fontsize=8.5)
    b.axhline(0, color=GREY, lw=0.6)
    b.axvline(0, color=GREY, lw=0.6)
    b.set_xlabel("effort of the year minus the person's own mean (age removed)")
    b.set_ylabel("happiness minus the person's own mean")
    b.set_title("Within one life (12 groups of years per run)", fontsize=10)
    q = np.arange(1, len(S[0]["need"]["n"]) + 1)
    e = np.mean([s["need"]["e"] for s in S], axis=0)
    e0 = np.mean([s["need"]["e0"] for s in S], axis=0)
    c.bar(q, e0, 0.6, color=BLUE, label="free effort e°")
    c.bar(q, e - e0, 0.6, bottom=e0, color=ORANGE, label="beyond it: for money")
    c.set_xticks(q, ["lowest λ"] + [""] * (len(q) - 2) + ["highest λ"])
    c.set_xlabel("need for money (fifths of λ within the year)")
    c.set_ylabel("mean effort")
    c.set_ylim(0, 1.12)
    c.set_title("Effort by need for money (mean of the runs)", fontsize=10)
    c.legend(frameon=False, fontsize=8.5, loc="upper left", ncol=2)
    done(fig, "F-010-effort.png")
    return files


if __name__ == "__main__":
    raise SystemExit(main())
