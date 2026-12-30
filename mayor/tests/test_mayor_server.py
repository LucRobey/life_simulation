"""The Mayor's server: its own pages, The Keeper's island, its own API and nothing else."""
import json
import threading
import urllib.error
import urllib.request

import pytest

from keeper import __main__ as keeper
from mayor import __main__ as app


@pytest.fixture
def ask(tmp_path, monkeypatch):
    monkeypatch.setattr(app.Handler, "saves", keeper.Saves(tmp_path / "saves"))
    server = keeper.Server(("127.0.0.1", 0), app.Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    def ask(path, body=None):
        req = urllib.request.Request(f"http://127.0.0.1:{server.server_port}{path}", None if body is None else json.dumps(body).encode())
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()
    yield ask
    server.shutdown()
    server.server_close()


def test_pages(ask):
    for path in ("/", "/mayor.js", "/mayor.css", "/isle/isle.js", "/isle/engine.js", "/isle/saves.js", "/kit/lib/toy.js", "/kit/theme/tokens.css"):
        assert ask(path)[0] == 200, path
    assert b"The Mayor" in ask("/")[1]
    assert ask("/isle/../game.py")[0] == 404 and ask("/isle/../../CLAUDE.md")[0] == 404


def test_only_its_own_game_answers(ask):
    assert ask("/api/keeper/missions", {})[0] == 404 and ask("/api/mayor/nothing", {"id": "x"})[0] == 500
    assert json.loads(ask("/api/mayor/resume", {"id": "x"})[1]) is None


def test_saved_games_are_its_own(ask, tmp_path):
    assert ask("/saves/put", {"key": "a1", "at": 1, "seed": 5, "budgets": [], "hist": []})[0] == 200
    assert (tmp_path / "saves" / "a1.json").exists() and not (keeper.HERE / "saves" / "a1.json").exists()
