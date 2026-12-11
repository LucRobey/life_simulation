"""The sea of worlds (app/static/lib/sea.js): no sign covers another sign, another islet or the shore, whatever the
number of worlds. The module is pure JavaScript, run by node (or the node of playwright; skipped without both)."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

SEA = Path(__file__).resolve().parents[1] / "app" / "static" / "lib" / "sea.js"


def _node():
    """node, or the one that comes with playwright."""
    if shutil.which("node"):
        return shutil.which("node")
    try:
        import playwright
    except ImportError:
        return None
    return next((str(p) for p in (Path(playwright.__file__).parent / "driver").glob("node*") if p.suffix in ("", ".exe")), None)


NODE = _node()
pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")

JS = """
import * as sea from %s;
const { groups, long, first, labels } = JSON.parse(process.argv[2]);
let k = 0; const experiments = groups.map(n => ({ worlds: Array.from({ length: n }, () => 'w' + k++) }));
const worlds = experiments.flatMap(e => e.worlds).map(id => ({ id }));
const places = sea.islets(worlds, experiments), width = (s, size) => 0.47 * size * s.length;
const keep = [{ x: 18, y: 145, w: 24, h: 24 }, { x: 276, y: 147, w: 16, h: 24 }];
const ids = worlds.map(w => w.id), order = first ? [first, ...ids.filter(i => i !== first)] : ids;
const items = order.map(id => ({ id, always: id === first, lines: [labels ? labels[ids.indexOf(id)] : long ? 'dice = 1 · luck = personal' : 'alpha = 0.25', '3 seeds · Gini 0.37 ± 0.004'] }));
console.log(JSON.stringify({ places, keep, signs: sea.signs(places, items, width, keep), rows: sea.rowsOf(worlds, experiments) }));
"""


@pytest.fixture(scope="module")
def sea(tmp_path_factory):
    f = tmp_path_factory.mktemp("sea") / "t.mjs"
    lib = f.parent / "sea.mjs"
    lib.write_text(SEA.read_text(encoding="utf-8"), encoding="utf-8")
    f.write_text(JS % json.dumps("./sea.mjs"), encoding="utf-8")

    def ask(groups, long=False, first=None, labels=None):
        r = subprocess.run([NODE, str(f), json.dumps({"groups": groups, "long": long, "first": first, "labels": labels})],
                           capture_output=True, text=True, encoding="utf-8")
        assert r.returncode == 0, r.stderr
        return json.loads(r.stdout)
    return ask


def hit(a, b):
    return a["x"] < b["x"] + b["w"] and b["x"] < a["x"] + a["w"] and a["y"] < b["y"] + b["h"] and b["y"] < a["y"] + a["h"]


def island(p):
    return {"x": p["x"] - 0.8 * p["r"], "y": p["y"] - 0.4 * p["r"], "w": 1.6 * p["r"], "h": 0.8 * p["r"]}


CROWDS = [[1], [3], [5], [5, 1, 1, 1], [5, 5], [5, 5, 4], [6, 5, 4, 3], [12], [9, 9, 2], [1] * 14]


@pytest.mark.parametrize("groups", CROWDS)
@pytest.mark.parametrize("long", [False, True])
def test_nothing_is_covered(sea, groups, long):
    d = sea(groups, long)
    signs, places = d["signs"], d["places"]
    ids = list(signs)
    for i, a in enumerate(ids):
        assert not any(hit(signs[a], signs[b]) for b in ids[i + 1:])
        assert not any(hit(signs[a], k) for k in d["keep"])
        assert not any(hit(signs[a], island(p)) for q, p in places.items() if q != a)
        assert 0 <= signs[a]["x"] and signs[a]["x"] + signs[a]["w"] <= 320 and signs[a]["y"] + signs[a]["h"] <= 200
    for p in places.values():
        assert 20 <= p["x"] <= 300 and 30 <= p["y"] <= 125
        assert p["x"] - p["r"] >= 94 or p["y"] - 0.6 * p["r"] >= 66          # never under the caption
    boxes = [island(p) for p in places.values()]
    assert not any(hit(a, b) for i, a in enumerate(boxes) for b in boxes[i + 1:])


def test_todays_sea_shows_every_sign_in_full(sea):
    """Eight worlds: the five of alpha, and three of personal luck (2026-12-11)."""
    d = sea([5, 1, 1, 1], labels=["default", "alpha = 0.25", "alpha = 0.5", "alpha = 0.75", "alpha = 1",
                               "dice = 1 · luck = personal", "luck = personal", "luck = personal · alpha = 0.5"])
    assert len(d["signs"]) == 8 and all(len(s["lines"]) == 2 for s in d["signs"].values())
    assert [len(r) for r in d["rows"]] == [3, 5]


def test_an_experiment_stays_together_in_order(sea):
    d = sea([2, 5, 1])
    assert ["w2", "w3", "w4", "w5", "w6"] in d["rows"]
    xs = [d["places"][f"w{i}"]["x"] for i in range(2, 7)]
    assert xs == sorted(xs) and len({d["places"][f"w{i}"]["r"] for i in range(8)}) == 1


def test_the_islet_under_the_hand_gets_its_sign(sea):
    d = sea([6, 5, 4, 3])
    hidden = next((i for i in d["places"] if i not in d["signs"]), "w0")
    assert hidden in sea([6, 5, 4, 3], first=hidden)["signs"]
