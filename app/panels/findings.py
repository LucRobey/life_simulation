"""The findings (M5, docs/APP.md 8.3 P1, P3, Z2, LAYOUT.md 4.5): what emerged, and is it real.

Everything is read from the digest v4 (analysis/selection.py, analysis/detectors/): the island is
the village of the shared year with a flag where each finding lives; a flag's sheet is the
evidence card of one insight; three rooms: Gene fate (P1), Winners (P3), the Breeding bench (Z2).
The page never computes a number: every board below is sent whole.
"""
from __future__ import annotations

import re

import numpy as np

from .. import notions as N
from ..scenes import context, marks, n_, pick_year, plural, village, x_

# Where each finding lives on the island (LAYOUT.md 4.5; owner, M5): gene -> place.
PLACE_OF_GENE = {"d_child": "nursery", "altruism": "nursery", "I": "school", "D": "market", "G": "market",
                 "A": "manor", "C": "manor", "W": "square", "P": "square", "theta": "square",
                 **{g: "square" for g in ("b_age", "b_gap", "b_wealth", "b_wage", "b_happy", "b_similar")}}
PLACE_OF_DETECTOR = {"winners": "graveyard"}
DRIFT_PLACE = "board"
PLACES = {"bakery": "The bakery", "manor": "The richest house", "graveyard": "The graveyard", "square": "The square",
          "school": "The school", "market": "The market", "nursery": "The nursery", "board": "The notice board"}
PLACE_TOPIC = {"bakery": "body", "manor": "money", "graveyard": "body", "square": "mind", "school": "learning",
               "market": "money", "nursery": "family", "board": "genes"}
WHY_HERE = {"bakery": "the bakery holds the price of food; no gene lives here",
            "nursery": "the nursery holds what decides children: the desire for them and altruism",
            "school": "the school holds intelligence, the speed of learning",
            "market": "the market holds discipline and engagement, what makes work cost less or please more",
            "manor": "the richest house holds ambition and contentment, what makes people want more",
            "square": "the square is where people meet: warmth, patience and the tastes of the love market",
            "graveyard": "the graveyard is where lives are counted whole: descendants, wealth and happiness",
            "board": "the genes not flagged have no place of their own: they stay on the notice board"}
# A prediction that is not about one gene lives at the place of its topic (M7).
PLACE_OF_TOPIC = {"money": "manor", "body": "bakery", "mind": "square", "family": "nursery", "learning": "market",
                  "genes": "board"}
WHY_TOPIC = {"money": "the richest house holds wealth: dynasties, what money buys and what it does to happiness",
             "body": "the bakery holds food and its price",
             "mind": "the square holds happiness and where people meet",
             "family": "the nursery holds couples, children and who cares for them",
             "learning": "the market holds work: effort, skill and wages",
             "genes": "the notice board holds what has no place of its own"}
FLAG_VERDICTS = ("supported", "refuted")          # only these get a flag (LAYOUT.md 4.5); the rest live in the list
VERDICT_ORDER = ("supported", "refuted", "undecided", "not testable yet")
TOPICS = ("money", "body", "mind", "family", "learning", "genes")
BOARD_SOURCES = [("MODEL C5", "MODEL.md C5: evolution of character, love and children"),
                 ("A11 love", "MODEL.md A11: the love market"),
                 ("ANALYSIS", "ANALYSIS.md: the first hypotheses")]
ROOMS = [("hypotheses", "The hypothesis board", "P6", "Every prediction written before the runs, one row each, with "
          "its verdict and its z: supported, refuted, undecided or not testable yet."),
         ("fate", "Gene fate", "P1", "Every gene, generation by generation: its mean against the drift funnel, its "
          "z-scores, the Price split and the joint gradients."),
         ("winners", "Winners by criterion", "P3", "The people with the most descendants, the richest and the happiest: "
          "their character and how often they are the same people."),
         ("bench", "The breeding bench", "Z2", "Pick two parents: the model's own inheritance draws their children, "
          "then the people of the run who look like them."),
         ("landscape", "Fitness landscape", "P2", "Who has more children who reach 18, trait by trait: the curve of "
          "relative fitness, its slope and its bend, and the map of two traits at once."),
         ("customs", "Emerging customs", "P7", "What couples, mothers and heirs do, generation after generation: "
          "each custom's value per window of 30 years and its trend, then any column by generation."),
         ("personality", "Personality map", "P8", "Which characters end richer, happier or with more children: "
          "the seven traits by third, then the map of two chosen traits.")]
CUSTOM = "custom"                                   # a custom's card (P7): not a verdict, never a flag (APP.md 9.9)
CRITERIA_TITLES = {"descendants": "Most descendants", "wealth": "Richest", "happiness": "Happiest"}
WHO = {"descendants": "people with the most descendants", "wealth": "richest", "happiness": "happiest"}
CRITERIA_SAY = {"descendants": "children who reached 18", "wealth": "mean wealth rank over the adult years",
                "happiness": "mean happiness over the adult years"}
TRAITS = list("IDAWPCG")
SIGMOID_GENES = set(TRAITS) | {"d_child", "altruism"}


def short_name(g: str) -> str:
    """A gene's name short enough for a board's row: its symbol (β_age, δ) or its trait name."""
    from selection import GENE_NAMES, GENE_SYMBOLS
    return GENE_SYMBOLS.get(g) or GENE_NAMES.get(g, g)


def gene_name(g: str) -> str:
    from selection import GENE_NAMES, GENE_SYMBOLS
    sym = GENE_SYMBOLS.get(g)
    return GENE_NAMES.get(g, g) + (f" ({sym})" if sym else "")


