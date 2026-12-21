"""M0: the server answers /api/catalog, guards run ids and serves static files (docs/APP.md 5)."""
import json
import socket
import threading
import urllib.error
import urllib.request

import pytest

from app_fixtures import tiny_run
from app.server import App, serve


@pytest.fixture
def server(tmp_path):
    runs = tmp_path / "runs"
    tiny_run(runs / "a_s1")
    static = tmp_path / "static"
    static.mkdir()
    (static / "index.html").write_text("<!DOCTYPE html><title>t</title>", encoding="utf-8")
    (tmp_path / "secret.txt").write_text("no", encoding="utf-8")
    app = App(runs, static_dir=static, version="v-test")
    app.quiet = True
    httpd = serve(app, 0)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}", runs
    httpd.shutdown()
    httpd.server_close()


def call(url, method="GET"):
    req = urllib.request.Request(url, method=method, data=b"" if method == "POST" else None)
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, r.headers["Content-Type"], r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers["Content-Type"], e.read()


def test_catalog(server):
    base, _ = server
    status, ctype, body = call(base + "/api/catalog")
    assert status == 200 and ctype == "application/json"
    cat = json.loads(body)
    assert list(cat["runs"]) == ["a_s1"] and cat["version"] == "v-test"


def test_summarise_and_digest(server):
    base, runs = server
    status, _, body = call(base + "/api/runs/a_s1/summarise", "POST")
    assert status == 200 and json.loads(body)["seed"] == 1
    assert (runs / "a_s1" / "summary.json").exists()
    status, _, body = call(base + "/api/runs/a_s1/digest", "POST")
    assert status == 200 and json.loads(body)["groups"][0] == "all"
    assert json.loads(call(base + "/api/catalog")[2])["runs"]["a_s1"]["summary_missing"] is False


@pytest.mark.parametrize("bad", ["nope", "..", "..%2Fa_s1", "a_s1%2F..%2F..", "%2E%2E"])
def test_bad_run_ids_are_refused(server, bad):
    base, _ = server
    status, _, body = call(f"{base}/api/runs/{bad}/summarise", "POST")
    assert status == 404 and "error" in json.loads(body)


def test_static_and_traversal(server):
    base, _ = server
    status, ctype, _ = call(base + "/")
    assert status == 200 and ctype.startswith("text/html")
    for path in ("/../secret.txt", "/%2E%2E/secret.txt", "/..%5Csecret.txt", "/missing.js"):
        assert call(base + path)[0] == 404
    assert call(base + "/api/catalog", "POST")[0] == 404


def test_a_whole_page_of_connections_waits_its_turn(tmp_path):
    """The shell asks for about 30 files at once. On a busy machine the server gets to them late: none may be refused
    meanwhile (the standard queue of 5 refused some, and the page stayed blank)."""
    httpd = serve(App(tmp_path, version="v-test"), 0)          # bound and listening, but not serving yet
    socks = []
    try:
        for _ in range(40):
            socks.append(socket.create_connection(httpd.server_address, timeout=10))
    finally:
        for s in socks:
            s.close()
        httpd.server_close()
    assert len(socks) == 40
