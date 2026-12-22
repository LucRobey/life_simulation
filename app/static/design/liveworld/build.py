"""Pack the mockup into one HTML file that opens anywhere: python build.py <out.html> [folder of today-<chapter>.jpg]"""
import base64
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
STATIC = HERE.parents[1]


def b64(p):
    return base64.b64encode(p.read_bytes()).decode()


def main(out, shots=None):
    read = lambda p: p.read_text(encoding="utf-8")
    html = read(HERE / "index.html")
    css = "\n".join(read(p) for p in (STATIC / "theme/tokens.css", STATIC / "theme/base.css", HERE / "liveworld.css"))
    css = css.replace("../fonts/Fredoka.ttf", "data:font/ttf;base64," + b64(STATIC / "fonts/Fredoka.ttf"))
    toy = read(STATIC / "lib/toy.js")
    names = re.findall(r"^export (?:function|const) (\w+)", toy, re.M)
    toy = "const toy = (() => {\n" + re.sub(r"^export ", "", toy, flags=re.M) + "\nreturn { " + ", ".join(names) + " };\n})();"
    js = re.sub(r"^import .*$", lambda _: toy, read(HERE / "liveworld.js"), count=1, flags=re.M)
    pics = {p.stem.removeprefix("today-"): "data:image/jpeg;base64," + b64(p) for p in Path(shots).glob("today-*.jpg")} if shots else {}
    data = "self.LIVEWORLD = " + read(HERE / "data.json").replace("</", "<\\/") + ";\nself.LIVEWORLD_SHOTS = " + json.dumps(pics) + ";"
    html = re.sub(r'<link rel="stylesheet"[^>]*>\n', "", html).replace("</head>", "<style>\n" + css + "\n</style>\n</head>")
    html = html.replace('<script type="module" src="liveworld.js"></script>', "<script>" + data + "</script>\n<script type=\"module\">\n" + js + "\n</script>")
    Path(out).write_text(html, encoding="utf-8")
    print(f"{out}: {Path(out).stat().st_size / 1e6:.1f} MB")




if __name__ == "__main__":
    main(*sys.argv[1:])