def cap(s: str) -> str:
    return s[:1].upper() + s[1:]


def _digest():
    import digest  # analysis/digest.py
    return digest


def need_v4(run_dir, run_id: str) -> None:
    if _digest().version(run_dir) < 4:
        raise LookupError(f"The run '{run_id}' has a digest from an older version of the app: compute it again.")


# ---------------------------------------------------------------- the findings and where they live
def place_of(c: dict) -> str:
    """The place of a finding: a gene's place, the winners' graveyard, or (a prediction not about one
    gene) the place of its topic."""
    data = c.get("data") or {}
    if c["id"] == "gene_selection:drift":
        return DRIFT_PLACE
    if c["detector"] in PLACE_OF_DETECTOR:
        return PLACE_OF_DETECTOR[c["detector"]]
    if data.get("gene") in PLACE_OF_GENE:
        return PLACE_OF_GENE[data["gene"]]
    return PLACE_OF_TOPIC.get(data.get("topic"), DRIFT_PLACE)


def topic_of(c: dict) -> str:
    """The topic of a finding (its chip and its sheet's edge): a prediction's own, genes otherwise."""
    return (c.get("data") or {}).get("topic") or ("family" if c["detector"] == "winners" else "genes")


def word_of(c: dict) -> str:
    """The word the list writes: the verdict, or "within drift" for a supported "no effect" finding."""
    if c["id"] == "gene_selection:drift" and c["verdict"] == "supported":
        return "within drift"
    return (c.get("data") or {}).get("word") or c["verdict"]


def subject_of(c: dict) -> str:
    data = c.get("data") or {}
    if c["verdict"] == CUSTOM:
        return f"A custom: {c['title'].split(':')[0]}"
    if c["detector"] == "hypotheses":
        return f"Prediction {data['number']} of {dict(BOARD_SOURCES)[data['source']].split(':')[0]}"
    if data.get("gene"):
        return cap(gene_name(data["gene"]))
    return "Winners by criterion" if c["detector"] == "winners" else "The genes within drift"


def board_of(c: dict) -> dict:
    """What the evidence card draws: a gene's fate, the winners, the z of the drifting genes, or the z
    of a prediction's parts (none when it cannot be tested)."""
    data = c.get("data") or {}
    if c["verdict"] == CUSTOM:
        return {"kind": "custom", "custom": data.get("custom"), "topic": data.get("topic"), "unit": data.get("unit"),
                "windows": data.get("windows", []), "slope": data.get("slope"), "se": data.get("se"), "z": data.get("z")}
    if c["detector"] == "hypotheses":
        parts = [p for p in data.get("parts", []) if p.get("z") is not None]
        return {"kind": "hypothesis", "topic": data.get("topic"), "labels": [p["label"] for p in parts],
                "names": [f"{p['label']}: {p['word']}" for p in parts], "z": [p["z"] for p in parts],
                "waits": data.get("waits") or ""}
    if c["detector"] == "winners":
        return {"kind": "winners"}
    if c["id"] == "gene_selection:drift":
        genes = data.get("genes", [])
        return {"kind": "drift", "genes": genes, "Z": data.get("Z", {}), "names": {g: gene_name(g) for g in genes},
                "short": {g: short_name(g) for g in genes}}
    return {"kind": "fate", "gene": data.get("gene")}


def status(cards: list[dict]) -> str:
    """The sign's line: '8 supported · 2 refuted · 9 within drift'."""
    if not cards:
        return "no finding yet"
    count = {v: 0 for v in VERDICT_ORDER + (CUSTOM,)}
    drift = 0
    for c in cards:
        if c["id"] == "gene_selection:drift" and c["verdict"] == "supported":
            drift = len((c.get("data") or {}).get("genes", []))
        else:
            count[c["verdict"]] += 1
    parts = [f"{k} {v}" for v, k in count.items() if k and v != CUSTOM]
    if drift:
        parts.append(f"{drift} within drift")
    if count[CUSTOM]:
        parts.append(plural(count[CUSTOM], "custom"))
    return " · ".join(parts)


def run_status(run_dir) -> str:
    return status(_digest().read_insights(run_dir)) if _digest().version(run_dir) >= 4 else "digest too old"


def item(c: dict) -> dict:
    """A finding in a list: its title, verdict, word and topic; it opens the finding's sheet."""
    return {"label": c["title"], "value": word_of(c), "open": c["id"], "verdict": c["verdict"], "word": word_of(c),
            "topic": topic_of(c)}


def chips(cards: list[dict]) -> dict:
    """The chips of the findings list (P5): one per verdict and one per topic present, with counts."""
    by_v = {v: sum(c["verdict"] == v for c in cards) for v in VERDICT_ORDER + (CUSTOM,)}
    by_t = {t: sum(topic_of(c) == t for c in cards) for t in TOPICS}
    return {"verdicts": [{"id": v, "label": "Customs" if v == CUSTOM else v, "n": k} for v, k in by_v.items() if k],
            "topics": [{"id": t, "label": t, "n": k} for t, k in by_t.items() if k]}


