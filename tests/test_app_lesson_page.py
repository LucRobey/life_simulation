"""M18: the lessons walked in a real browser, from the cover to the launch form (docs/APP.md 9.12).
Skipped without playwright and its chromium."""
import threading

import pytest

from app_fixtures import tiny_run
from app.server import App, serve

sync_api = pytest.importorskip("playwright.sync_api")


@pytest.fixture
def base(tmp_path):
    import digest
    tiny_run(tmp_path / "runs" / "a_s1", years=6)
    digest.write(tmp_path / "runs" / "a_s1")
    app = App(tmp_path / "runs", version="v-test")
    app.quiet = True
    httpd = serve(app, 0)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()
    httpd.server_close()


@pytest.fixture(params=[1400, 1000])
def page(request):
    with sync_api.sync_playwright() as p:
        try:
            browser = p.chromium.launch()
        except Exception as e:  # noqa: BLE001
            pytest.skip(f"chromium is not installed for playwright: {e}")
        yield browser.new_page(viewport={"width": request.param, "height": 800})
        browser.close()


def test_the_food_lesson_from_the_cover_to_a_new_world(base, page):
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(base + "/#/cover?run=a_s1")
    page.click("#subjects .chip:has-text('Food')", timeout=60_000)
    room = page.locator("#room")
    room.get_by_text("What happens").wait_for()
    room.get_by_role("button", name="Build the rule →").click()
    for _ in range(4):
        room.get_by_role("button", name="Next term").click()
    room.get_by_role("button", name="Words only").click()
    assert "danger line" in room.locator(".bb").inner_text()
    room.get_by_role("button", name="Symbols").click()
    room.get_by_role("button", name="Guess, then try →").click()
    assert "day 18" not in room.inner_text()                                 # nothing told before the guess
    room.get_by_role("button", name="Show me").click()
    room.get_by_text("reached on day 18").wait_for()
    room.get_by_role("button", name="Work it out →").click()
    assert room.locator(".bb .line").count() == 1
    room.get_by_role("button", name="Next line").click()
    assert room.locator(".bb .line").count() == 2
    room.get_by_role("button", name="Check it in the world →").click()
    room.get_by_text("made before homes logged their income").wait_for()     # said plainly on this small run
    assert "lesson:food:5" in page.evaluate("decodeURIComponent(location.hash)")
    assert page.evaluate("document.querySelector('#wrap').scrollLeft") == 0
    room.get_by_role("button", name="Change this rule").click()
    room.get_by_text("The one number to watch").wait_for()
    room.get_by_role("button", name="The form with every parameter").click()
    changed = page.locator("#sheet .field.changed input")
    changed.wait_for()
    assert float(changed.input_value()) == 2000
    assert "Food" in page.inner_text("#capsub")                              # the subject came along
    assert errors == []


OTHERS = ["Money", "Work", "School", "Love", "Children", "Happiness", "Ageing and death", "Genes"]


@pytest.mark.parametrize("title", OTHERS)
def test_every_other_lesson_can_be_walked(base, page, title):
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(base + "/#/cover?run=a_s1")
    page.click(f"#subjects .chip:has-text('{title}')", timeout=60_000)
    room = page.locator("#room")
    room.get_by_text("What happens").wait_for()
    room.get_by_role("button", name="Build the rule →").click()
    more = room.get_by_role("button", name="Next term").or_(room.get_by_role("button", name="The next rule"))
    while more.count() and more.first.is_visible():
        more.first.click()
        assert room.locator(".bb .katex-error").count() == 0
    room.get_by_role("button", name="Guess, then try →").click()
    for question in ("Question 1", "Question 2"):
        room.get_by_role("button", name=question).click()
        room.get_by_role("button", name="Show me").click()
        room.get_by_text("Now move it").wait_for()
    room.get_by_role("button", name="Work it out →").click()
    for question in ("Question 1", "Question 2"):
        room.get_by_role("button", name=question).click()
        room.get_by_role("button", name="All the lines").click()
        assert room.locator(".bb .line").count() >= 3 and room.locator(".bb .katex-error").count() == 0
    room.get_by_role("button", name="Check it in the world →").click()
    page.wait_for_function("!document.querySelector('#room').innerText.includes('Reading the runs')")
    room.get_by_role("button", name="Change this rule").click()
    room.get_by_text("The one number to watch").wait_for()
    assert errors == []


def test_a_subject_stays_with_you(base, page):
    page.goto(base + "/#/rules?run=a_s1")
    page.click("#capsub", timeout=60_000)
    page.click("#sheet .row:has-text('Love')")
    page.locator("#room").get_by_text("What happens").wait_for()          # it has a lesson: the lesson opens
    page.locator("#room").get_by_role("button", name="Back to the meadow").click()
    page.click("#capsub")
    page.locator("#sheet").get_by_text("The love market").wait_for()
    page.click("#sheet .x")
    page.click("#how")                                                    # "How to read": the marks, then the exact rules
    assert "You follow Love" in page.inner_text("#legend")
    assert page.locator("#sheet .markrow").count() > 3
