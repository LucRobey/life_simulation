"""Make the film of a run:   python play/film/make.py --run <run folder> --out film.mp4

  1. story.py finds the life to follow and its facts     -> <work>/data/story.json
  2. script.py writes the scenes and times the captions  -> <work>/data/script.json, world.json
  3. film.html draws the frame of any second (shoot.mjs steps it in headless Chromium, `--jobs` pages at once)
  4. sound.py composes the music from the same scenes    -> <work>/sound.wav
  5. ffmpeg joins them (H.264 yuv420p, AAC)

  --only data | stills | sound | video   does one step;   --stills 4   = a picture every 4 seconds, for a contact sheet
  --who <id>   follows somebody else;   --serve 8790     = watch it live in a browser
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = HERE.parents[1] / "app" / "static"
sys.path.insert(0, str(HERE))


def server(work: Path, port: int) -> ThreadingHTTPServer:
    class H(SimpleHTTPRequestHandler):
        extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript"}

        def translate_path(self, path):
            path = path.split("?")[0]
            root, path = (KIT, path[4:]) if path.startswith("/kit/") else (work, path) if path.startswith("/data/") else (HERE, path)
            self.directory = str(root)
            return super().translate_path(path)

        def end_headers(self):
            self.send_header("Cache-Control", "no-store")
            super().end_headers()

        def log_message(self, *a):
            pass
    return ThreadingHTTPServer(("127.0.0.1", port), H)


def data(a, work: Path):
    import script
    import story
    from world import World, export
    w = World(a.run)
    f = story.find(w, a.who, replay=not a.no_replay)
    s = script.build(f)
    line = {f["hero"], *(q["id"] for q in f["lost"]), *(k["id"] for k in f["kids"])}
    d = export(w, line)
    (work / "data").mkdir(parents=True, exist_ok=True)
    num = lambda v: v.item() if hasattr(v, "item") else str(v)      # numpy numbers -> JSON
    for name, x in (("story", f), ("script", s), ("world", d)):
        (work / "data" / f"{name}.json").write_text(json.dumps(x, default=num, allow_nan=False, separators=(",", ":") if name == "world" else None, indent=None if name == "world" else 1), encoding="utf-8")
    print(f"story: {f['name']} (person {f['hero']}), {s['total']:.0f} s in {len(s['scenes'])} scenes")


def shoot(a, work: Path, port: int, times: str, out: Path):
    out.mkdir(parents=True, exist_ok=True)
    n = a.jobs
    ps = [subprocess.Popen(["node", str(HERE / "shoot.mjs"), f"http://127.0.0.1:{port}/film.html?still", str(out), times, str(i), str(n), str(a.fps)]) for i in range(n)]
    if any(p.wait() for p in ps):
        raise SystemExit("a browser page failed")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run")
    ap.add_argument("--work", default="/tmp/film")
    ap.add_argument("--out", default="film.mp4")
    ap.add_argument("--who", type=int)
    ap.add_argument("--no-replay", action="store_true", help="skip the short replay that reads one home's daily budget")
    ap.add_argument("--only", choices=["data", "stills", "frames", "sound", "video"])
    ap.add_argument("--stills", type=float, default=4)
    ap.add_argument("--at", help="stills at these seconds: 1.5,20,33")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--port", type=int, default=8790)
    ap.add_argument("--crf", type=int, default=21, help="picture quality: lower = better and heavier")
    ap.add_argument("--small", help="also write a 720p copy here, to share")
    ap.add_argument("--serve", action="store_true")
    a = ap.parse_args()
    work = Path(a.work)
    if a.run and a.only in (None, "data"):
        data(a, work)
    if a.only == "data":
        return
    srv = server(work, a.port)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    if a.serve:
        print(f"http://127.0.0.1:{a.port}/film.html")
        threading.Event().wait()
    if a.only == "stills":
        return shoot(a, work, a.port, a.at or f"every:{a.stills}", work / "stills")
    if a.only in (None, "frames"):
        shoot(a, work, a.port, "all", work / "frames")
    if a.only in (None, "sound"):
        import sound
        sound.main(work / "data", work / "sound.wav")
    if a.only in (None, "video"):
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(a.fps), "-i", str(work / "frames" / "%05d.jpg"), "-i", str(work / "sound.wav"), "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
                        "-c:v", "libx264", "-preset", "slow", "-crf", str(a.crf), "-tune", "animation", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", str(a.out)], check=True, env=os.environ)
        print("wrote", a.out)
        if a.small:
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(a.out), "-vf", "scale=1280:720:flags=lanczos", "-c:v", "libx264", "-preset", "slow", "-crf", str(a.crf + 1), "-tune", "animation", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", a.small], check=True)
            print("wrote", a.small)


if __name__ == "__main__":
    main()