def scene(run_dir, run: dict, world: dict | None, settings: dict, year=None) -> dict:
    """The findings (LAYOUT.md 4.5): the village of the shared year, a flag per supported or refuted
    finding at its place, the places (each lists its flags), the notice board (every finding with chips
    by verdict and topic, P5, and the rooms) and the rooms (P6 hypothesis board, P1, P3, Z2)."""
    from ..scenes import digest_years
    need_v4(run_dir, run["id"])
    cards = _digest().read_insights(run_dir)
    y = pick_year(digest_years(run_dir), year)
    v = village(run_dir, y, settings)
    flag = float(settings["digest"]["z_flag"])
    objects, at = [], {p: [] for p in PLACES}
    for c in cards:
        p = place_of(c)
        planted = c["verdict"] in FLAG_VERDICTS
        if planted:
            at[p].append(c)
        why_here = WHY_HERE[p] if (c.get("data") or {}).get("gene") or c["detector"] != "hypotheses" else \
            WHY_TOPIC.get(topic_of(c), WHY_HERE[p])
        here = (f"Planted at {PLACES[p].lower()}: {why_here}." if planted else
                "No flag: a custom is a change over generations, not a verdict. It lives in the notice board's list "
                "and in the room Emerging customs." if c["verdict"] == CUSTOM else
                f"No flag: only supported and refuted findings get one. It lives in the notice board's list"
                + (" and on the hypothesis board." if c["detector"] == "hypotheses" else "."))
        subject = subject_of(c)
        objects.append({
            "id": c["id"], "kind": "flag" if planted else "finding", "place": p, "verdict": c["verdict"],
            "word": word_of(c), "topic": topic_of(c), "label": cap(subject), "tip": f"{word_of(c)}: {c['title']}",
            "sheet": {"topic": topic_of(c), "title": cap(subject), "claim": c["title"],
                      "evidence": {"verdict": c["verdict"], "word": word_of(c), "effect": c["text"], "why": c["why"],
                                   "here": here, "board": board_of(c) | {"flag": flag}, "lens": c["lens"]},
                      "note": "Found by the checks this run ran when its digest was written (MODEL.md C1.1, C5.5, C5.6; "
                              "ANALYSIS.md P7 for the customs)."},
            "opens": {"depth": "sheet"}})
    for p, title in PLACES.items():
        if p == "board":
            continue
        mine = at[p]
        objects.append({"id": p, "kind": p, "label": title,
                        "tip": plural(len(mine), "flag") + " here" if mine else "No flag stands here",
                        "sheet": {"topic": PLACE_TOPIC[p], "title": title,
                                  "claim": (f"{plural(len(mine), 'finding')} planted here: {WHY_HERE[p]}." if mine else
                                            f"No flag stands here; {WHY_HERE[p]}."),
                                  "list": [item(c) for c in mine]},
                        "opens": {"depth": "sheet"}})
    for rid, title, panel, text in ROOMS:
        objects.append({"id": rid, "kind": "room", "label": title, "tip": text, "panel": panel,
                        "sheet": {"topic": "genes", "title": title, "claim": text}, "opens": {"depth": "room"}})
    findings = [item(c) for c in cards]
    rooms = [{"label": title, "value": text, "open": rid, "room": True} for rid, title, _, text in ROOMS]
    n_flags = sum(c["verdict"] in FLAG_VERDICTS for c in cards)
    objects.append({"id": "board", "kind": "board", "label": "The notice board",
                    "tip": f"Every finding of this run ({len(cards)}) and the {len(ROOMS)} rooms",
                    "sheet": {"topic": "genes", "title": "The notice board",
                              "claim": f"{plural(len(cards), 'finding')} of this run, the strongest first ({status(cards)}); "
                                       f"{plural(n_flags, 'flag')} on the island, for the supported and refuted ones.",
                              "rooms": rooms, "findings": findings, "chips": chips(cards)},
                    "opens": {"depth": "sheet"}})
    mk = marks(v, settings)
    s = settings["scene"]
    from . import lenses as LN
    legend = (f"The village of year {y}, the shared year. " + LN.village_legend(settings) + " A flag stands where each supported or "
              f"refuted finding lives; its colour, the mark on its cloth and its word give the verdict: green with a tick "
              f"\"supported\", red with a cross \"refuted\". Undecided findings (grey dot, |z| below {flag:g}) and those not "
              f"testable yet (grey dot) have no flag: the notice board lists every finding and opens the rooms, the "
              f"hypothesis board first.")
    from . import lenses as LN                      # the village is The years' Village lens of year y (M7b)
    homes = LN.homes(run_dir, settings).get(y, [])
    who = {m[0] for h in homes for m in h[3]}
    people = {i: v for i, v in LN.people(run_dir).items() if i in who}
    return {"context": context(run, world, y), "status": status(cards), "legend": legend, "objects": objects,
            "village": {"year": y, "pop": v["pop"], **mk, "say": f"{n_(v['pop'])} alive in year {y}"},
            "lens": LN.block(run_dir, settings, "village", None, [y]), "homes": [homes], "people": people,
            "lenses": [], "sample_every": int(settings["lenses"]["sample_every"]),
            "lists": [{"title": "Findings", "topic": "genes", "items": findings},
                      {"title": "Rooms", "topic": "genes", "items": rooms}]}


# ---------------------------------------------------------------- P6: the hypothesis board
C5_5 = ("MODEL C5", "5", "The character with the most descendants is not the happiest.", "family")


