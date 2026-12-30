"""The Keeper's own server: python -m keeper [--port 8780] [--saves DIR] [--no-browser], then http://127.0.0.1:8780"""
import argparse
import json
import os
import re
import threading
import traceback
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import game

HERE = Path(__file__).resolve().parent
KIT = HERE.parent / "app" / "static"
LOCK = threading.Lock()                     # the islands live one year at a time
FILES = threading.Lock()


class Saves:
    """One small file per game: the seed, the mission and the choices are enough to live it again."""

    def __init__(self, folder):
        self.folder = Path(folder)

    def file(self, key):
        if not re.fullmatch(r"[a-z0-9]{1,40}", str(key)):
            raise ValueError("not the name of a saved game")
        return self.folder / f"{key}.json"

    def list(self):
        """Every saved game, the last played first. A file that cannot be read is left out, never touched."""
        out = []
        for p in self.folder.glob("*.json"):
            try:
                s = json.loads(p.read_text(encoding="utf-8"))
                if self.file(s["key"]) == p and isinstance(s["at"], (int, float)):
                    out.append(s)
            except (OSError, ValueError, KeyError, TypeError):
                continue
        return sorted(out, key=lambda s: -s["at"])

    def put(self, save):
        p = self.file(save["key"])
        self.folder.mkdir(parents=True, exist_ok=True)
        new = p.with_suffix(".new")
        new.write_text(json.dumps(save, allow_nan=False), encoding="utf-8")
        new.replace(p)                      # a crash in the middle leaves the old file

    def drop(self, key):
        self.file(key).unlink(missing_ok=True)


class Server(ThreadingHTTPServer):
    allow_reuse_address = os.name != "nt"   # on Windows it would let two servers answer on the same port


class Handler(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript"}
    saves = Saves(HERE / "saves")
    game, api, root, shared = game, "/api/keeper/", HERE / "static", {"/kit/": KIT}      # what mayor/ changes

    def translate_path(self, path):
        """/kit/... is the app's drawing kit (read only), everything else is this game's static folder."""
        root = self.root
        for prefix, folder in self.shared.items():
            if path.startswith(prefix):
                root, path = folder, path[len(prefix) - 1:]
                break
        self.directory = str(root)
        return super().translate_path(path)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def answer(self, out, code=200):
        body = json.dumps(out, allow_nan=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        try:
            self.end_headers()
            self.wfile.write(body)
        except ConnectionError:
            pass                            # the page was closed or reloaded: the island has lived its year all the same

    def do_GET(self):
        if self.path == "/saves":
            with FILES:
                return self.answer(self.saves.list())
        super().do_GET()

    def do_POST(self):
        origin = self.headers.get("Origin")
        if origin and origin.split("://")[-1] != self.headers.get("Host"):
            return self.send_error(403)     # another web site open in the same browser
        try:
            args = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            if self.path in ("/saves/put", "/saves/drop"):
                with FILES:
                    self.saves.put(args) if self.path == "/saves/put" else self.saves.drop(args["key"])
                return self.answer({"ok": True})
            if not self.path.startswith(self.api):
                return self.send_error(404)
            with LOCK:
                out = self.game.call(self.path.rsplit("/", 1)[1], args)
        except Exception as exc:            # the page shows it; the terminal keeps the whole story
            traceback.print_exc()
            return self.answer({"error": f"{type(exc).__name__}: {exc}"}, 500)
        self.answer(out)

    def log_message(self, *args):
        pass


def serve(handler, prog, name, port, here):
    """Start a game's server and open its page (The Mayor does the same: mayor/__main__.py)."""
    ap = argparse.ArgumentParser(prog=prog)
    ap.add_argument("--port", type=int, default=port)
    ap.add_argument("--saves", type=Path, default=here / "saves", help="where the games are kept")
    ap.add_argument("--no-browser", action="store_true", help="do not open the page")
    args = ap.parse_args()
    handler.saves = Saves(args.saves)
    url = f"http://127.0.0.1:{args.port}"
    try:
        server = Server(("127.0.0.1", args.port), handler)
    except OSError as exc:
        raise SystemExit(f"Port {args.port} is taken ({exc.strerror}). If {name} is already running, open {url}; otherwise add --port {port + 5}.")
    print(f"{name}: {url}  (close this window to stop it)", flush=True)
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    serve(Handler, "keeper", "The Keeper", 8780, HERE)
