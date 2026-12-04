"""M5: the digest's genes per generation and winners by criterion (MODEL.md C1.1, C5.5), checked
against numbers recomputed by hand from a small family whose genomes are known."""
import numpy as np
import pytest

from app_fixtures import family_run  # noqa: I001 (puts analysis/ and src/ on the path first)
import digest
import selection as S
from load import Run
from lifesim.genetics import sigmoid
from settings import app_settings

L, MIN = 30.0, 5


@pytest.fixture(scope="module")
def fam(tmp_path_factory):
    path, truth = family_run(tmp_path_factory.mktemp("runs") / "fam_s3")
    s = dict(app_settings()["digest"], gen_years=L, min_cohort=MIN)
    return path, truth, S.compute(Run(path), s, burn=0.0)


def hand_generations(truth):
    """The cohorts of MODEL C1.1 from the truth: (from, parents, w, genomes, children's genomes)."""
    P = truth["people"]
    adult = {i for i, p in P.items() if p["death"] is None or p["death"] > p["birth"] + 18}
    kids = {i: [c for c, q in P.items() if i in (q["mother"], q["father"]) and c in adult] for i in P}
    t = min(p["birth"] for p in P.values())
    out = []
    while t + L <= truth["end"] - 60:
        ids = sorted(i for i, p in P.items() if t <= p["birth"] < t + L and i in adult)
        if len(ids) >= MIN:
            w = np.array([len(kids[i]) for i in ids], float)
            Z = np.array([P[i]["g"] for i in ids])
            ch = [np.array([P[c]["g"] for c in kids[i]]) for i in ids]
            out.append((t, ids, w, Z, ch))
        t += L
    return out


def test_the_family_has_three_generations(fam):
    _, truth, tab = fam
    gens = hand_generations(truth)
    assert len(gens) == 3 and 55 <= len(truth["people"]) <= 80
    g = tab["genes"]
    assert sorted(set(g["gene"])) == sorted(truth["genes"]) and set(g["K"]) == {3}
    assert list(g["n"][g["gene"] == "I"]) == [len(x[1]) for x in gens]


def test_price_split_se_z_and_pooled_z_by_hand(fam):
    _, truth, tab = fam
    g = tab["genes"]
    gens = hand_generations(truth)
    for j, gene in enumerate(truth["genes"]):
        rows = g["gene"] == gene
        S_, se_ = [], []
        for k, (_, ids, w, Z, ch) in enumerate(gens):
            z, wbar, n = Z[:, j], w.mean(), len(ids)
            sel = np.mean((w - wbar) * (z - z.mean())) / wbar
            trans = np.mean([wi * (c[:, j].mean() - zi) if wi else 0.0 for wi, zi, c in zip(w, z, ch)]) / wbar
            dz = sum(c[:, j].sum() for c in ch if len(c)) / w.sum() - z.mean()     # children's mean − parents' mean
            se = np.sqrt(w.var() * z.var() / n) / wbar
            row = {c: g[c][rows][k] for c in ("S", "T", "dz", "se_sel", "z", "mean", "V")}
            assert row["S"] == pytest.approx(sel, abs=1e-12) and row["T"] == pytest.approx(trans, abs=1e-12)
            assert row["dz"] == pytest.approx(dz, abs=1e-12)
            assert abs(row["S"] + row["T"] - row["dz"]) < 1e-12                   # Price: exact
            assert row["se_sel"] == pytest.approx(se, rel=1e-12) and row["z"] == pytest.approx(sel / se, rel=1e-12)
            assert row["mean"] == pytest.approx(z.mean()) and row["V"] == pytest.approx(z.var())
            S_.append(sel)
            se_.append(se)
        assert g["Z"][rows][0] == pytest.approx(sum(S_) / np.sqrt(np.sum(np.square(se_))), rel=1e-12)


