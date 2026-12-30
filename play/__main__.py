"""The games' local server: python -m play [--port 8770] [--film film.mp4], then http://127.0.0.1:8770"""
import argparse
import importlib
import json
import threading
import traceback
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = HERE.parent / "app" / "static"
GAMES = {"life": "play.life", "keeper": "keeper.game"}
LOCK = threading.Lock()


class Handler(SimpleHTTPRequestHandler):
    film = None                             # --film: the video of the page film/ (play/FILM.md makes it)

    def translate_path(self, path):
        """/kit/... is the app's drawing kit, /keeper/... the Keeper's own app, everything else is play/static."""
        if path.split("?")[0] == "/film/film.mp4" and Handler.film:
            return Handler.film
        root = HERE / "static"
        if path.startswith("/kit/"):
            root, path = KIT, path[4:]
        elif path.startswith("/keeper/"):
            root, path = HERE.parent / "keeper" / "static", path[7:]
        self.directory = str(root)
        return super().translate_path(path)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_POST(self):
        parts = self.path.strip("/").split("/")
        if len(parts) != 3 or parts[0] != "api" or parts[1] not in GAMES:
            return self.send_error(404)
        try:
            args = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            with LOCK:
                out, code = importlib.import_module(GAMES[parts[1]]).call(parts[2], args), 200
        except Exception as exc:            # the page shows it; the terminal keeps the whole story
            traceback.print_exc()
            out, code = {"error": f"{type(exc).__name__}: {exc}"}, 500
        body = json.dumps(out, allow_nan=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def main():
    ap = argparse.ArgumentParser(prog="play")
    ap.add_argument("--port", type=int, default=8770)
    ap.add_argument("--film", help="the film (mp4) to show on the page film/")
    args = ap.parse_args()
    port, Handler.film = args.port, args.film
    Handler.extensions_map = {**Handler.extensions_map, ".js": "text/javascript", ".mjs": "text/javascript", ".wasm": "application/wasm"}
    print(f"games: http://127.0.0.1:{port}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()


if __name__ == "__main__":
    main()
