"""The games without a server: python -m play.build_web --out DIR [--film film.mp4] [--pyodide /tmp/py]

Writes a folder any static host can serve. The page fetches four files (web/), shows how much has arrived, and hands
them to a web worker (static/worker.js) that runs the unchanged Python with Pyodide. Everything is a plain page, script
or JSON file: some hosts refuse .whl, .zip or .wasm, so the runtime travels as {"sizes": {path: bytes}, "data": base64 of
all those files one after the other, deflated}. PLAY_WEB, set in each page of the copy, tells engine.js to use it.

--pyodide: a folder with node_modules/pyodide (npm install pyodide) and whl/numpy-*.whl built for that Pyodide.
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import shutil
import subprocess
import zipfile
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
KIT = ("theme", "fonts", "lib")
PYTHON = ("src/lifesim/**/*.py", "play/__init__.py", "play/life.py", "keeper/__init__.py", "keeper/engine.py", "keeper/game.py", "analysis/names.py")
RUNTIME = ("pyodide.mjs", "pyodide.asm.mjs", "pyodide.asm.wasm", "pyodide-lock.json")
FILE_MAX, TOTAL_MAX, COUNT_MAX = 32 << 20, 64 << 20, 256         # what the host takes
UNUSED = ("numpy/f2py/", "numpy/_pyinstaller/", "numpy/_core/include/", "numpy/_core/lib/", "numpy/random/lib/", "numpy/random/_examples/")


def pack(files: dict[str, bytes]) -> str:
    z = zlib.compressobj(9, zlib.DEFLATED, -15)
    data = b"".join([z.compress(b) for b in files.values()] + [z.flush()])
    return json.dumps({"sizes": {k: len(b) for k, b in files.items()}, "data": base64.b64encode(data).decode()})


def stored(zip_bytes: bytes) -> bytes:
    """The same zip without its own compression: pack() then does better on the whole, and Python opens it faster."""
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as a, zipfile.ZipFile(out, "w", zipfile.ZIP_STORED) as b:
        for i in a.infolist():
            b.writestr(zipfile.ZipInfo(i.filename, i.date_time), a.read(i))
    return out.getvalue()


def numpy_files(wheel: Path) -> dict[str, bytes]:
    with zipfile.ZipFile(wheel) as z:
        return {n: z.read(n) for n in z.namelist() if n.startswith("numpy/") and not n.endswith((".pyi", "/", ".pxd", ".a", ".c", ".h"))
                and "/tests/" not in n and not n.startswith(UNUSED)}


def python_files() -> dict[str, str]:
    import yaml
    files = {p.relative_to(ROOT).as_posix(): p.read_text(encoding="utf-8") for pat in PYTHON for p in sorted(ROOT.glob(pat))}
    files["config/default.json"] = json.dumps(yaml.safe_load((ROOT / "config" / "default.yaml").read_text(encoding="utf-8")))
    return files


def inject(page: Path, web: dict) -> None:
    html = page.read_text(encoding="utf-8")
    at = html.index('<script type="module"')
    page.write_text(html[:at] + f"<script>self.PLAY_WEB={json.dumps(web)}</script>\n" + html[at:], encoding="utf-8")


def build(out: Path, pyodide: Path, film: Path | None = None) -> dict:
    if film and film.stat().st_size > FILE_MAX:
        raise SystemExit(f"{film} is {film.stat().st_size / 2**20:.0f} MiB, the host takes 32 at most. A smaller copy: ffmpeg -i {film} "
                         "-vf scale=1280:-2 -c:v libx264 -crf 27 -preset slow -c:a aac -b:a 128k -movflags +faststart small.mp4")
    if out.exists() and any(out.iterdir()):
        if not (out / "web" / "py.json").exists():
            raise SystemExit(f"{out} is not empty and is not an earlier build: choose another folder")
        shutil.rmtree(out)
    skip = shutil.ignore_patterns("__pycache__", ".*")
    shutil.copytree(HERE / "static", out, dirs_exist_ok=True, ignore=skip)
    shutil.copytree(ROOT / "keeper" / "static", out / "keeper", ignore=skip)
    for part in KIT:
        shutil.copytree(ROOT / "app" / "static" / part, out / "kit" / part, ignore=skip)
    web = out / "web"
    web.mkdir()
    shutil.move(out / "worker.js", web / "worker.js")
    lib = pyodide / "node_modules" / "pyodide"
    runtime = {n: (lib / n).read_bytes() for n in RUNTIME}
    runtime["python_stdlib.zip"] = stored((lib / "python_stdlib.zip").read_bytes())
    (web / "runtime.json").write_text(pack(runtime))
    (web / "numpy.json").write_text(pack(numpy_files(next((pyodide / "whl").glob("numpy-*.whl")))))
    (web / "py.json").write_text(json.dumps(python_files()), encoding="utf-8")
    if film:
        shutil.copy(film, out / "film" / "film.mp4")
        if shutil.which("ffmpeg"):                                # a still for the screen before it plays; without it the screen is just dark
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "3", "-i", str(film), "-frames:v", "1", "-q:v", "4", str(out / "film" / "still.jpg")])
    else:
        shutil.rmtree(out / "film")
    sizes = {p.name: p.stat().st_size for p in sorted(web.iterdir())}
    for page in out.glob("**/index.html"):
        inject(page, {"base": "../" * (len(page.relative_to(out).parts) - 1) + "web/", "sizes": sizes, "film": bool(film)})
    files = [p for p in out.rglob("*") if p.is_file()]
    total, big = sum(p.stat().st_size for p in files), max(p.stat().st_size for p in files)
    if big > FILE_MAX or total > TOTAL_MAX or len(files) > COUNT_MAX:
        raise SystemExit(f"too much for the host: {len(files)} files, {total / 2**20:.1f} MiB, the largest {big / 2**20:.1f} MiB")
    return {"files": len(files), "bytes": total, "web": sizes}


def main():
    ap = argparse.ArgumentParser(prog="play.build_web")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--film", type=Path)
    ap.add_argument("--pyodide", type=Path, default=Path("/tmp/py"))
    a = ap.parse_args()
    r = build(a.out, a.pyodide, a.film)
    print(f"{a.out}: {r['files']} files, {r['bytes'] / 2**20:.1f} MiB; " + ", ".join(f"{k} {v / 2**20:.2f}" for k, v in r["web"].items()))


if __name__ == "__main__":
    main()