def hypothesis_board(run_dir, settings: dict) -> dict:
    """P6 (LAYOUT.md 4.5): every prediction, grouped by where it was written, one row each (number,
    prediction, verdict and word, z, what an untestable one waits for), in the order written; a row
    opens its evidence card (the card's id). Read from the hypotheses detector's cards and, for C5.5,
    the winners' card (MODEL.md C5.5, C5.6)."""
    if _digest().version(run_dir) < 5:
        raise LookupError("This run's digest is older than the hypothesis tests (digest v5): compute it again.")
    cards = _digest().read_insights(run_dir)
    flag = float(settings["digest"]["z_flag"])
    rows = {s: [] for s, _ in BOARD_SOURCES}
    for c in (c for c in cards if c["detector"] == "hypotheses"):
        d = c["data"]
        rows[d["source"]].append({"id": c["id"], "test": d["test"], "number": d["number"], "prediction": d["prediction"],
                                  "verdict": c["verdict"], "word": d["word"], "z": d["z"], "topic": d["topic"],
                                  "waits": d.get("waits") or ""})
    w = next((c for c in cards if c["id"] == "winners:c5_5"), None)
    if w is not None:
        src, num, pred, topic = C5_5
        rows[src].append({"id": w["id"], "test": "C5.5", "number": num, "prediction": pred, "verdict": w["verdict"],
                          "word": w["verdict"], "z": w["data"].get("z"), "topic": topic, "waits": "",
                          "note": "the share of winners in common against chance (MODEL.md C5.5)"})
    order = lambda r: [int(x) if x.isdigit() else x for x in re.findall(r"\d+|\D+", r["number"])]  # noqa: E731
    groups = [{"source": s, "title": title, "rows": sorted(rows[s], key=order)} for s, title in BOARD_SOURCES]
    every = [r for g in groups for r in g["rows"]]
    count = {v: sum(r["verdict"] == v for r in every) for v in VERDICT_ORDER}
    say = " · ".join(f"{k} {v}" for v, k in count.items() if k)
    return {"flag": flag, "groups": groups, "count": count, "say": f"{len(every)} predictions: {say}.",
            "note": f"Each test is written so that the prediction says \"the effect is positive\": z = effect / its "
                    f"standard error. Supported when z ≥ {flag:g}, refuted when z ≤ −{flag:g}, undecided between (this "
                    f"run cannot tell); a \"no effect\" prediction is supported, \"within drift\", when every |Z| < "
                    f"{flag:g}. Not testable yet: the run lacks what the test needs, or the test compares two worlds. One "
                    f"observation per person, couple or household (MODEL.md C5.6). ANALYSIS.md 8 (cobweb cycles in "
                    f"sectors) was removed with the sectors (D-002)."}


# ---------------------------------------------------------------- P1: a gene's fate
def genes_of(run_dir) -> list[dict]:
    g = _digest().read_part(run_dir, "genes")
    out = []
    for gene in dict.fromkeys(g["gene"].tolist()):
        Z = float(g["Z"][g["gene"] == gene][0])
        out.append({"id": gene, "name": gene_name(gene), "short": short_name(gene), "Z": Z,
                    "place": PLACE_OF_GENE.get(gene, DRIFT_PLACE)})
    return out


def fate(run_dir, gene: str, settings: dict, year=None) -> dict:
    """P1 board of one gene: the mean per generation in its drift funnel, z per generation, S/T split."""
    g = _digest().read_part(run_dir, "genes", [("gene", "=", gene)])
    if not len(g["gen"]):
        raise KeyError(gene)
    flag = float(settings["digest"]["z_flag"])
    o = np.argsort(g["gen"])
    g = {k: v[o] for k, v in g.items()}
    mid = ((g["from"] + g["to"]) / 2).round().astype(int).tolist()
    z0, sigma = float(g["mean"][0]), g["sigma"]
    gens = [{"k": int(k), "from": float(a), "to": float(b), "n": int(n), "Ne": float(ne), "wbar": float(w)}
            for k, a, b, n, ne, w in zip(g["gen"], g["from"], g["to"], g["n"], g["Ne"], g["wbar"])]
    peg = None
    if year not in (None, ""):
        yv = float(year)
        inside = [i for i, r in enumerate(gens) if r["from"] <= yv < r["to"]]
        peg = inside[0] if inside else (0 if yv < gens[0]["from"] else len(gens) - 1)
    Z, K, r = float(g["Z"][0]), int(g["K"][0]), float(g["r_drift"][0])
    name = gene_name(gene)
    scale = "the gene itself (the trait is σ of it)" if gene in SIGMOID_GENES else "the gene, used as it is"
    say = (f"{cap(name)}: pooled Z = {Z:+.1f} over {K} generations"
           + (f", the mean at {r:.1f}× the drift band." if np.isfinite(r) else "."))
    clean = N.clean
    return {
        "gene": gene, "name": name, "flag": flag, "Z": Z, "K": K, "r_drift": r, "selected": bool(abs(Z) >= flag),
        "say": say, "peg": peg, "gens": gens,
        "funnel": {"x": mid, "xlabel": "generation (middle birth year)", "ylabel": f"mean {name}", "xint": True,
                   "series": [{"label": "mean of the generation", "y": clean(g["mean"]), "role": "main"}],
                   "band": {"lo": clean(z0 - 2 * sigma), "hi": clean(z0 + 2 * sigma), "label": "±2σ drift funnel"},
                   "lines": [{"y": z0, "label": "founders"}],
                   "note": f"The mean of {name} in each generation of parents (born in the same {settings['digest']['gen_years']} "
                           f"years); the shaded funnel is where chance alone keeps it 95 % of the time (±2σ_k from the "
                           f"founders' mean). Scale: {scale}."},
        "z": {"x": mid, "labels": [f"{int(a)}–{int(b)}" for a, b in zip(g["from"], g["to"])], "z": clean(g["z"]),
              "flag": flag, "grey": 2.0,
              "note": f"z = selection / its standard error in each generation: grey when |z| < 2, dashes at ±{flag:g}."},
        "price": {"x": mid, "S": clean(g["S"]), "T": clean(g["T"]), "dz": clean(g["dz"]),
                  "note": "Price: the change of the mean (Δz̄) = selection S + transmission T, exactly. S: parents with "
                          "a higher gene had more children who reached 18; T: what the children's genes add (mutation, "
                          "the partner's gene)."},
        "genes": genes_of(run_dir)}


