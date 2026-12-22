"""M20: the experiment room walked in a real browser, from a lesson to the answer, with a real queue and tiny worlds
(docs/APP.md 9.13). Skipped without playwright and its chromium."""
import json
import threading

import pytest

from app_fixtures import tiny_run
from app.server import App, serve
from settings import app_settings

sync_api = pytest.importorskip("playwright.sync_api")


@pytest.fixture(scope="module")
def base(tmp_path_factory):
    import digest
    from lifesim.sim import VERSION
    runs = tmp_path_factory.mktemp("runs")
    tiny_run(runs / "a_s1", years=6, version=VERSION)
    digest.write(runs / "a_s1")
    s = json.loads(json.dumps(app_settings()))
    s["experiment"].update(years=2, n0=30, pairs=3)
    app = App(runs, settings=s)
    app.quiet = True
    httpd = serve(app, 0)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    app.jobs.shutdown()
    httpd.shutdown()
    httpd.server_close()


@pytest.mark.parametrize("width", [1400, 1000])
def test_from_a_lesson_to_an_answer(base, width):
    with sync_api.sync_playwright() as p:
        try:
            browser = p.chromium.launch()
        except Exception as e:  # noqa: BLE001
            pytest.skip(f"chromium is not installed for playwright: {e}")
        page, errors = browser.new_page(viewport={"width": width, "height": 800}), []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(base + "/#/rules?run=a_s1&subject=food&open=lesson:food:5")
        room = page.locator("#room")
        room.get_by_role("button", name="Change this rule").click(timeout=60_000)
        room.get_by_text("The one number to watch").wait_for()
        assert "fed twice as many people" in room.inner_text()
        run = room.get_by_role("button", name="Run", exact=True)
        page.wait_for_function("/to make|already there/.test(document.querySelector('#room').innerText)")
        assert run.is_disabled()                                              # a guess first
        room.get_by_label("The rule to change").select_option("malthus.eta")
        room.get_by_role("button", name="Half").click()
        assert "malthus.eta went from 1 to 0.5" in room.inner_text()
        room.get_by_role("button", name="The ready question").click()
        room.locator("input[type=range]").evaluate("e => { e.value = 0.3; e.dispatchEvent(new Event('input')); }")
        assert "+30 %" in room.inner_text()
        run.click()
        room.get_by_text("Your guess was").wait_for(timeout=180_000)          # through the queue, by polling
        assert "experiment:X-" in page.evaluate("decodeURIComponent(location.hash)")
        room.get_by_role("button", name="Two lives compared").click()
        room.get_by_text("Twin worlds").first.wait_for()
        page.wait_for_function("document.querySelector('#room').innerText.includes('one rule changed')")
        page.goto(base + "/#/worlds?run=a_s1&subject=food&open=experiment:food")
        room.get_by_text("Asked before").wait_for()
        room.locator(".row", has_text="fed twice").first.click()
        room.get_by_text("Your guess was").wait_for()
        assert page.evaluate("document.querySelector('#wrap').scrollLeft") == 0
        assert errors == []
        browser.close()
