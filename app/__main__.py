"""python -m app [--port 8766] [--runs runs]  ->  the Life Sim app on http://127.0.0.1:<port>/"""
import argparse

from . import ROOT
from .server import App, serve


def main(argv=None):
    from settings import app_settings
    s = app_settings()
    ap = argparse.ArgumentParser(prog="app", description=__doc__)
    ap.add_argument("--port", type=int, default=s["server"]["port"])
    ap.add_argument("--runs", default=str(ROOT / "runs"))
    a = ap.parse_args(argv)
    app = App(a.runs, settings=s)
    app.warm_up = True
    app.jobs.start()            # running jobs of a previous server become "interrupted" (APP.md 6)
    httpd = serve(app, a.port)
    print(f"Life Sim app: http://127.0.0.1:{httpd.server_address[1]}/  (runs: {a.runs}; Ctrl+C stops)", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        app.jobs.shutdown()
        httpd.server_close()


if __name__ == "__main__":
    main()