# ---------------------------------------------------------------- P1: joint gradients
def gradients(run_dir) -> dict:
    gr = _digest().read_part(run_dir, "gradients")
    genes = list(dict.fromkeys(gr["gene"].tolist()))
    gens = sorted(set(gr["gen"].tolist()))
    B = np.full((len(gens), len(genes)), np.nan)
    T, R2, info = B.copy(), [], []
    for i, k in enumerate(gens):
        m = gr["gen"] == k
        for j, gene in enumerate(genes):
            mm = m & (gr["gene"] == gene)
            if mm.any():
                B[i, j], T[i, j] = gr["beta"][mm][0], gr["t"][mm][0]
        R2.append(float(gr["r2"][m][0]))
        info.append({"k": int(k), "from": float(gr["from"][m][0]), "to": float(gr["to"][m][0]), "n": int(gr["n"][m][0])})
    Z = {g["id"]: g["Z"] for g in genes_of(run_dir)}
    return {"genes": [{"id": g, "name": gene_name(g), "short": short_name(g), "Z": Z.get(g)} for g in genes], "gens": info,
            "rows": [f"{int(r['from'])}–{int(r['to'])}" for r in info], "beta": [N.clean(r) for r in B],
            "t": [N.clean(r) for r in T], "r2": N.clean(R2),
            "note": "Joint selection gradients β: relative fitness (children who reached 18 ÷ the generation's mean) "
                    "regressed on every gene at once, each in standard deviations of its generation. Colour: the sign of β "
                    "(warm = more children); strength: |t| = |β| / its standard error, pale below 2. R² = the share of "
                    "fitness all genes together explain."}


# ---------------------------------------------------------------- P3: winners by criterion
def winners(run_dir, settings: dict) -> dict:
    t = _digest().read_part(run_dir, "winners")
    q = float(settings["digest"]["winners_top"])
    if not len(t["kind"]):
        return {"testable": False, "say": "Not testable yet: too few people lived a whole life after the burn-in."}
    n, m = int(t["n"][0]), int(t["m"][0])
    from selection import GENE_NAMES
    cols = []
    for c, title in CRITERIA_TITLES.items():
        k = (t["kind"] == "trait") & (t["a"] == c)
        rows = [{"trait": tr, "label": cap(GENE_NAMES[tr]), "value": float(v), "se": float(s)}
                for tr, v, s in zip(t["b"][k], t["value"][k], t["se"][k])]
        cols.append({"id": c, "title": title, "by": CRITERIA_SAY[c], "rows": rows})
    pairs = []
    for kind in ("overlap", "spearman"):
        k = t["kind"] == kind
        for a, b, v, ch in zip(t["a"][k], t["b"][k], t["value"][k], t["chance"][k]):
            pairs.append({"kind": kind, "a": str(a), "b": str(b), "value": float(v), "chance": float(ch)})
    words = []
    for p in pairs:
        if p["kind"] == "overlap":
            words.append(f"{p['value'] * 100:.0f} % of the {WHO[p['a']]} are also among the "
                         f"{WHO[p['b']]} ({p['chance'] * 100:.0f} % by chance).")
    rho = {(p["a"], p["b"]): p["value"] for p in pairs if p["kind"] == "spearman"}
    words.append("Rank correlations over everyone: " + ", ".join(
        f"{a} and {b} ρ = {v:.2f}" for (a, b), v in rho.items()) + ".")
    o = next((p["value"] for p in pairs if p["kind"] == "overlap" and {p["a"], p["b"]} == {"descendants", "happiness"}), None)
    claim = (f"{o * 100:.0f} % of the {WHO['descendants']} are also among the {q * 100:.0f} % happiest; "
             f"{q * 100:.0f} % would be by chance." if o is not None else "")
    return {"testable": True, "n": n, "m": m, "q": q, "claim": claim, "columns": cols, "pairs": pairs, "words": words,
            "note": f"{n_(n)} people born after the burn-in who reached 18 and whose children could reach 18 in the run; "
                    f"the winners of each criterion are its top {q * 100:.0f} % ({n_(m)} people). A dot is the winners' "
                    f"mean trait minus everyone's, in standard deviations; the bar is ±2 standard errors (what a random "
                    f"group of {n_(m)} would give)."}


# ---------------------------------------------------------------- Z2: the breeding bench
def _person(people: dict, pid: int) -> int:
    hit = np.flatnonzero(people["id"] == pid)
    if not hit.size:
        raise LookupError(f"There is nobody with the id {pid} in this run.")
    return int(hit[0])


def random_couple(run_dir, year: int, seed: int, draw: int) -> tuple[int, int]:
    """A couple alive at the end of the year (woman, man), drawn with a seeded generator."""
    import pyarrow.parquet as pq
    t = pq.read_table(run_dir / "yearly.parquet", columns=["id", "partner", "sex"], filters=[("year", "=", int(year))])
    ids, partner, sex = (t.column(c).to_numpy() for c in ("id", "partner", "sex"))
    women = (partner >= 0) & (sex == 0)
    if not women.any():
        raise LookupError(f"Nobody lived in a couple in year {year}.")
    i = np.random.default_rng([seed, int(year), int(draw)]).integers(int(women.sum()))
    return int(ids[women][i]), int(partner[women][i])