def test_the_drift_funnel_by_hand(fam):
    _, truth, tab = fam
    g = tab["genes"]
    gens = hand_generations(truth)
    Ne = [len(ids) * (w.mean() / 2) ** 2 / (w.mean() / 4 + w.var() / 4) for _, ids, w, _, _ in gens]
    for j, gene in enumerate(truth["genes"]):
        rows = g["gene"] == gene
        V = [Z[:, j].var() for *_, Z, _ in gens]
        means = [Z[:, j].mean() for *_, Z, _ in gens]
        sigma = [0.0, np.sqrt(V[0] / Ne[0]), np.sqrt(V[0] / Ne[0] + V[1] / Ne[1])]
        assert list(g["Ne"][rows]) == pytest.approx(Ne, rel=1e-12)
        assert list(g["sigma"][rows]) == pytest.approx(sigma, rel=1e-12)
        assert list(g["D"][rows]) == pytest.approx([m - means[0] for m in means], abs=1e-12)
        assert g["r_drift"][rows][0] == pytest.approx(abs(means[2] - means[0]) / (2 * sigma[2]), rel=1e-12)


def test_joint_gradients_are_least_squares(fam):
    _, truth, tab = fam
    gr = tab["gradients"]
    for k, (_, ids, w, Z, _) in enumerate(gens := hand_generations(truth)):
        X = (Z - Z.mean(axis=0)) / Z.std(axis=0)
        A = np.column_stack([np.ones(len(ids)), X])
        y = w / w.mean()
        coef, *_ = np.linalg.lstsq(A, y, rcond=None)
        res = y - A @ coef
        s2 = res @ res / (len(ids) - X.shape[1] - 1)
        se = np.sqrt(np.diag(s2 * np.linalg.inv(A.T @ A)))[1:]
        rows = gr["gen"] == k
        assert list(gr["gene"][rows]) == list(truth["genes"])
        assert list(gr["beta"][rows]) == pytest.approx(coef[1:], abs=1e-10)
        assert list(gr["se"][rows]) == pytest.approx(se, rel=1e-8)
        assert list(gr["t"][rows]) == pytest.approx(coef[1:] / se, rel=1e-8)
        assert gr["r2"][rows][0] == pytest.approx(1 - res @ res / ((y - y.mean()) ** 2).sum(), rel=1e-10)
    assert len(gens) == 3


def test_people_their_descendants_and_who_counts_for_winners(fam):
    _, truth, tab = fam
    pe = tab["people"]
    P = truth["people"]
    adult = {i for i, p in P.items() if p["death"] is None or p["death"] > p["birth"] + 18}
    for i, w, ad, el, H in zip(pe["id"], pe["w"], pe["adult"], pe["eligible"], pe["H"]):
        assert w == sum(1 for c, q in P.items() if i in (q["mother"], q["father"]) and c in adult)
        assert ad == (i in adult)
        assert el == (i in adult and 0 <= P[i]["birth"] <= truth["end"] - 60)
        if el:   # H = 0.5 + 0.1 tanh(g_I) + 0.001 (year mod 7), averaged over the adult years
            years = [y for y in range(150) if y + 1 - P[i]["birth"] >= 18 and (P[i]["death"] is None or P[i]["death"] > y + 1)]
            assert H == pytest.approx(np.mean([0.5 + 0.1 * np.tanh(P[i]["g"][0]) + 0.001 * (y % 7) for y in years]))
    assert ((pe["wealth"][pe["eligible"]] > 0) & (pe["wealth"][pe["eligible"]] < 1)).all()


