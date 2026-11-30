"""Command line: python -m lifesim run --config config/default.yaml --years 100 --seed 42 --out runs/demo
Override any parameter with --set section.name=value (repeatable).
"""
import argparse
from pathlib import Path

from .config import load
from .sim import World


def main(argv=None):
    ap = argparse.ArgumentParser(prog="lifesim")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="run one simulation and write logs")
    r.add_argument("--config", default="config/default.yaml")
    r.add_argument("--years", type=float, default=None)
    r.add_argument("--seed", type=int, default=None)
    r.add_argument("--n0", type=int, default=None)
    r.add_argument("--out", default=None)
    r.add_argument("--set", action="append", default=[], metavar="KEY=VALUE")
    args = ap.parse_args(argv)

    cfg = load(args.config, args.set)
    if args.n0 is not None:
        cfg.sim["n0"] = args.n0
    if args.seed is not None:
        cfg.sim["seed"] = args.seed
    years = args.years if args.years is not None else cfg.sim.years
    out = Path(args.out or f"runs/seed{cfg.sim.seed}")

    w = World(cfg)
    print(f"running {years:g} years, n0={cfg.sim.n0}, seed={cfg.sim.seed} -> {out}")
    import time
    t0 = time.time()
    try:
        runtime = w.run(years, progress=True)
    except AssertionError as exc:          # invariant or ledger broken: keep the logs for debugging
        meta = w.meta(time.time() - t0)
        meta["invariant_errors"] = 1
        meta["error"] = str(exc)
        w.log.write(out, cfg, meta)
        print(f"STOPPED on day {w.day}: {exc}; logs written to {out}")
        raise SystemExit(1)
    w.log.write(out, cfg, w.meta(runtime))
    print(f"done in {runtime:.1f}s; final population {w.st.alive_ids().size}; wrote {out}")


if __name__ == "__main__":
    main()
