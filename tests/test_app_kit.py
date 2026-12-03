"""M1: every piece of the drawing kit is shown in the living style guide (app/CLAUDE.md:
"a new object or component is added to toy.js / base.css and the style guide first")."""
import re
from pathlib import Path

STATIC = Path(__file__).resolve().parents[1] / "app" / "static"
GUIDE = (STATIC / "design" / "styleguide.html").read_text(encoding="utf-8")


def toy_exports():
    src = (STATIC / "lib" / "toy.js").read_text(encoding="utf-8")
    return set(re.findall(r"^export (?:function|const) (\w+)", src, flags=re.M))


def css_classes():
    src = re.sub(r"/\*.*?\*/", "", (STATIC / "theme" / "base.css").read_text(encoding="utf-8"), flags=re.S)
    selectors = " ".join(re.findall(r"([^{}]+)\{", src))
    return set(re.findall(r"\.([a-zA-Z][\w-]*)", selectors)) - {"woff2"}


def test_every_toy_export_is_in_the_style_guide():
    missing = sorted(n for n in toy_exports() if not re.search(rf"\btoy\.{n}\b", GUIDE))
    assert not missing, f"toy.js exports not used in styleguide.html: {missing}"


def test_every_component_is_in_the_style_guide():
    used = set()
    for cls in re.findall(r'class="([^"]+)"', GUIDE) + re.findall(r"className\s*[:=]\s*'([^']+)'", GUIDE):
        used.update(cls.split())
    used.update(re.findall(r"classList\.(?:add|toggle|remove)\('([\w-]+)'", GUIDE))
    missing = sorted(c for c in css_classes() if c not in used and not re.search(rf"<code>(?:canvas)?\.{re.escape(c)}</code>", GUIDE))
    assert not missing, f"base.css classes not shown in styleguide.html: {missing}"


def test_every_shape_is_in_the_style_guide():
    src = (STATIC / "lib" / "shapes.js").read_text(encoding="utf-8")
    names = set(re.findall(r"^export function (\w+)", src, flags=re.M))
    missing = sorted(n for n in names if not re.search(rf"\bshapes\.{n}\b", GUIDE))
    assert not missing, f"shapes.js exports not used in styleguide.html: {missing}"
