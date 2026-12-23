"""The copy without a server (play/build_web.py): what travels is enough to play, pages stay relative, the host's limits hold."""
import base64
import json
import re
import subprocess
import sys
import zlib
from pathlib import Path

import pytest

from play import build_web

PYODIDE = Path("/tmp/py")
GAME = """
import json, sys
sys.path.insert(0, sys.argv[1])
if sys.argv[2] == "browser":                       # what Pyodide does not have
    sys.modules["yaml"] = sys.modules["pyarrow"] = None
from play import life
from keeper import game as keeper
g = life.call("new", {"seed": 22, "me": 14})["game"]
while not life.call("grow", {"game": g})["ready"]:
    pass
a = life.call("go", {"game": g, "tick": 0, "hand": {"effort": 5}})
b = life.call("go", {"game": g, "tick": a["tick"], "hand": {"effort": 5}, "crossroads": True})
k = keeper.call("new", {"seed": 7, "id": "k", "mission": "full"})
print(json.dumps([a, b, k["scene"]], sort_keys=True))
"""


def test_the_packed_python_plays_the_same_game_alone(tmp_path):
    for name, text in build_web.python_files().items():
        path = tmp_path / "game" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    runs = [subprocess.run([sys.executable, "-c", GAME, str(where), how], cwd=tmp_path, capture_output=True, text=True)
            for where, how in ((tmp_path / "game", "browser"), (build_web.ROOT, "native"))]
    assert all(r.returncode == 0 for r in runs), runs[0].stderr + runs[1].stderr
    assert runs[0].stdout == runs[1].stdout and len(runs[0].stdout) > 1000


def test_pack_can_be_undone():
    files = {"a/b.txt": b"hello" * 100, "c.bin": bytes(range(256)), "empty": b""}
    out = json.loads(build_web.pack(files))
    data, at = zlib.decompress(base64.b64decode(out["data"]), -15), 0
    for name, n in out["sizes"].items():
        assert data[at: at + n] == files[name]
        at += n
    assert at == len(data)


def test_pages_use_relative_paths_only():
    static = build_web.HERE / "static"
    for page in static.rglob("*.html"):
        text = page.read_text(encoding="utf-8")
        assert not re.search(r"""(?:src|href)=["'](?:/|https?:)""", text), page
        assert '<script type="module"' in text, page                  # where build_web puts PLAY_WEB


@pytest.mark.skipif(not (PYODIDE / "whl").exists(), reason="no Pyodide in /tmp/py")
def test_build(tmp_path):
    out = tmp_path / "site"
    r = build_web.build(out, PYODIDE)
    assert r["files"] <= build_web.COUNT_MAX and r["bytes"] <= build_web.TOTAL_MAX
    assert {p.suffix for p in out.rglob("*") if p.is_file()} <= {".html", ".css", ".js", ".json", ".ttf", ".txt"}
    for page in out.rglob("index.html"):
        web = json.loads(re.search(r"PLAY_WEB=(\{.*\})</script>", page.read_text(encoding="utf-8"))[1])
        assert {n: (page.parent / web["base"] / n).stat().st_size for n in web["sizes"]} == web["sizes"]
        assert web["film"] is False
    assert not (out / "film").exists()
    build_web.build(out, PYODIDE)                                     # an earlier build is replaced
    (tmp_path / "mine").mkdir()
    (tmp_path / "mine" / "notes.txt").write_text("keep")
    with pytest.raises(SystemExit):
        build_web.build(tmp_path / "mine", PYODIDE)
