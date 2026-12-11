"""T9, which knobs matter (docs/APP.md 9.11): each knob of `screen.knobs` at half and double its default, against the
default world. The math is analysis/screen.py. Takes the SEALED catalog (App.catalog()): a sealed world counts as missing."""
from __future__ import annotations

import math

from .atlas import TOPIC_OF, _default, _number, _runs
from .seeds import SUMMARY_LABELS


def _at(cat: dict, exp: dict | None, knob: str, v) -> str | None:
    """The experiment's world where knob = v, None if there is none (or it is sealed)."""
    for wid in (exp or {}).get("worlds", []):
        x = cat["worlds"][wid]["diff"].get(knob)
        if _number(x) and math.isclose(float(x), float(v), rel_tol=1e-9, abs_tol=1e-12) and not cat["worlds"][wid].get("sealed"):
            return wid
    return None


def _values(cat: dict, wid: str | None, key: str) -> list[float]:
    return [] if wid is None else [float(r["summary"][key]) for r in _runs(cat, wid) if _number(r["summary"].get(key))]


def room(cat: dict, settings: dict, default_config=None) -> dict:
    """GET /api/screen. LookupError: no world of the screen is finished yet."""
    from bets import pooled_sd
    from screen import effect, values
    sc, need, default = settings["screen"], int(settings["compare"]["min_seeds"]), _default(default_config)
    keys = list(settings["catalog"]["headline"])
    exps = {e["knobs"][0]: e for e in cat["experiments"]
            if len(e["knobs"]) == 1 and float(e["years"]) == float(sc["years"]) and int(e["n0"]) == int(sc["n0"])}
    rows, worlds = [], set()
    for knob in sc["knobs"]:
        x0, exp = default[knob], exps.get(knob)
        lo, hi = values(x0, sc["factor"])
        mid = exp["reference"] if exp and exp.get("reference") and not cat["worlds"][exp["reference"]].get("sealed") else None
        w = [_at(cat, exp, knob, lo), mid, _at(cat, exp, knob, hi)]
        if w[0] or w[2]:
            worlds |= {x for x in w if x}
        rows.append({"key": knob, "x0": x0, "lo": lo, "hi": hi, "experiment": exp["id"] if exp else None, "w": w,
                     "missing": not all(w), "placebo": knob == sc.get("placebo")})
    if not worlds:
        raise LookupError("No world of the screen is finished yet: run `python analysis/screen.py plan`.")
    spread = {k: pooled_sd([v for v in (_values(cat, w, k) for w in sorted(worlds)) if len(v) >= need]) for k in keys}
    for r in rows:
        vals = {k: [_values(cat, w, k) for w in r["w"]] for k in keys}
        r["few"] = any(len(v) < need for v in vals[keys[0]]) if keys else True
        r["cells"] = {k: effect(*vals[k], spread[k], float(sc["beyond"])) for k in keys}
        del r["w"]
    rank = lambda r: max((abs(c["E"]) for c in r["cells"].values() if c["E"] is not None), default=-1.0)   # noqa: E731
    rows.sort(key=lambda r: (r["placebo"], -rank(r), r["key"]))
    return {"years": sc["years"], "n0": sc["n0"], "factor": sc["factor"], "beyond": sc["beyond"], "placebo": sc.get("placebo"),
            "min_seeds": need, "spread": spread, "knobs": rows,
            "outcomes": [{"key": k, "label": SUMMARY_LABELS.get(k, k), "topic": TOPIC_OF.get(k, "money")} for k in keys]}


def rack(cat: dict, settings: dict, default_config=None) -> dict | None:
    """The scene object at the meadow's edge, when a world of the screen is finished."""
    try:
        d = room(cat, settings, default_config)
    except LookupError:
        return None
    n = sum(not r["missing"] for r in d["knobs"])
    return {"id": "levers", "kind": "levers", "label": "Which knobs matter",
            "tip": "Which knobs matter · each knob at half and double",
            "sheet": {"title": "Which knobs matter",
                      "claim": f"Each knob at half and double its default, {_n(d['years'])} years, against the default world: "
                               "how far each one moves the headline numbers, in seed spreads.",
                      "rows": [["Knobs screened", f"{n} of {len(d['knobs'])}"],
                               ["Beyond luck", f"above {_n(d['beyond'])} sd of what luck alone gives"]],
                      "note": "From docs/ANALYSIS.md, section Which knobs matter."},
            "opens": {"depth": "room", "room": "levers"}}


def _n(v) -> str:
    return f"{float(v):g}"
