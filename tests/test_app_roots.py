"""M8: the family roots and a gene's thread over HTTP (app/panels/roots.py, docs/APP.md 9.3)."""
import json
import threading
import urllib.error
import urllib.request

import pytest

from app_fixtures import family_run
from app.server import App, serve
from settings import app_settings


@pytest.fixture(scope="module")
def server(tmp_path_factory):
    runs = tmp_path_factory.mktemp("runs")
    _, truth = family_run(runs / "fam_s3")
    s = app_settings()
    s["people"] = dict(s["people"], roots_thick=2, roots_children=2)
    app = App(runs, settings=s, version="v-test")
    app.quiet = True
    httpd = serve(app, 0)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}", truth
    httpd.shutdown()
    httpd.server_close()


def get(url):
    try:
        with urllib.request.urlopen(url) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def ancestors(people, i):
    out, stack = set(), [people[i]["mother"], people[i]["father"]]
    while stack:
        p = stack.pop()
        if p >= 0 and p not in out:
            out.add(p)
            stack += [people[p]["mother"], people[p]["father"]]
    return out


def youngest(truth):
    return max(truth["people"], key=lambda i: (truth["people"][i]["birth"], i))


def test_roots_layout(server):
    base, truth = server
    P = truth["people"]
    pid = youngest(truth)
    st, r = get(f"{base}/api/runs/fam_s3/roots/{pid}")
    assert st == 200
    assert r["person"]["id"] == pid and r["person"]["x"] == 0
    m, f = P[pid]["mother"], P[pid]["father"]
    assert (r["person"]["mother"], r["person"]["father"]) == (m, f)
    faces = {x["id"]: x for x in r["faces"]}
    assert faces[m]["slots"] == [[1, 0]] and faces[m]["x"] == -0.5 and faces[f]["x"] == 0.5
    grand = [P[m]["mother"], P[m]["father"], P[f]["mother"], P[f]["father"]]
    assert set(faces) == {m, f, *grand} and len(r["faces"]) <= 6
    assert faces[grand[0]]["x"] == -0.75 and faces[grand[3]]["x"] == 0.75
    assert faces[m]["birth"] == round(P[m]["birth"], 1)
    # bundles: one per great-grandparent, n = 1 + their ancestors, counted from the truth
    want = {}
    for g in grand:
        for b in (P[g]["mother"], P[g]["father"]):
            if b >= 0:
                want[b] = 1 + len(ancestors(P, b))
    assert {b["b"]: b["n"] for b in r["bundles"]} == want
    assert all(-1 < b["x"] < 1 for b in r["bundles"])
    # every root starts at a drawn child and ends at a drawn parent, deeper (older) than the child
    drawn = {pid, *faces, *(b["b"] for b in r["bundles"])}
    for ln in r["links"]:
        assert ln["child"] in drawn and ln["parent"] in drawn and ln["y1"] < ln["y0"]
    # soil lines inside the drawn depth, every soil_years
    assert r["soil"] == sorted(r["soil"], reverse=True)
    assert all(r["depth"]["bottom"] <= y <= r["depth"]["top"] and y % r["soil_years"] == 0 for y in r["soil"])
    assert r["founders"]["of"] == 20 and 1 <= r["founders"]["n"] <= 20 and len(r["founders"]["top"]) <= 5
    assert r["genes"] == [] or r["genes"][0]["id"] in "IDAWPCG"


def test_children_fold(server):
    base, truth = server
    P = truth["people"]
    kids = {}
    for c in P.values():
        for p in (c["mother"], c["father"]):
            if p >= 0:
                kids.setdefault(p, []).append(c["id"])
    pid = max(kids, key=lambda p: (len(kids[p]), -p))
    st, r = get(f"{base}/api/runs/fam_s3/roots/{pid}")
    assert st == 200 and len(r["children"]) == min(2, len(kids[pid]))
    assert r["more"] == max(0, len(kids[pid]) - 2)
    assert {c["id"] for c in r["children"]} <= set(kids[pid])


def test_founder_has_no_roots(server):
    base, _ = server
    st, r = get(f"{base}/api/runs/fam_s3/roots/3")
    assert st == 200 and r["person"]["founder"] and r["faces"] == [] and r["bundles"] == []
    assert r["founders"]["n"] == 1 and r["founders"]["top"][0]["share"] == 1


def test_thread(server):
    base, truth = server
    P, genes = truth["people"], list(truth["genes"])
    pid = youngest(truth)
    st, t = get(f"{base}/api/runs/fam_s3/thread/{pid}?gene=I")
    assert st == 200 and t["gene"] == "I" and t["end"] == "founder"
    k = genes.index("I")
    cur = pid
    for s in t["steps"]:
        side = s["from"]
        par = P[cur][side]
        assert s["id"] == par
        assert s["knot"] == (P[cur]["g"][k] != P[par]["g"][k])
        cur = par
    assert P[cur]["mother"] < 0                       # a founder
    assert -1 < t["steps"][0]["x"] < 1 if t["steps"] else True


@pytest.mark.parametrize("path, code", [("roots/999999", 404), ("roots/abc", 400), ("thread/5?gene=Z", 404),
                                        ("thread/5", 400)])
def test_errors(server, path, code):
    base, _ = server
    st, body = get(f"{base}/api/runs/fam_s3/{path}")
    assert st == code and "error" in body


def test_unknown_run(server):
    base, _ = server
    assert get(f"{base}/api/runs/nope/roots/1")[0] == 404