def breed(run_dir, settings: dict, mother="random", father="random", year=None, n=None, draw=0) -> dict:
    """Z2: the children of two parents drawn by the model's own genetics.inherit (MODEL.md C1.1)."""
    from lifesim import genetics
    from ..rules import base_config
    from ..scenes import digest_years
    s = settings["digest"]
    n = int(n or s["breed_n"])
    if not 1 <= n <= 20000:
        raise ValueError("n")
    people = _digest().read_part(run_dir, "people")
    genes = [c[2:] for c in people if c.startswith("g_")]
    if not genes:
        raise LookupError("This run logged no genes.")
    y = pick_year(digest_years(run_dir), year)
    picked = "random" in (str(mother), str(father))
    if picked:
        mother, father = random_couple(run_dir, y, int(s["breed_seed"]), int(draw or 0))
    im, iff = _person(people, int(mother)), _person(people, int(father))
    G = np.column_stack([people["g_" + g] for g in genes])
    cfg = base_config(run_dir)
    rng = np.random.default_rng(int(s["breed_seed"]))
    kids = genetics.inherit(rng, cfg, np.tile(G[im], (n, 1)), np.tile(G[iff], (n, 1)))
    show = lambda j, x: genetics.sigmoid(x) if genes[j] in SIGMOID_GENES else x   # noqa: E731
    bins = int(s["breed_bins"])
    strips = []
    for j, g in enumerate(genes):
        vals, pm, pf = show(j, kids[:, j]), float(show(j, G[im, j])), float(show(j, G[iff, j]))
        lo, hi = min(vals.min(), pm, pf), max(vals.max(), pm, pf)
        if hi - lo < 1e-9:
            lo, hi = lo - 0.05, hi + 0.05
        hist, edges = np.histogram(vals, bins=bins, range=(lo, hi))
        q10, q50, q90 = np.quantile(vals, [0.1, 0.5, 0.9])
        strips.append({"gene": g, "name": cap(gene_name(g)), "trait": g in SIGMOID_GENES, "lo": float(lo), "hi": float(hi),
                       "counts": hist.tolist(), "mother": pm, "father": pf, "q10": float(q10), "q50": float(q50),
                       "q90": float(q90), "gene_mother": float(G[im, j]), "gene_father": float(G[iff, j]),
                       "gene_mean": float(kids[:, j].mean()), "gene_se": float(kids[:, j].std() / np.sqrt(n))})
    # the look-alikes: people of the C5.5 population nearest to the children's median traits
    tcols = [g for g in TRAITS if g in genes]
    med = np.array([np.median(genetics.sigmoid(kids[:, genes.index(g)])) for g in tcols])
    ok = np.asarray(people["eligible"], bool)
    look = []
    if ok.any() and tcols:
        X = genetics.sigmoid(np.column_stack([people["g_" + g][ok] for g in tcols]))
        d = np.sqrt(((X - med) ** 2).sum(axis=1))
        idx = np.flatnonzero(ok)[np.argsort(d, kind="mergesort")[:5]]
        for i, dist in zip(idx, np.sort(d, kind="mergesort")[:5]):
            look.append({"id": int(people["id"][i]), "sex": int(people["sex"][i]), "birth": float(people["birth"][i]),
                         "distance": float(dist), "w": int(people["w"][i]), "wealth": float(people["wealth"][i]),
                         "H": float(people["H"][i]),
                         "traits": {g: float(genetics.sigmoid(people["g_" + g][i])) for g in tcols}})

    def who(i):
        sx = "woman" if people["sex"][i] == 0 else "man" if people["sex"][i] == 1 else "person"
        return f"{sx} {int(people['id'][i])}, born in year {people['birth'][i]:.0f}"
    return {"year": y, "n": n, "seed": int(s["breed_seed"]), "random": picked, "draw": int(draw or 0),
            "mother": {"id": int(people["id"][im]), "say": who(im)}, "father": {"id": int(people["id"][iff]), "say": who(iff)},
            "strips": strips, "median": dict(zip(tcols, med.tolist())), "lookalikes": look,
            "note": f"{n_(n)} children drawn by the model's own inheritance (each gene copied from one parent, a mutation "
                    f"now and then), always with the seed {s['breed_seed']}: the same parents give the same children. "
                    f"Traits and δ, α are shown as σ(gene) between 0 and 1; tastes and pickiness as the gene itself. "
                    f"Coral mark: the mother; sky mark: the father; ticks: the children's 10th, 50th and 90th percentiles."}


# ---------------------------------------------------------------- M10: the rooms P2, P7, P8 (APP.md 9.9)
GENES16 = ["I", "D", "A", "W", "P", "C", "G", "d_child", "altruism",
           "b_age", "b_gap", "b_wealth", "b_wage", "b_happy", "b_similar", "theta"]   # the character traits first
HALVES = ("all", "early", "late")
OLDER = "This run's digest is older than the app: compute it again."


def need_v6(run_dir) -> None:
    if _digest().version(run_dir) < 6:
        raise LookupError(OLDER)


def run_end(run_dir) -> float:
    """The run's last day in years (evolution.generations reads it from daily.parquet)."""
    import json
    from pathlib import Path
    import pyarrow.parquet as pq
    daily = Path(run_dir) / "daily.parquet"
    if daily.exists():
        y = pq.read_table(daily, columns=["year"]).column("year").to_numpy()
        return float(y[-1])
    meta = json.loads((Path(run_dir) / "meta.json").read_text(encoding="utf-8"))
    return float(meta.get("years") or 0) - 1 / 365


def complete_cohorts(run_dir, settings: dict, people: dict | None = None):
    """(people, the complete cohorts of MODEL C1.1, ω and the people's index) from digest/people.parquet."""
    import landscape as LS  # analysis/landscape.py
    s = settings["digest"]
    people = people if people is not None else _digest().read_part(run_dir, "people")
    groups = LS.cohorts(people["birth"], people["adult"], people["w"], float(s["gen_years"]), int(s["min_cohort"]),
                        run_end(run_dir), float(s["complete_years"]))
    om, idx = LS.relative_fitness(people["w"], groups)
    return people, groups, om, idx


