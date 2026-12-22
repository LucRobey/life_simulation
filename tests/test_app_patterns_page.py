"""M21: the pattern search walked in a real browser: measuring, guess, cards, the switch, Test it (docs/APP.md 9.14).
Skipped without playwright and its chromium."""
import threading

import pytest

from app.server import App, serve
from test_app_patterns import made_up
from app_fixtures import tiny_run

sync_api = pytest.importorskip("playwright.sync_api")


@pytest.fixture(scope="module")
def base(tmp_path_factory):
    import digest
    from lifesim.sim import VERSION
    runs = tmp_path_factory.mktemp("runs")
    for s in (1, 2, 3):
        folder = tiny_run(runs / f"w_s{s}", seed=s, years=120, version=VERSION)
        if s == 1:
            digest.write(folder)                                              # the island needs a digest, the room only the lives
        made_up(folder, s, version=VERSION)
    tiny_run(runs / "short", years=6, set={"malthus.eta": 0.5}, version=VERSION)
    digest.write(runs / "short")
    app = App(runs)
    app.quiet = True
    httpd = serve(app, 0)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()
    httpd.server_close()


@pytest.mark.parametrize("width", [1400, 1000])
def test_from_a_guess_to_an_experiment(base, width):
    with sync_api.sync_playwright() as p:
        try:
            browser = p.chromium.launch()
        except Exception as e:  # noqa: BLE001
            pytest.skip(f"chromium is not installed for playwright: {e}")
        page, errors = browser.new_page(viewport={"width": width, "height": 800}), []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(base + "/#/findings?run=w_s1&subject=money&open=subject:money")
        page.get_by_role("button", name="What emerged?").click(timeout=60_000)
        room = page.locator("#room")
        room.get_by_text("Guess first").wait_for(timeout=60_000)
        assert "end up richer" not in room.inner_text()                       # no answer before a guess
        for row in room.locator(".evidence").all():
            row.get_by_role("button", name="Rise together").click()
        room.get_by_role("button", name="See what emerged").click()
        room.get_by_text("Links no rule decides").wait_for()
        room.locator(".row.under", has_text="People who work harder end up richer.").click()
        before = room.get_by_text("r in each world").inner_text()
        room.get_by_role("checkbox").check()
        page.wait_for_function("t => ![...document.querySelectorAll('#room p')].some(p => p.innerText === t)", arg=before)
        assert "patterns:money" in page.evaluate("decodeURIComponent(location.hash)")
        assert page.evaluate("document.querySelector('#wrap').scrollLeft") == 0
        room.get_by_role("button", name="Test it").click()
        room.get_by_text("The one number to watch").wait_for()
        page.goto(base + "/#/findings?run=short&open=patterns:all")
        room.get_by_text("More worlds are needed").wait_for()
        room.get_by_role("button", name="Build three").click()
        page.get_by_text("What will be built").wait_for()
        assert page.locator(".form input").nth(0).input_value() == "100" and page.locator(".form input").nth(2).input_value() == "1, 2, 3"
        assert "malthus.eta = 0.5" in page.locator("#sheet").inner_text()
        assert errors == []
        browser.close()
