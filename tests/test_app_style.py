"""Design rule (app/DESIGN.md §2): colors are written only in app/static/theme/tokens.css.

Any hex color (#abc, #aabbcc, #aabbccdd) or rgb()/rgba() literal with numbers anywhere else
in app/static fails this test. Use a token: var(--name) in CSS/HTML, toy.tokens() in JS.
Third-party files in app/static/vendor/ are copied unchanged and are not checked.
"""
import re
from pathlib import Path

STATIC = Path(__file__).resolve().parents[1] / "app" / "static"
TOKENS = STATIC / "theme" / "tokens.css"
VENDOR = STATIC / "vendor"
HEX = re.compile(r"(?<![\w&])#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3})(?![\w-])")
RGB = re.compile(r"rgba?\(\s*\d")


def test_colors_only_in_tokens():
    offenders = []
    for path in sorted(STATIC.rglob("*")):
        if path.suffix not in {".css", ".js", ".html"} or path == TOKENS or VENDOR in path.parents:
            continue
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if HEX.search(line) or RGB.search(line):
                offenders.append(f"{path.relative_to(STATIC)}:{n}: {line.strip()[:90]}")
    assert not offenders, "colors outside tokens.css:\n" + "\n".join(offenders)


def test_tokens_file_defines_the_palette():
    text = TOKENS.read_text(encoding="utf-8")
    for name in ["--paper", "--card", "--lip", "--ink", "--coral", "--sky", "--sea", "--grass",
                 "--money", "--food", "--love", "--fam-1", "--fam-8", "--happy-1", "--happy-5"]:
        assert re.search(re.escape(name) + r"\s*:", text), name
