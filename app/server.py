"""The app's local server: standard library only, bound to 127.0.0.1 (docs/APP.md 3, 5).

Routes (milestone M0):
  GET  /api/catalog                 runs -> worlds -> experiments (app/catalog.py)
  POST /api/runs/<id>/summarise     writes summary.json, returns it
  POST /api/runs/<id>/digest        writes digest/, returns its meta
  GET  /<path>                      static files from app/static ("/" -> index.html)

Every run id from the browser is checked against the catalog before any file access.
Errors are {"error": "plain sentence"} with a 4xx status. NaN is sent as null.
"""
from __future__ import annotations

import json
import mimetypes
import threading
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

from . import ROOT, catalog

STATIC = Path(__file__).resolve().parent / "static"
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
         ".mjs": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
         ".json": "application/json", ".svg": "image/svg+xml", ".woff2": "font/woff2",
         ".png": "image/png", ".md": "text/plain; charset=utf-8"}
CATALOG_TTL = 2.0      # seconds a built catalog is reused (it is rebuilt from disk after that)


class ApiError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status


class App:
    def __init__(self, runs_dir, static_dir=STATIC, settings: dict | None = None, version: str | None = None):
        from settings import app_settings
        self.runs_dir = Path(runs_dir)
        self.static_dir = Path(static_dir).resolve()
        self.settings = settings or app_settings()
        self.version = version
        self._catalog, self._built = None, 0.0
        self._lock = threading.Lock()

    # ---- catalog
    def catalog(self, fresh: bool = False) -> dict:
        with self._lock:
            if fresh or self._catalog is None or time.time() - self._built > CATALOG_TTL:
                self._catalog = catalog.build(self.runs_dir, version=self.version, settings=self.settings)
                self._built = time.time()
            return self._catalog

    def run_dir(self, run_id: str) -> Path:
        """The folder of a run listed in the catalog; never a path built from a raw string."""
        runs = self.catalog(fresh=True)["runs"]
        if run_id not in runs:
            raise ApiError(404, f"There is no run called '{run_id}'.")
        return self.runs_dir / runs[run_id]["id"]

    # ---- routing
    def handle(self, method: str, path: str):
        """-> (status, content type, bytes)."""
        parts = [unquote(p) for p in path.split("/") if p]
        if parts[:1] == ["api"]:
            return self.api(method, parts[1:])
        if method != "GET":
            raise ApiError(405, "Only GET is allowed here.")
        return self.static(parts)

    def api(self, method, parts):
        if method == "GET" and parts == ["catalog"]:
            return self.json(self.catalog(fresh=True))
        if method == "POST" and len(parts) == 3 and parts[0] == "runs":
            run_dir = self.run_dir(parts[1])
            if parts[2] == "summarise":
                import summary
                return self.json(summary.write(run_dir, self.settings))
            if parts[2] == "digest":
                import digest
                out = digest.write(run_dir, self.settings)
                return self.json(json.loads((out / "meta.json").read_text(encoding="utf-8")))
        raise ApiError(404, "Unknown address.")

    def static(self, parts):
        rel = "/".join(parts) or "index.html"
        target = (self.static_dir / rel).resolve()
        if not target.is_relative_to(self.static_dir):
            raise ApiError(404, "Not found.")
        if target.is_dir():
            target = target / "index.html"
        if not target.is_file():
            raise ApiError(404, "Not found.")
        ctype = TYPES.get(target.suffix.lower()) or mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        return 200, ctype, target.read_bytes()

    @staticmethod
    def json(obj, status=200):
        body = json.dumps(catalog.json_safe(obj), allow_nan=False).encode("utf-8")
        return status, "application/json", body


def make_handler(app: App):
    class Handler(BaseHTTPRequestHandler):
        server_version = "LifeSimApp"

        def _go(self, method):
            path = urlsplit(self.path).path
            try:
                if method == "POST":
                    n = int(self.headers.get("Content-Length") or 0)
                    if n:
                        self.rfile.read(n)
                status, ctype, body = app.handle(method, path)
            except ApiError as e:
                status, ctype, body = App.json({"error": str(e)}, e.status)
            except Exception as e:  # noqa: BLE001 — report, keep serving
                traceback.print_exc()
                status, ctype, body = App.json({"error": f"The server failed: {e}"}, 500)
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            self._go("GET")

        def do_POST(self):
            self._go("POST")

        def log_message(self, fmt, *args):
            if not getattr(app, "quiet", False):
                super().log_message(fmt, *args)

    return Handler


def serve(app: App, port: int) -> ThreadingHTTPServer:
    """A server bound to 127.0.0.1 only (port 0 = any free port). Call serve_forever() on it."""
    return ThreadingHTTPServer(("127.0.0.1", port), make_handler(app))
