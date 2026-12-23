# Life Sim

An agent-based simulation of ordinary lives — hunger, work, money, families, inheritance —
where social patterns (inequality, Engel's law, dynasties) must **emerge** from simple
mathematical rules, and are then analyzed.

- Vision and research questions: [docs/CONTEXT.md](docs/CONTEXT.md)
- The math (source of truth): [docs/MODEL.md](docs/MODEL.md) — Part A is what the code does
- Parameters: [docs/PARAMETERS.md](docs/PARAMETERS.md), values in [config/default.yaml](config/default.yaml)
- Code layout and log format: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- The app to explore runs (milestones M0 to M17 and every planned panel built): [docs/APP.md](docs/APP.md)
- The Keeper, a game on the same engine, an app of its own: [keeper/README.md](keeper/README.md)
- What we did and decided: [Work History/](Work%20History/README.md)
- What we found: [findings/](findings/)

## Run it (PowerShell, from this folder)

```powershell
$env:PYTHONPATH="src"; python -m lifesim run --years 150 --n0 1000 --seed 42 --out runs/demo
```

Then look at it in the app (below): `python -m app`. Change any parameter with
`--set section.name=value`, e.g. `--set economy.Phi=1.6`.

The app: every run grouped into worlds and experiments. In the chapter *A new world* you can
launch new runs (a form over every parameter, seeds, sweeps of one or two parameters, an estimate
of time and disk), watch them being built (one process per run, at most `jobs.max_workers` at
once), and delete runs or their logs through a trash. A run launched from the app gets its summary
and digest by itself; a run launched by hand needs them computed once:

```powershell
python analysis/summary.py runs/demo; python analysis/digest.py runs/demo
```

```powershell
python -m app
```

Then open http://127.0.0.1:8766/.

If the server stops while runs are being built, they are marked *interrupted* at the next start
and the queue waits: press "resume" (or `POST /api/jobs/resume`) to build them again.

Life story of one person (the app's chapter *The people* draws a life, its roots and its family):

```powershell
python analysis/biography.py runs/demo 1234
```

Tests:

```powershell
$env:PYTHONPATH="src"; python -m pytest -q tests
```

Note: pandas can't be imported on this machine (Windows application control blocks one of
its DLLs), so everything uses NumPy, pyarrow and matplotlib.