def test_winners_shift_overlap_and_spearman_by_hand():
    n = 20
    w = np.arange(n, dtype=float)                       # descendants: 19 and 18 win
    wealth = np.r_[np.arange(n - 2, dtype=float), -1, -2] / 100     # wealth: 17 and 16 win
    H = np.r_[np.zeros(n - 2), 5.0, 1.0] + w / 100       # happiness: 18 and 19 win (the same as descendants)
    gI = np.linspace(-2, 2, n)
    people = {"eligible": np.ones(n, bool), "w": w, "wealth": wealth, "H": H, "g_I": gI}
    t = S.winners_table(people, 0.1, 0, 5)
    get = lambda kind, a, b: t["value"][(t["kind"] == kind) & (t["a"] == a) & (t["b"] == b)][0]  # noqa: E731
    assert set(t["m"]) == {2} and set(t["n"]) == {n}
    assert get("overlap", "descendants", "happiness") == 1.0 and get("overlap", "descendants", "wealth") == 0.0
    assert t["chance"][t["kind"] == "overlap"][0] == pytest.approx(0.1)
    # hypergeometric se of the overlap share under independence: c(1 - c)(n - m) / (m (n - 1)), c = m/n
    assert t["se"][t["kind"] == "overlap"][0] == pytest.approx(np.sqrt(0.1 * 0.9 * 18 / (2 * 19)))
    T = sigmoid(gI)
    assert get("trait", "descendants", "I") == pytest.approx((T[[18, 19]].mean() - T.mean()) / T.std())
    assert get("trait", "wealth", "I") == pytest.approx((T[[16, 17]].mean() - T.mean()) / T.std())
    assert t["se"][t["kind"] == "trait"][0] == pytest.approx(np.sqrt(18 / (2 * 19)))
    rank = lambda x: np.argsort(np.argsort(x))           # noqa: E731  (no ties here)
    assert get("spearman", "descendants", "wealth") == pytest.approx(np.corrcoef(rank(w), rank(wealth))[0, 1])
    assert S.overlap(t, "happiness", "descendants") == 1.0


def test_ties_at_the_cut_are_broken_at_random_and_reproducibly():
    x = np.r_[np.zeros(15), np.ones(5)]                 # 5 tied at the top, 3 places
    a, b = S.top(x, 3, np.random.default_rng(0)), S.top(x, 3, np.random.default_rng(0))
    assert len(a) == 3 and set(a) <= set(range(15, 20)) and list(a) == list(b)
    picks = {tuple(S.top(x, 3, np.random.default_rng(s))) for s in range(20)}
    assert len(picks) > 1


def test_the_digest_writes_the_selection_parts(tmp_path):
    path, _ = family_run(tmp_path / "fam_s3")
    s = app_settings()
    s["digest"] = dict(s["digest"], min_cohort=MIN)
    out = digest.write(path, s)
    assert digest.version(path) >= 4
    for name in digest.SELECTION_PARTS:
        assert (out / f"{name}.parquet").exists()
    g = digest.read_part(path, "genes", [("gene", "=", "d_child")])
    assert len(g["gen"]) == 3 and set(g["gene"]) == {"d_child"}


# ---------------------------------------------------------------- the detectors (insights.json)
import detectors  # noqa: E402
from detectors.cards import CARD_KEYS, VERDICTS  # noqa: E402


def valid(c):
    assert set(c) == set(CARD_KEYS), c
    assert c["verdict"] in VERDICTS and 0 <= c["score"] <= 1 and c["title"] and c["text"] and c["why"]
    assert c["id"].startswith(c["detector"] + ":") and isinstance(c["detector_version"], int)
    assert c["links"] and all("panel" in x for x in c["links"]) and c["lens"] in {"P1", "P3", "P6"}


def test_one_card_per_flagged_gene_and_one_for_the_rest(fam):
    _, truth, tab = fam
    s = app_settings()
    s["digest"] = dict(s["digest"], gen_years=L, min_cohort=MIN, z_flag=1.0)
    cards = detectors.run_all(tab, s)
    for c in cards:
        valid(c)
    Z = {g: tab["genes"]["Z"][tab["genes"]["gene"] == g][0] for g in truth["genes"]}
    flagged = {g for g, z in Z.items() if abs(z) >= 1.0}
    genes = [c for c in cards if c["detector"] == "gene_selection"]
    assert {c["data"]["gene"] for c in genes if "gene" in c["data"]} == flagged
    drift = [c for c in genes if c["id"] == "gene_selection:drift"]
    assert (len(drift) == 1) == (len(flagged) < len(Z))
    if drift:
        assert set(drift[0]["data"]["genes"]) == set(Z) - flagged
    assert [c["score"] for c in cards] == sorted((c["score"] for c in cards), reverse=True)
    w = [c for c in cards if c["detector"] == "winners"]
    assert len(w) == 1 and w[0]["verdict"] in ("supported", "refuted", "undecided")


