"""The shell's routing (app/static/app.js): an address that changes while the chapter list is still loading must not
throw, and must still be the one shown. Driven in a real browser (skipped without playwright and its chromium)."""
import threading

import pytest

from app_fixtures import tiny_run
from app.server import App, serve

sync_api = pytest.importorskip("playwright.sync_api")


@pytest.fixture
def base(tmp_path):
    tiny_run(tmp_path / "runs" / "a_s1")
    app = App(tmp_path / "runs", version="v-test")
    app.quiet = True
    httpd = serve(app, 0)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()
    httpd.server_close()


@pytest.fixture
def page():
    with sync_api.sync_playwright() as p:
        try:
            browser = p.chromium.launch()
        except Exception as e:  # noqa: BLE001
            pytest.skip(f"chromium is not installed for playwright: {e}")
        yield browser.new_page(viewport={"width": 1000, "height": 700})
        browser.close()


def shown(page) -> str:
    page.wait_for_function("document.querySelector('#captitle') && document.querySelector('#captitle').textContent.trim().length > 0",
                           timeout=60_000)
    return page.inner_text("#captitle").strip()


def test_an_address_that_changes_before_the_chapters_have_loaded(base, page):
    errors, held = [], []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.route("**/api/chapters*", lambda route: held.append(route))      # the chapter list is kept waiting
    with page.expect_request("**/api/chapters*", timeout=60_000):        # the shell asks for its chapters when it starts
        page.goto(base + "/", wait_until="domcontentloaded")
    # a deep link arrives meanwhile; wait until the shell's own listener has run on it
    page.evaluate("new Promise(done => { addEventListener('hashchange', () => setTimeout(done, 0), { once: true });"
                  " location.hash = '#/rules'; })")
    assert held and page.inner_text("#captitle").strip() == ""            # the chapters are still waiting: nothing is shown yet
    for route in held:
        route.continue_()
    assert shown(page) == "The rules"                                     # the address asked for is the one shown
    assert errors == []


def test_a_deep_link_opens_its_chapter(base, page):
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(base + "/#/rules", wait_until="networkidle")
    assert shown(page) == "The rules" and errors == []