def landscape(run_dir, settings: dict, trait: str = "theta", trait2: str | None = None, half: str = "all") -> dict:
    """P2 (ANALYSIS.md): relative fitness against a trait, its β and γ, and the map of two traits."""
    import landscape as LS
    need_v6(run_dir)
    if trait not in GENES16 or (trait2 and trait2 not in GENES16):
        raise KeyError(trait2 if trait in GENES16 else trait)
    if half not in HALVES:
        raise ValueError(half)
    people, groups, _, _ = complete_cohorts(run_dir, settings)
    if "g_" + trait not in people:
        raise LookupError(f"This run has no gene {gene_name(trait)}.")
    k = len(groups)
    groups = groups[: k // 2] if half == "early" else groups[k // 2:] if half == "late" else groups
    om, idx = LS.relative_fitness(people["w"], groups)
    T = LS.trait_values(people, trait)
    L = settings["landscape"]
    q = LS.quadratic([(np.asarray(people["w"], float)[c["idx"]], T[c["idx"]]) for c in groups])
    flag = float(settings["digest"]["z_flag"])
    if q["gamma"] is None:
        say = "No complete generation could be fitted."
    else:
        bend = ("a best inside value (γ below 0 by at least " f"{flag:g} se)" if q["gamma"] < -flag * q["se_gamma"]
                else "a worst inside value (γ above 0 by at least " f"{flag:g} se)" if q["gamma"] > flag * q["se_gamma"]
                else "no clear bend")
        say = (f"One sd more of {gene_name(trait)} gives {q['beta']:+.3f} ± {q['se_beta']:.3f} children who reach 18, "
               f"relative to the cohort's mean; the curve has {bend}: γ = {q['gamma']:+.3f} ± {q['se_gamma']:.3f}.")
    out = {"trait": trait, "name": cap(gene_name(trait)), "half": half, "bins": LS.curve(T[idx], om, int(L["bins"])),
           "beta": q["beta"], "gamma": q["gamma"], "se_beta": q["se_beta"], "se_gamma": q["se_gamma"], "say": say,
           "cohorts": [{"from": float(c["from"]), "to": float(c["to"]), "n": int(c["idx"].size),
                        "wbar": float(np.asarray(people["w"], float)[c["idx"]].mean())} for c in groups],
           "genes": [{"id": g, "name": cap(gene_name(g)), "short": short_name(g)} for g in GENES16 if "g_" + g in people],
           "note": (f"{n_(om.size)} people of {len(groups)} complete generations of {settings['digest']['gen_years']} years "
                    f"(their children had time to reach 18). Relative fitness = children who reached 18 divided by the "
                    f"mean of the person's own generation, so 1 is average; a flat line at 1 means no selection. "
                    f"Each dot is a bin of equal count with ± 1.96 se. "
                    + ("The trait is σ(gene), between 0 and 1." if trait in LS.SIGMOID else "The trait is the gene itself."))}
    if trait2:
        out["map"] = LS.map2(T[idx], LS.trait_values(people, trait2)[idx], om, int(L["map_bins"]), int(L["min_cell"]))
        out["map"] |= {"x": trait, "y": trait2}
        out["note"] += (f" The map: {L['map_bins']} bins of equal count on each trait; a cell is the mean relative fitness "
                        f"of its people, its colour (ω̄ − 1)/se; cells with fewer than {L['min_cell']} people are blank.")
    return out


def customs_room(run_dir, settings: dict) -> dict:
    """P7: every custom of digest/customs.parquet, its windows and trend, strongest |z| first."""
    from customs import CUSTOMS  # analysis/customs.py
    need_v6(run_dir)
    t = _digest().read_part(run_dir, "customs")
    flag = float(settings["digest"]["z_flag"])
    out = []
    for cid, (title, unit, topic, units, what) in CUSTOMS.items():
        m = t["custom"] == cid
        tr = m & (t["k"] == -1)
        if not tr.any():
            continue
        w = m & (t["k"] >= 0)
        slope, se, z = (float(t[c][tr][0]) for c in ("slope", "se_slope", "z"))
        fin = np.isfinite(z)
        say = (f"{'Rises' if slope > 0 else 'Falls'} by {abs(slope):.3g} {unit} per generation (z = {z:+.1f}): "
               + ("a change over generations." if abs(z) >= flag else f"no clearer than luck (|z| < {flag:g}).")) if fin else \
            "Fewer than two windows with enough people: no trend."
        out.append({"id": cid, "title": title, "unit": unit, "topic": topic, "units": units, "what": what,
                    "windows": [{"from": float(a), "to": float(b), "n": int(n), "value": float(v),
                                 "se": float(e) if np.isfinite(e) else None}
                                for a, b, n, v, e in zip(t["from"][w], t["to"][w], t["n"][w], t["value"][w], t["se"][w])],
                    "slope": slope if np.isfinite(slope) else None, "se": se if np.isfinite(se) else None,
                    "z": z if fin else None, "say": say})
    out.sort(key=lambda c: -abs(c["z"] or 0))
    s = settings["digest"]
    return {"customs": out,
            "note": (f"Windows of {s['gen_years']} years of the event's year; one value per unit (a couple, a mother, a "
                     f"child leaving home, an heir) in each window, windows with fewer than {s['min_cohort']} units "
                     f"left out; error bars ± 1.96 se. The line is a weighted least-squares trend over the windows "
                     f"(weights 1/se²), in generations of {s['gen_years']} years; |z| ≥ {flag:g} counts as a change. "
                     f"Birth spacing and the mother's first-birth age drop the windows ending in the last "
                     f"{settings['customs']['fertile_years']} years (mothers still fertile).")}


_gen_cache: dict = {}


def generation_map(run_dir) -> dict[int, int]:
    """person id -> generation (0 founder, else 1 + the older parent's), from the yearly logs and births."""
    from pathlib import Path
    import pyarrow.parquet as pq
    from customs import generations
    path = Path(run_dir) / "yearly.parquet"
    if not path.exists():
        raise FileNotFoundError(path)
    key = (str(run_dir), path.stat().st_mtime)
    if key in _gen_cache:
        return _gen_cache[key]
    t = pq.read_table(path, columns=["id", "mother", "father"])
    ids, mo, fa = (t.column(c).to_numpy() for c in ("id", "mother", "father"))
    _, first = np.unique(ids, return_index=True)
    par = {int(i): (int(m), int(f)) for i, m, f in zip(ids[first], mo[first], fa[first])}
    ev = Path(run_dir) / "events.parquet"
    if ev.exists():
        e = pq.read_table(ev, columns=["type", "person", "other", "value"]).to_pydict()
        for typ, p, m, f in zip(e["type"], e["person"], e["other"], e["value"]):
            if typ == "birth":
                par[int(p)] = (int(m), int(f))
    keys = list(par)
    g = generations(keys, [par[k][0] for k in keys], [par[k][1] for k in keys])
    out = dict(zip(keys, g.tolist()))
    _gen_cache.clear()
    _gen_cache[key] = out
    return out


def by_generation(run_dir, settings: dict, column: str) -> dict:
    """P7's "By generation" board: per generation, the mean of its people's lifetime adult mean of a column."""
    from pathlib import Path
    import pyarrow.parquet as pq
    from customs import by_generation as bg
    if column not in N.COLUMNS:
        raise KeyError(column)
    path = Path(run_dir) / "yearly.parquet"
    if not path.exists():
        raise FileNotFoundError(path)
    if column not in pq.read_schema(path).names:
        raise LookupError(f"This run did not log {N.COLUMNS[column][0].lower()}.")
    gen = generation_map(run_dir)
    t = pq.read_table(path, columns=["id", "age", column])
    ids, age, v = (t.column(c).to_numpy() for c in ("id", "age", column))
    adult = age >= float(settings["summary"]["adult_age"])
    rows = bg(ids[adult], np.asarray(v, float)[adult], gen, int(settings["digest"]["min_cohort"]))
    title, unit, _ = N.COLUMNS[column]
    return {"column": column, "title": title, "unit": unit, "rows": rows,
            "note": (f"Generation 0 = the founders; a child is one generation more than the older of its parents. "
                     f"Each person counts once: the mean of {title.lower()} over the years he or she was an adult "
                     f"(from {settings['summary']['adult_age']}); per generation the mean of those, ± 1.96 se; generations "
                     f"with fewer than {settings['digest']['min_cohort']} people are left out.")}


OUTCOMES = {"wealth": ("wealth rank", "mean within-year wealth rank over the adult years (0 poorest, 1 richest)"),
            "happiness": ("happiness", "mean happiness H over the adult years"),
            "fitness": ("relative fitness", "children who reached 18 over the mean of the person's generation "
                                            "(complete generations only)")}


def personality(run_dir, settings: dict, outcome: str = "wealth", x: str | None = None, y: str | None = None) -> dict:
    """P8 (ANALYSIS.md): the seven traits by third of an outcome, and the map of two chosen traits."""
    import landscape as LS
    need_v6(run_dir)
    if outcome not in OUTCOMES:
        raise ValueError(outcome)
    for t in (x, y):
        if t and t not in TRAITS:
            raise KeyError(t)
    people = _digest().read_part(run_dir, "people")
    if outcome == "fitness":
        _, _, om, idx = complete_cohorts(run_dir, settings, people)
        value = om
    else:
        col = "wealth" if outcome == "wealth" else "H"
        v = np.asarray(people[col], float)
        idx = np.flatnonzero(np.isfinite(v) & np.asarray(people["adult"], bool))
        value = v[idx]
    P = settings["personality"]
    traits = [t for t in TRAITS if "g_" + t in people]
    rows = []
    for t in traits:
        r = LS.thirds(LS.trait_values(people, t)[idx], value, tuple(P["thirds"]))
        rows.append({"id": t, "trait": t, "name": cap(gene_name(t))} | r)
    rows.sort(key=lambda r: -abs(r["gap"] or 0))
    x = x or (rows[0]["trait"] if rows else None)
    y = y or next((r["trait"] for r in rows if r["trait"] != x), None)
    out = {"outcome": outcome, "label": OUTCOMES[outcome][0], "thirds": rows, "n": int(len(value))}
    if x and y and len(value):
        mean = float(np.mean(value))
        m = LS.map2(LS.trait_values(people, x)[idx], LS.trait_values(people, y)[idx], value, int(P["bins"]),
                    int(P["min_cell"]), centre=mean, minus=True)
        out["map"] = {"x": x, "y": y, "mean": mean} | m
    lo, hi = P["thirds"]
    out["note"] = (f"{n_(len(value))} people; outcome: {OUTCOMES[outcome][1]}. Low, middle and high third of a trait: "
                   f"below {lo}, between, from {hi}; the gap is high minus low with its se and z. The map: "
                   f"{P['bins']} bins of equal count on each trait; a cell is its people's mean minus everyone's mean, "
                   f"coral above the mean and sky below, the stronger the colour the further from luck "
                   f"((cell − mean)/se); cells with fewer than {P['min_cell']} people are blank.")
    return out
