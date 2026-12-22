"""M19 step 1 (app/LIVING_ISLAND.md §1): one window that never scrolls, nothing on top of something else, a year bar
whose hill changes with a click. Driven in a real browser (skipped without playwright and its chromium)."""
import threading

import pytest

from app_fixtures import tiny_run
import digest
from app.server import App, serve

sync_api = pytest.importorskip("playwright.sync_api")
SIZES = [(1440, 900), (1000, 700), (390, 844)]
FLOATING = ["#topleft", ".topright", "#mid", "#corner"]


@pytest.fixture(scope="module")
def base(tmp_path_factory):
    runs = tmp_path_factory.mktemp("window") / "runs"
    digest.write(tiny_run(runs / "a_s1", years=12, events=True))
    app = App(runs, version="v-test")
    app.quiet = True
    httpd = serve(app, 0)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()
    httpd.server_close()


@pytest.fixture(scope="module")
def browser():
    with sync_api.sync_playwright() as p:
        try:
            b = p.chromium.launch()
        except Exception as e:  # noqa: BLE001
            pytest.skip(f"chromium is not installed for playwright: {e}")
        yield b
        b.close()


@pytest.fixture
def page(browser):
    p = browser.new_page()
    p.errors = []
    p.on("pageerror", lambda e: p.errors.append(str(e)))
    yield p
    p.close()


def opened(page, base, address, title):
    page.goto(f"{base}/#/{address}")
    page.wait_for_function(f"document.querySelector('#captitle').textContent === '{title}' && document.querySelector('#nextname').textContent", timeout=60_000)


@pytest.mark.parametrize("w,h", SIZES)
@pytest.mark.parametrize("chapter,title", [("cover", "The story so far"), ("rules", "The rules"), ("worlds", "A new world"), ("years", "The years")])
def test_the_window_never_scrolls_and_nothing_covers_anything(base, page, w, h, chapter, title):
    page.set_viewport_size({"width": w, "height": h})
    opened(page, base, f"{chapter}?run=a_s1", title)
    page.wait_for_selector("#lenses .chip" if chapter == "years" else "#how")
    assert page.evaluate("[document.documentElement.scrollHeight <= innerHeight, document.documentElement.scrollWidth <= innerWidth]") == [True, True]
    boxes = {s: b for s in FLOATING if (b := page.locator(s).bounding_box()) and b["height"] > 0 and b["width"] > 0}
    for s, b in boxes.items():
        assert b["x"] >= 0 and b["y"] >= 0 and b["x"] + b["width"] <= w + 1 and b["y"] + b["height"] <= h + 1, (s, b)
    names = list(boxes)
    for i, s in enumerate(names):
        for t in names[i + 1:]:
            a, b = boxes[s], boxes[t]
            apart = (a["x"] + a["width"] <= b["x"] + 1 or b["x"] + b["width"] <= a["x"] + 1
                     or a["y"] + a["height"] <= b["y"] + 1 or b["y"] + b["height"] <= a["y"] + 1)
            assert apart, (s, t, a, b)
    assert page.errors == []


def test_the_year_bar_changes_its_hill_and_carries_the_seeds(base, page):
    opened(page, base, "years?run=a_s1&year=5", "The years")
    page.wait_for_selector("#tnums button.on")
    assert page.inner_text("#tyear") == "Year 5" and "year 5" in page.inner_text("#world")
    page.click("#tnums button[data-key=gini]")
    assert page.get_attribute("#tnums button[data-key=gini]", "aria-pressed") == "true"
    page.click("#tcmpbtn")
    with page.expect_response("**/api/series/gini_wealth*seeds=1*"):       # the seeds of the number on the hill
        page.check("#tseeds")
    with page.expect_response("**/api/series/mean%3AH_mean*seeds=1*"):
        page.click("#tnums button[data-key=happiness]")
    page.locator("#trange").fill("8")
    assert page.inner_text("#tyear") == "Year 8" and "year=8" in page.evaluate("location.hash")
    assert page.errors == []


def test_how_to_read_everything_here_and_the_next_chapter(base, page):
    opened(page, base, "rules?run=a_s1", "The rules")
    page.click("#how")
    assert page.locator("#sheet .markrow canvas.mark").count() > 3 and "One hut per rule" in page.inner_text("#legend")
    page.reload()                                                            # the address keeps it
    page.wait_for_selector("#sheet.open .markrow", timeout=60_000)
    page.keyboard.press("Escape")
    page.click("#all")
    assert page.inner_text("#sheettitle") == "The notice board"
    page.keyboard.press("Escape")
    page.click("#next")
    page.wait_for_function("document.querySelector('#captitle').textContent === 'A new world'")
    assert page.errors == []


def test_the_island_stays_while_the_chapters_change(base, browser):
    """LAYOUT.md §3.5c: going through the chapters fast, also in the middle of a change, ends on the chapter asked for."""
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(f"{base}/#/years?run=a_s1&year=5")
    page.wait_for_function("document.querySelector('#captitle').textContent === 'The years'")
    for i, (chapter, title) in enumerate([("rules", "The rules"), ("people", "The people"), ("findings", "The findings"), ("rules", "The rules")] * 2):
        page.evaluate(f"document.querySelector('#signs .sign[data-id={chapter}]').click()")
        page.wait_for_function(f"document.querySelector('#captitle').textContent === '{title}'")
        page.wait_for_timeout(1700 if i > 3 else 150)
    assert errors == [] and page.evaluate("location.hash").startswith("#/rules")
    page.close()


def test_the_cover_is_the_only_night(base, browser):
    """LAYOUT.md §4.0: the words over the sea are light on the cover, and day breaks when you leave it."""
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(f"{base}/#/cover?run=a_s1&year=5")
    page.wait_for_function("document.querySelector('#wrap').classList.contains('night')")
    page.evaluate("document.querySelector('#signs .sign[data-id=rules]').click()")
    page.wait_for_function("document.querySelector('#captitle').textContent === 'The rules'")
    page.wait_for_function("!document.querySelector('#wrap').classList.contains('night')")
    assert errors == []
    page.close()