def test_too_few_generations_is_not_testable(fam):
    _, _, tab = fam
    s = app_settings()
    first = tab["genes"]["gen"] == 0
    short = {k: v[first] for k, v in tab["genes"].items()}
    short["K"] = np.ones(int(first.sum()), int)
    empty = S.winners_table(tab["people"], 0.1, 0, 10_000)
    cards = detectors.run_all(dict(tab, genes=short, winners=empty), s)
    assert {c["verdict"] for c in cards} == {"not testable yet"} and len(cards) == 2
    for c in cards:
        valid(c)


def test_the_winners_verdict_follows_the_overlap():
    import detectors.winners as W
    s = app_settings()
    for n, want_other in ((1000, "supported"), (20, "undecided")):   # 2 winners in 20 cannot tell
        w = np.arange(n, dtype=float)
        base = {"eligible": np.ones(n, bool), "w": w, "wealth": -w, "g_I": np.linspace(-1, 1, n)}
        same = S.winners_table(base | {"H": w}, 0.1, 0, 5)              # the same people win both
        other = S.winners_table(base | {"H": -w}, 0.1, 0, 5)            # never the same
        assert W.detect({"winners": same}, s)[0]["verdict"] == "refuted"          # 2 of 2 in common: z ≈ −4.4
        assert W.detect({"winners": other}, s)[0]["verdict"] == want_other


def test_the_digest_writes_its_insights(tmp_path):
    import json
    path, _ = family_run(tmp_path / "fam_s3")
    s = app_settings()
    s["digest"] = dict(s["digest"], min_cohort=MIN)
    digest.write(path, s)
    cards = digest.read_insights(path)
    assert cards and all(set(c) == set(CARD_KEYS) for c in cards)
    doc = json.loads((path / "digest" / "insights.json").read_text(encoding="utf-8"))
    assert doc["detectors"] == {"gene_selection": 1, "winners": 2, "hypotheses": 1, "customs": 1}


def test_report_has_no_evolution_section():
    """M5 retires the report's evolution figure: the app's Gene fate room shows it now."""
    import report
    import evolution
    assert not hasattr(report, "fig_evolution")
    assert not any("volution" in title for title, _ in report.SECTIONS)
    assert not hasattr(evolution, "plot")
    assert callable(evolution.generations) and callable(evolution.price)


def test_winners_verdict_is_the_z_rule_against_chance():
    """MODEL C5.5: e = chance - overlap, z = e / se; refuted at z <= -z_flag, supported at z >= z_flag."""
    from detectors import winners as W
    settings = {"digest": {"winners_top": 0.1, "z_flag": 3.0, "min_cohort": 50}}

    def table(o):
        kinds = ["overlap", "overlap", "spearman"]
        return {"winners": {"kind": np.array(kinds), "a": np.array(["descendants"] * 3),
                            "b": np.array(["happiness", "wealth", "happiness"]), "value": np.array([o, 0.1, 0.5]),
                            "se": np.array([0.02, 0.02, np.nan]), "chance": np.array([0.1, 0.1, np.nan]),
                            "n": np.array([1000] * 3), "m": np.array([100] * 3)}}
    for o, want in ((0.26, "refuted"), (0.12, "undecided"), (0.02, "supported")):
        c = W.detect(table(o), settings)[0]
        assert c["verdict"] == want and c["data"]["z"] == pytest.approx((0.1 - o) / 0.02)
