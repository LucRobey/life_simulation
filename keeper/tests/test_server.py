"""The app around the game: pages, the kit, saved games as files, no writing from another web site."""
import json
import threading
import urllib.error
import urllib.request

import pytest

from keeper import __main__ as app


@pytest.fixture
def ask(tmp_path, monkeypatch):
    monkeypatch.setattr(app.Handler, "saves", app.Saves(tmp_path / "saves"))
    server = app.Server(("127.0.0.1", 0), app.Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    def ask(path, body=None, **headers):
        req = urllib.request.Request(f"http://127.0.0.1:{server.server_port}{path}", None if body is None else json.dumps(body).encode(), headers)
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()
    yield ask
    server.shutdown()
    server.server_close()


def test_pages_and_kit(ask):
    for path in ("/", "/keeper.js", "/saves.js", "/engine.js", "/isle.js", "/kit/lib/toy.js", "/kit/theme/tokens.css"):
        assert ask(path)[0] == 200, path
    assert ask("/kit/../../CLAUDE.md")[0] == 404 and ask("/../game.py")[0] == 404


def test_a_game_is_kept_changed_and_removed(ask, tmp_path):
    assert json.loads(ask("/saves")[1]) == []
    for key, at in (("a1", 1), ("b2", 2), ("a1", 3)):
        assert ask("/saves/put", {"key": key, "at": at, "seed": 5, "moves": []})[0] == 200
    (tmp_path / "saves" / "broken.json").write_text("{")
    assert [(s["key"], s["at"]) for s in json.loads(ask("/saves")[1])] == [("a1", 3), ("b2", 2)]
    assert ask("/saves/drop", {"key": "a1"})[0] == 200
    assert [s["key"] for s in json.loads(ask("/saves")[1])] == ["b2"]
    assert (tmp_path / "saves" / "broken.json").exists()


def test_a_save_cannot_leave_its_folder(ask, tmp_path):
    for key in ("../x", "A", "", "a/b"):
        assert ask("/saves/put", {"key": key, "at": 1})[0] == 500
    assert not list(tmp_path.glob("*.json"))


def test_another_web_site_cannot_write(ask):
    assert ask("/saves/put", {"key": "a", "at": 1}, Origin="https://example.com")[0] == 403
    assert json.loads(ask("/saves")[1]) == []


def test_the_game_answers(ask):
    assert json.loads(ask("/api/keeper/missions", {})[1])["seasons"] == 8
    assert ask("/api/keeper/nothing", {"id": "x"})[0] == 500 and ask("/api/life/new", {})[0] == 404
