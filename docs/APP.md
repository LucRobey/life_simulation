# Life Sim — the app: build plan

Status: **plan, nothing built yet.** Decisions: [D-015](../Work%20History/decisions/D-015-local-app.md)
(one local app), [D-016](../Work%20History/decisions/D-016-wooden-world.md) (the look),
[D-017](../Work%20History/decisions/D-017-app-sections.md) (the panels and the data contract),
[D-018](../Work%20History/decisions/D-018-world-is-the-page.md) (the story and the layout).

This file is written so that an agent who was not in the design discussion can build the app
milestone by milestone. **Read in this order:** the root `CLAUDE.md` (math first, Git, Work
History), `app/CLAUDE.md`, `app/VISION.md`, **`app/LAYOUT.md`** (the story, the pages, how you
move), `app/DESIGN.md`, `app/IDEAS.md`, then this file. Then **play with the reference mockup**
(`app/static/design/reference/mockup.html`, served by the `styleguide` entry of
`.claude/launch.json` at `/design/reference/mockup.html`).

Who decides what:
| Question | File |
|---|---|
| What is on screen, what it is called, how you navigate | `app/LAYOUT.md` |
| How it is drawn and how it moves | `app/DESIGN.md` |
| What the owner likes and dislikes | `app/IDEAS.md` |
| What the app computes: panels, data, server, milestones | this file |
| Every equation shown | `docs/MODEL.md` (never restated in the app) |

Only the overall design is fixed here. **The details of each chapter are specified at the start
of its milestone**, with the owner, before code.

---

## 1. What the app is

One local web app that replaces the scattered views (`report.html`, `replay.html`, `sea.html`,
PNG family trees). **It tells the story of one experiment as a loop of six chapters, on one
island** (`app/LAYOUT.md` §1):

| # | Chapter | What you do there |
|---|---|---|
| 0 | The story so far (cover) | see the current world at a glance |
| 1 | **The rules** | see every rule, its math, how it reacts to each parameter, what it feeds |
| 2 | **A new world** | list, open, launch and delete runs; compare worlds |
| 3 | **The years** | see the whole society over time, across seeds and worlds |
| 4 | **The people** | follow families, lives and genes |
| 5 | **The findings** | see what emerged, where the genes went, which behaviour wins |
| 6 | **The next bet** | predict before looking, then check |
| – | My workbench | your own charts side by side |

**The world is the page:** each chapter is one big stage showing the island; objects on it
open sheets and rooms where the data is read. It is a game to look at and a research tool to
work in. It is a tool for the owner on his own machine: no accounts, no internet, no deployment.

### Constraints that shape the design (measured on this machine, 2026-12-03)
| Fact | Consequence |
|---|---|
| A run costs about 2.3 s per simulated year at N₀ = 1000 (150 years ≈ 6 min, 600 years ≈ 43 min) | Whole-society results cannot be recomputed live. They are precomputed and queued. |
| A run folder is ~27 MB for 150 years, ~118 MB for 600 years; `runs/` is 2.1 GB today | The app must let the owner delete runs. |
| 22 logical cores | Several runs can go in parallel, one process each. |
| `flask`, `fastapi`, `scipy` are not installed; `pandas` cannot be imported (Windows application control blocks a DLL) | **Standard library only** for the server. NumPy, pyarrow, PyYAML, matplotlib are available. |
| `runs/` is in `.gitignore` | A deleted run cannot be recovered from Git: use a trash folder. |

### Principles (in addition to `CLAUDE.md`)
- **The app never feeds back into the model.** It reads logs and launches the normal CLI.
  `tests/test_world.py::test_same_seed_same_history` must stay green.
- **One rule, one place.** The app never re-implements an equation in JavaScript. Every curve
  shown is computed in Python by the model's own functions in `src/lifesim/systems/`
  (as `app/panels/people.py` does for the comfort bubble). If a system has no pure function
  for a curve, refactor the system to expose one and keep its tests green; do not copy the formula.
- **Load on click.** At start the app reads only small summaries. The heavy logs of a run are
  read when the owner opens that run.
- **Every number is a parameter.** App settings (port, workers, burn-in, cache size…) live in
  `config/app.yaml`, mirrored in a new section of `docs/PARAMETERS.md`.
- **The app replaces every old page** (owner, 2026-12-03): `analysis/report.py`, `replay.py`,
  `sea.py`, `pages/model_page.py`, `pages/life_page.py`, `pages/life_v2.py`. Port their logic
  into panel functions (reuse, do not rewrite), then delete the old page in the milestone where
  its last panel exists. Until then they keep working from the command line.
- **Precompute at the end of a run, not per click.** Reading a 300-year run's whole yearly
  table (393,671 person-years, 49 columns) takes about 0.5 s and 160 MB (measured on fstable_s42,
  2026-12-04; the "36 s, 370 MB" written at M0 was for the first, slower reader), and every panel
  would redo the same group-bys on it. So `analysis/digest.py` runs once at the end of each run and writes
  small files in `runs/<id>/digest/`: per-year quantiles of every yearly column (overall and by
  wealth fifth, age group, generation), the mobility matrix per era, gene trajectories and
  selection numbers, the hypothesis results and the insight cards. Panels read the digest; only
  Zoom panels (one person, one family) read the raw logs.
- **No build step.** Plain HTML, CSS and JavaScript modules served as static files. Charts are
  hand-drawn SVG or canvas, as in `analysis/replay/template.html`. No CDN (the app works offline).
  Equations are typeset with KaTeX 0.16.11 (MIT), vendored in `app/static/vendor/katex/`:
  an element with `data-tex="<LaTeX>"` is rendered, its plain text stays as the fallback
  (pattern in `app/static/design/styleguide.html`). The registry's `equation` field is LaTeX.

---

## 2. Vocabulary

| Word | Meaning |
|---|---|
| **Run** | One folder `runs/<run_id>/`: one config, one seed, one history. |
| **World** | All runs with the same model version and the same config except `sim.seed`. |
| **Experiment** | Worlds of the same version, `sim.years` and `sim.n0` whose configs differ from the default in the same one or two keys (for example `family.tau` only). The default world belongs to every such experiment as its reference point. |
| **Baseline** | The world whose config equals `config/default.yaml` at the current model version. |
| **Summary** | `runs/<run_id>/summary.json`: a few dozen numbers describing the run (the "run card", `REPORTING.md` L1). |
| **Model version** | `VERSION` in `src/lifesim/sim.py`, stored in `meta.json`. Runs of another version are shown but marked "older model, not comparable". |
| **Typical seed** | In a world, the run whose summary is closest to the world's median (see §4.3). |

---

## 3. Architecture

```
config/app.yaml            app settings (new)
config/chapters.yaml       chapters -> objects and lists -> panel ids (new, §8.2)
app/
  __main__.py              python -m app  -> starts the server, prints the URL
  server.py                http.server.ThreadingHTTPServer bound to 127.0.0.1; routes /api/* and static files
  catalog.py               scans runs/, builds runs -> worlds -> experiments (section 4)
  runstore.py              lazy access to one run (wraps analysis.load.Run), LRU cache, per-run JSON cache
  jobs.py                  queue of runs to launch; one subprocess per run (section 6)
  trash.py                 delete, restore, empty trash (section 7)
  notions.py               notion registry: equations, terms, parameters, curves, columns (§8.5)
  scenes.py                what stands on the island in each chapter (§8.6)
  panels/                  each panel is panel(ctx) -> list of shapes (§8.3)
    rules.py  years.py  people.py  findings.py  worlds.py  bets.py
  static/
    index.html  app.js     the shell: branch menu, stage, caption, sheet, room, search (LAYOUT.md §3)
    theme/tokens.css  theme/base.css   design system (exists, see app/DESIGN.md)
    lib/toy.js             drawing kit and mouse reactions (exists; grows in M1)
    lib/shapes.js          the only data-drawing code: boards with line+band, heat map, river… (§8.5)
    chapters/              one module per chapter: draws its scene from /api/scene and reacts to the hand
      cover.js  rules.js  worlds.js  years.js  people.js  findings.js  bets.js  workbench.js
    design/styleguide.html     living style guide
    design/reference/          the approved mockup (reference only, never imported by the app)
    design/archive/            earlier explorations (ideas only)
analysis/
  summary.py               writes summary.json for one run (new, section 4.2)
  names.py                 deterministic names for people (new, section 9.3)
  digest.py                runs at the end of a run: precomputed series, genes, hypothesis tests, findings (new, §1, §8.5)
  detectors/               one module per detector (new, §8.5)
tests/
  test_app_*.py            one file per milestone (section 11)
```

- `app/` imports `analysis/` (`app/__init__.py` adds `analysis/` and `src/` to the path).
  Reuse `analysis/load.py` (`Run`, `gini`, `mobility_pairs`, `rank01`…), `analysis/stories.py`,
  `analysis/biography.py` before writing anything new.
- The server binds to **127.0.0.1 only**. Every route that changes something on disk is `POST`.
  Every run id received from the browser is checked against the catalog before any file access
  (never join a raw string into a path).
- Start: `python -m app` from the project root, default port 8766. Add an `app` entry to
  `.claude/launch.json` next to the existing `report` entry.
- JSON only between server and page. NaN is sent as `null`.

### `config/app.yaml` (first values)
```yaml
server:
  port: 8766
  open_runs: 3            # full runs kept in memory (least recently used is dropped)
jobs:
  max_workers: 8          # runs in parallel
summary:
  burn_share: 0.4         # burn-in = min(burn_years_max, burn_share * years)
  burn_years_max: 100
  mobility_min_pairs: 50  # below this, mobility numbers are null
catalog:
  max_knobs: 2            # an experiment varies at most this many parameters
gazette:
  years_per_issue: 10
```

---

## 4. Data on disk

### 4.1 Layout of `runs/`
```
runs/<run_id>/            config.yaml, meta.json, daily/yearly/events/pairs.parquet   (exists)
runs/<run_id>/summary.json                                                             (new)
runs/<run_id>/app_cache/  JSON built on demand by the panels; safe to delete            (new)
runs/_running/<job_id>/   a run being computed; renamed to runs/<run_id>/ when it succeeds
runs/_trash/<run_id>__<timestamp>/   deleted runs, until the trash is emptied
runs/_jobs.json           the queue (pending, running, done, failed, cancelled)
```
Folders starting with `_` are not runs, **except** the existing test runs (`_t1`, `_fam3`…),
which the catalog lists under a "scratch" group so the owner can delete them. `_running` and
`_trash` are never listed.

Run ids stay flat and readable, in the existing style: `<label>_s<seed>` (for example
`tau0.3_s7`). The label is typed by the owner or generated from the config diff. Runs
launched from the app follow the rule of §6 (`<label>_y<years>_s<seed>`, then `_b`, `_c`… if
the id exists).

### 4.2 `meta.json` additions and `summary.json`
`meta.json` gets three new fields, written by `src/lifesim/__main__.py` (not by `World`, which
stays pure): `commit` (output of `git rev-parse HEAD`, or `null`), `dirty` (true when
`git status --porcelain` is not empty) and `created` (ISO date and time).

`analysis/summary.py` — `python analysis/summary.py runs/<run_id>` writes `summary.json`.
Start from `analysis/compare.py::outcomes`, which already computes about half of this.
All values are over the window after burn-in (`config/app.yaml`), `null` when not computable.

| key | definition |
|---|---|
| `burn_years`, `window_years` | the window used |
| `pop_final`, `pop_mean` | from `daily.pop` |
| `growth_rate` | slope of ln(pop) per year |
| `births_per_year`, `deaths_per_year`, `starvation_share` | from `daily`; starvation deaths / deaths |
| `mean_H`, `share_H_below_half` | happiness: daily mean; share of adult person-years with `H_mean` < 0.5 |
| `hunger_share` | share of person-years with `hunger_mean` > 0.5 |
| `mean_effort` | workers 18–64 |
| `median_lambda` | median `lambda_mean` over adults (the median, not the mean: F-001) |
| `food_share` | food / (food + comfort) household spending |
| `gini_money`, `gini_wealth` | mean over years of the yearly Gini of `money_pc`, and of `money_pc + K_pc` |
| `top10_share` | share of total `money_pc + K_pc` held by the richest 10 % of people |
| `rank_corr_parent_child`, `lambda2`, `n_pairs` | from `load.mobility_pairs`, 5×5 quintile matrix |
| `edu_share` | share of adults 25+ with `edu` ≥ 1 |
| `mean_p_food` | mean food price |
| `invariant_errors`, `runtime_s`, `years`, `n0`, `seed`, `version`, `commit`, `dirty` | copied from `meta.json` |
| `logs_deleted` | true when the parquet files were deleted and only the summary remains |

Confidence intervals, the life table, hypothesis verdicts and z-scores against the baseline
are described in `REPORTING.md` and come later; `summary.json` must tolerate new keys.

### 4.3 The catalog (`app/catalog.py`)
No state is stored on disk: everything comes from the run folders, so a folder copied in by hand
just appears. Every request looks at the folders (one listing each: names, sizes and times of the
files), but a run is **read** again only when a file in it changed, and the catalog is built again only
when a run, the default config, the model version or a bet changed. So a click costs the same with 3
runs or 300 (before 2026-12-22 every click read all of them: 3 to 10 seconds with 264 runs on the
owner's PC).
One request looks at the folders once. The answers of the scenes cover, years, people and findings stay
in memory (the last 16) until a run changes, and when a run is first shown the server prepares these four
in the background (`App.kept_scene`, `App.warm`).

1. **Scan** every `runs/<run_id>/` that has `config.yaml` and `meta.json`. Read `summary.json`
   if present. If it is missing and the logs exist, the run is listed with "summary missing"
   and a button that computes it (do not compute 80 summaries at startup).
2. **Config diff.** Flatten the run's config to `section.key: value` and compare with the
   flattened `config/default.yaml`, ignoring `sim.seed`. Keys absent from an old run's config
   are reported as "not in this run", not as differences.
3. **World key** = (`version`, canonical JSON of the flattened config without `sim.seed`).
4. **World label** = the diff in words, for example `family.tau = 0.3 · education.c1 = 0`,
   or "default" when the diff is empty. Use the symbol from `PARAMETERS.md` when one exists.
5. **Experiment key** = (`version`, `sim.years`, `sim.n0`, sorted names of the differing keys,
   excluding `sim.years` and `sim.n0`), for worlds with 1 to `max_knobs` differing keys.
   The default world of the same version, years and n0 is added to each experiment.
   Worlds with more differing keys are listed under "other worlds".
6. **Typical seed** of a world with at least 3 summarised runs: for each numeric observable
   of §4.2 (not the copied `meta` fields), compute the z-score of each run across the world's
   runs; the typical run minimises the sum of squared z-scores (observables with zero spread
   or nulls are skipped). With fewer than 3 runs: the lowest seed.
7. **Comparable** = `version` equals the current `sim.VERSION`. The app shows only comparable
   runs. Older ones are listed in one line ("12 runs from older model versions, 1.4 GB") with
   a button that sends them to the trash: the owner does not keep old runs (2026-12-03).

---

## 5. API

All under `/api`. Errors are `{"error": "plain sentence"}` with a 4xx status.

| Method and path | Returns or does |
|---|---|
| `GET /catalog` | experiments → worlds → runs, each run with its summary, flags (`logs_deleted`, `comparable`, `typical`), disk size |
| `POST /runs/<id>/summarise` | computes `summary.json` |
| `GET /runs/<id>/overview` | yearly series for the run page: population, mean H, Gini, food price (one point per year, from `daily` and `yearly`) |
| `GET /runs/<id>/person/<pid>` | name, dates, traits, yearly path (wealth rank, H, effort, skill, edu), events, the text of `biography.story` |
| `GET /runs/<id>/family/<pid>` | the river data of §9.3 for the founder line containing `pid` |
| `GET /runs/<id>/casting` | the notable families and people of §9.3 |
| `GET /api/gazette?run=<id>[&issue=<k>]` | the issue list, or one issue (§9.4) |
| `GET /runs/<id>/newborns?year=<y>&draw=<k>` and `POST /runs/<id>/newborns/reveal` | §9.7 |
| `GET /chapters` | chapters, their objects, lists and panels, from `config/chapters.yaml` |
| `GET /scene/<chapter>?run=<id>&year=<y>` | what stands on the island in that chapter (§8.6) |
| `GET /panel/<panel_id>?run=<id>&topic=<t>&…` | the shapes of one panel (§8.3); the generic route used by every sheet and room |
| `GET /runs/<id>/insights` | the run's insight cards; `POST /runs/<id>/analyse` rewrites them |
| `GET /model/graph` | notions and edges of the meadow (§9.2) |
| `GET /model/notions/<name>` | equation, text, parameters, sliders |
| `POST /model/curve` | body: notion, slider values, optional `run_id` → the series to draw |
| `GET /atlas?experiment=<key>&outcome=<key>` | map or line of worlds with mean and spread over seeds (§9.5) |
| `GET /bets`, `POST /bets`, `POST /bets/<id>/reveal` | §9.6 |
| `GET /params` | the launch form: sections, keys, default values, types, help text |
| `POST /jobs` | queue runs (§6); `GET /jobs` lists them with progress; `POST /jobs/<id>/cancel`; `POST /jobs/resume` |
| `POST /jobs/preview` | same body as `POST /jobs`, queues nothing: the runs it would make (ids, world labels), the estimate, or the validation error (the form's live label) |
| `POST /runs/<id>/delete` | body `{"mode": "logs" \| "all"}` (§7) |
| `POST /runs/delete` | bulk: body `{"mode": …, "runs": [ids]}` or `{"mode": …, "group": "scratch" \| "older"}` (§7) |
| `GET /trash`, `POST /trash/<name>/restore`, `POST /trash/empty` | §7 |

`runstore.py` keeps at most `server.open_runs` `Run` objects in memory and writes each panel's
derived JSON to `runs/<id>/app_cache/<panel>-<key>.json`, so the second visit is instant.
The cache file name includes the app's cache version constant; bump it when a panel's output changes.

---

## 6. Launching runs

### The form (`GET /params`)
Built from `config/default.yaml`: one group per section, one field per key, the current
default as the value, the YAML inline comment as help text (parse the file's lines for
`key: value  # comment`; do not hand-write a second list). Field type follows the type of the
default (bool → switch, number → number box, string → text, or a select for the known enums
`founders.mode`, `family.birth_mode`, `love.mode`). A field that differs from the default is
highlighted, and the form shows the resulting world label live.

The owner chooses:
- **Label** (optional; default = generated from the diff).
- **Seeds**: a list, default `jobs.seeds` = `42, 7, 11` (the project's convention so far) or
  "n seeds from 1".
- **Years** and **N₀** (these are `sim.years` and `sim.n0`), default `jobs.years` = 300 and
  N₀ = 1,000 (owner, 2026-12-04: a new world compares directly with the reference worlds; three
  seeds build side by side in about 20 minutes and take about 165 MB).
- Optionally **sweep** one or two fields: give a list of values for each. The app queues the
  cartesian product × seeds. This is how an experiment for the Atlas is created.

Before confirming, the form shows the number of runs, the **estimated time** and the
**estimated disk use**. Estimate from the catalog: median of `runtime_s / (years × n0)` and of
`bytes / (years × n0)` over summarised runs of the current version, times the new
years × n0, with time divided by `min(max_workers, number of runs)`. With no reference run,
use 3.8 s and 180 kB per (year × 1000 people) (fstable_s42: 1,141 s and 51 MB for 300 years,
population about 1,400).

If the working tree is dirty the form says so in one line ("the code has uncommitted changes;
these runs cannot be reproduced exactly later") and still allows the launch.

### The queue (`app/jobs.py`)
- One job = one run = one subprocess:
  `python -m lifesim run --config config/default.yaml --seed S --years Y --n0 N --set k=v … --out runs/_running/<job_id>`
  with `PYTHONPATH=src`. Use `sys.executable`. Never run the simulation inside the server process.
- At most `jobs.max_workers` subprocesses at once; the rest wait.
- **Progress**: the CLI prints `  year  N  pop  P` every 10 simulated years; a reader thread
  parses these lines. Progress = year / years. Also keep the last 50 lines of output for the
  job's detail view.
- **Success** (exit code 0): rename `runs/_running/<job_id>` to `runs/<run_id>`, then a second
  subprocess computes the summary and the digest (`analysis/summary.py`, then
  `analysis/digest.py`, which also writes the insights), so the run opens in every chapter as soon
  as its roof is on (owner, 2026-12-04). Then refresh the catalog.
- **Run id**: the world's short label made safe for a folder (letters, digits, `.`, `-`, `_`;
  `default` for the default world, a knob as `<last key part><value>`, e.g. `tau0.7`), then
  `_y<years>_s<seed>`, e.g. `default_y300_s42`; if the folder exists, `_b`, `_c`… is added.
- **States** of a job: `queued`, `running` (progress = year / years), `digesting`, `done`,
  `failed`, `cancelled`, `interrupted`. A house shows them (§9.1).
- **Failure** (non-zero exit, for example a broken invariant): keep the folder as
  `runs/<run_id>` (the CLI already writes the logs for debugging), mark the job failed with
  the last output lines. The run shows in the catalog with a "failed" flag.
- **Cancel**: terminate the subprocess, remove its `_running` folder.
- `runs/_jobs.json` is rewritten at every state change. At server start, jobs marked
  running are marked "interrupted" and their `_running` folders removed; pending jobs are
  **not** restarted automatically (the owner presses "resume queue", which also queues the
  interrupted jobs again; a new launch resumes the queue too). A job that was `digesting` keeps
  its run, which is listed with "summary missing", and is marked "interrupted".
- A failed run's folder also gets `failed.json` (exit code and last lines), and a `meta.json`
  with an `error` field when the CLI died before writing one, so the catalog lists it as failed.
- Parameter validation happens before queueing: unknown key → error (same rule as
  `config.set_value`), value of the wrong type → error.

---

## 7. Deleting runs

- **Two modes.** `logs`: remove the parquet files, `digest/`, `report/`, `replay.html`, `sea.html` and
  `app_cache/`; keep `config.yaml`, `meta.json`, `summary.json` and set `logs_deleted: true`
  (the summary is computed first if it is missing; the digest goes too, since The years cannot
  open the run without its logs anyway).
  The run still counts in the Atlas and the bets but cannot be opened in The years or The people.
  `all`: remove the run entirely. The dialog offers both; `logs` is preselected.
- **Trash.** Nothing is erased at once. Deleted files are moved to
  `runs/_trash/<run_id>__<timestamp>/` (same structure, plus a small `_trash.json`: mode, run
  id, date, size; a `logs` deletion also keeps the summary as it was). `restore` moves them back
  (for a `logs` deletion, it merges the files back and puts the summary back as it was, so the
  flag is cleared and every file is identical); it refuses when the target is in the way. `empty` erases the trash
  for good, after a confirmation that states the number of runs and the size.
- No protection rule: a finding records the commit, seed and config, which is enough to run
  it again.
- Bulk actions in A new world: select several runs, or "all scratch runs", "all runs of an
  older model version".
- A new world shows disk use per run, per world, in the trash, and in total.

---

## 8. Chapters, panels and the data contract (D-017 for the content, D-018 for the form)

### 8.1 Chapters
The chapters, their questions and what the island shows are in `app/LAYOUT.md` §1 and §4. This
file only adds what each chapter needs from the data:

| Chapter | Works on | Needs full logs | Panels (§8.3) |
|---|---|---|---|
| The story so far | the current world's typical seed | no (summary, digest) | – |
| The rules | the model; optionally one run for real people | optional | T1–T9 |
| A new world | all runs, worlds, experiments | no (summaries) | R1–R4, B8, B9 |
| The years | one run; a second world to compare | no (digest) | B1–B7 |
| The people | one run | yes | Z1–Z9 |
| The findings | one run (later: one world) | no (digest) | P1–P3, P5–P8 |
| The next bet | one experiment, or one run | G2: yes | G1–G3 |
| My workbench | anything pinned | as its panels | P4 |

The **current world** (and the seed in use) follows the owner from chapter to chapter and is
kept in `localStorage`, with the **current year**. When a chapter needs one run it uses the
**typical seed** of the current world unless the owner picked another. If that run's logs were
deleted, it says so and offers the nearest seed that still has logs, or "launch this run again".

### 8.2 `config/chapters.yaml`: which object opens which panel
A chapter never shows all its panels at once. Panels are reached from **objects** on the
island (a hut, a place, a flag, a person), from the chapter's **plain list** (its notice
board), or from a **room**. That mapping is data, not code:

```yaml
years:
  objects:
    - {kind: bakery,   notion: food_price, opens: {depth: sheet, panel: B2}}
    - {kind: manor,    notion: inequality, opens: {depth: sheet, panel: B2, also: [B5]}}
  list:                       # the notice board: everything, by topic
    - {title: "Every series",    panel: B2, per: notion}
    - {title: "Distributions",   panel: B3, per: notion}
  timebar: {compare: [B8, B9]}
```
- Regrouping or adding a shortcut = editing this file. The address is
  `#/<chapter>?run=<id>&year=<y>&open=<object or panel>` so any state can be bookmarked.
- A test checks that every panel id in the file exists, and that every built panel is reachable
  from at least one object, list or room.
- **Topics** (Money, Body, Mind, Family, Learning, Genes; §8.4) colour huts, sheets and chips
  and filter the lists.
- **Later** (not chosen yet, not built): T4 two-knob map (the Atlas map of A new world covers it, M16). T9 which knobs matter is M17 (§9.11).

### 8.3 The panels
Each panel is one Python function `panel(ctx) → list of shapes` in `app/panels/<chapter>.py`
(`ctx` = run or world, year range, topic, panel options). The page only draws shapes (§8.5). **Where each panel is reached** (which object, list or room) is in `app/LAYOUT.md` §4. The letters come from the first plan: T = The rules, B = The years, Z = The people, P = The findings, R = A new world, G = The next bet.

| id | Panel | What it shows | Data | Spec |
|---|---|---|---|---|
| T1 | Influence map | notions as nodes, arrows = what feeds what (registry inputs/outputs, checked against each system's READS/WRITES) | registry | §9.2 |
| T2 | Notion sheet | equation, each term explained on hover, why that shape, steady states and limits, link to MODEL.md | registry | §9.2 |
| T3 | Parameter workbench | one slider per parameter and state input; the curve is recomputed by the model's own function | registry + model | §9.2 |
| T5 | Ripple | move one parameter, see every downstream notion shift along the arrows: the meadow's paths pulse downstream and the huts show ↑ or ↓ | registry `ripple` measures + the run's typical person | MODEL C7, §9.10 |
| T6 | One household in a test tube | the owner builds a household; the real engine runs it alone a few years at a fixed food price; its pegs live day by day in a house at the meadow's edge, with daily curves of hunger, fatigue, money, H | the engine (`founders.mode: household`, frozen market) | MODEL C8, §9.10 |
| T7 | Theory vs runs | a formula's prediction drawn under what the runs of the current world did (neutral gene variance V* = N_e μ σ_m², Malthus N*, Gompertz survival) | registry `prediction` + runs | MODEL C6, §9.10 |
| B1 | Run overview | population, births and deaths, food price, Gini, mean H, λ₂ by year | daily, yearly | §9.1 |
| B2 | Notion panels over time | for each notion, its logged columns: median and 10–90 % band by year | registry `columns` | — |
| B3 | Distributions moving | histogram of any column as one strip per year | yearly | — |
| B4 | By class / age / sex, and by generation | any series split by wealth fifth, age group or sex; generation is its own board (x = generation, lifetime means), in P7's room (owner, 2026-12-04) | yearly | ANALYSIS M10 |
| B5 | Mobility | parent → child quintile matrix, λ₂ and −1/ln λ₂, per era | `load.mobility_pairs` | — |
| B6 | Village replay | the existing `replay.html` | existing | — |
| B7 | The Gazette | a front page per decade, headlines chosen by rules | detectors | §9.4 |
| B8 | Seeds of one world | each headline number: band over the world's seeds | summaries | — |
| B10 | Lenses | the year's people on three islets per measure, bridges counting who crossed, a followed person's trail and story | `digest/lenses.parquet`, the sample | ANALYSIS.md (Lenses) |
| B9 | Atlas | experiment: line with band (1 knob) or heat map (2 knobs) | summaries | §9.5 |
| Z1 | Family tree with genes | tree; each person shows 7 trait bars and, per gene, which parent it was copied from (or mutated) | yearly, genome columns | — |
| Z2 | Breeding bench | pick two parents (real or made up): distribution of their children's genomes by the model's own inheritance function; then people of the run with similar traits and what their lives were | genome function + run | — |
| Z3 | Family river | x = year, y = wealth rank, colour = H, strands split when children leave | yearly | §9.3 |
| Z4 | A life | needs, money, H, effort over the life, events, the told story | person rows + events | §9.3 (person panel) |
| Z5 | A household's year | where the money went (food, comfort, savings, children, gifts), λ, who worked how much | `yearly.parquet` (new household columns) | MODEL A9.1, §9.3 |
| Z6 | Gene through a lineage | carriers of one founder's gene copies over time | genome + lineage | — |
| Z7 | Casting | families and people picked by detectors, each with why | insights | §9.3 |
| Z8 | Two fates | two people or families with similar starts and different ends, aligned by age | yearly | — |
| Z9 | Search | anyone by name or id | names | §9.3 |
| P1 | Gene fate board | each gene's mean against the drift funnel, z-score, Price split selection / transmission, and the joint selection gradients (surviving children regressed on all genes at once, Lande–Arnold) | `analysis/evolution.py` | MODEL C1 |
| P2 | Fitness landscape | surviving children against each trait (binned), per era; 2-trait map | yearly + births | — |
| P3 | Winners by criterion | characters with most descendants vs most wealth vs most happiness | yearly | MODEL C5.5 |
| P4 | Relation explorer | any two columns → binned curve or scatter, any years or group | yearly | — |
| P5 | Insight feed | all insight cards of the run, best first, each linking to its view | insights | §8.5 |
| P6 | Hypothesis board | predictions of ANALYSIS.md and MODEL.md C5, A11 with status: supported / refuted / undecided / not testable yet (MODEL.md C5.6) | detectors | REPORTING.md |
| P7 | Emerging customs | trends over generations: assortative mating, birth spacing, who does the care, inheritance size | detectors | — |
| P8 | Personality map | an outcome over two chosen traits (6 × 6 map) and each trait by thirds; no PCA: the traits are independent (owner, 2026-12-04) | yearly | ANALYSIS M10 |
| R1–R4 | Library, run card, launch, delete | | catalog | §4, §6, §7, §9.1 |
| G1–G3 | Betting Book, Adopt a Newborn, Twin Worlds | | | §9.6–§9.8 |

### 8.4 Notions and topics
Every notion is seen in four chapters (owner, 2026-12-03): its rule (The rules), its series (The years), its place in a life (The people), what it explains (The findings). Each notion has one topic; a topic has one colour (`app/DESIGN.md` §2.4b).

| Topic | Notions (MODEL.md) |
|---|---|
| Money | money value λ & spending (A5), wage (A6), security & savings (A4), inequality & mobility (derived) |
| Body | hunger & food (A3), fatigue & rest (A3), mortality (A7), food price & Malthus (A10) |
| Mind | happiness (A4), comfort & aspiration (A3–A4) |
| Family | love market (A11), children & care (A12), gifts & bequests (A13) |
| Learning | work effort (A6), skill (A6), school (A14) |
| Genes | genome & traits (A2) |

"Inequality & mobility" has no system of its own: its Theory sheet is the Markov-chain math of
ANALYSIS.md (mobility matrix, λ₂), not a rule.

### 8.5 Staying generic: registry, insights, shapes
The owner does not want to change the app each time a run changes. Rule: **the app never
knows anything specific to a run.** It reads three things.

1. **Notion registry** (`app/notions.py`, owner's choice 3a): structured facts only, per
   notion `id, title, topic, model_section, equation (LaTeX), params [config keys], inputs,
   outputs, curve(cfg, sliders)`, optional `prediction(cfg)` for T7, `columns` (logged columns
   that belong to it, for B2/B3/B4/P4), `terms` (for each symbol of the equation, the one
   sentence the teacher says; taken from the term list of the `MODEL.md` section, which is
   added there first when missing), and `cells {T, B, Z, P}` (one line per chapter, used as
   the tooltip of the notion's hut, place or list row).
   **No explanation is copied:** the sheet (T2) shows the text of the `model_section` read
   from `MODEL.md` at request time, so the words live in one place. `curve` calls the
   system's own pure function. New notion or new logged variable = one registry entry.
   **A rule's schoolroom is generated from its entry, never built by hand.** Slider curves are
   asked from the server while the slider moves (one request after each short pause): each model
   function answers in milliseconds, so no grid is precomputed (owner's choice, M3).
2. **Insights** (`runs/<id>/digest/insights.json`), written after each run by `analysis/digest.py`,
   which runs every detector of `analysis/detectors/` (one module per detector). A card is
   `{id, detector, detector_version, title, text, why, score, notions, lens, shape, data,
   links}`; `why` says in one line how it was selected; `score` ∈ [0, 1] orders the feed.
   New detector = new cards, no app change. The run card has a "re-analyse" button, and the
   job queue runs `summary.py` then `digest.py` after each run.
   **First and main detectors: the hypothesis tests.** Each prediction of `ANALYSIS.md`
   (1–9) and `MODEL.md` C5 (1–6) becomes one function returning a verdict (supported /
   refuted / not testable in this run), an effect size, its size against drift and, when a
   world has several seeds, against the seed spread, and a shape to draw it (P6, and P5 for
   the strongest). Start with C5 (evolution), then ANALYSIS 1 and 5. Then: the casting
   finders of `analysis/stories.py` (Z7), records and Gazette rules (B7), correlations that
   changed over generations (P7). All of this is written by `digest.py` (§1).
3. **Shapes** (`app/static/lib/shapes.js`): the only drawing code for data, on top of
   `toy.js`: `curve_sliders`, `line_band`, `strip_hist` (the breeding bench), `distBoard` (B3,
   a column's distribution year after year), `heatmap`, `binned_scatter`,
   `tree`, `river`, `life_timeline`, `table`, `text_card`. Every panel and every insight card
   is a list of these. A truly new kind of picture is the only reason to add app code.

So: other parameters, longer runs → no change. A new notion or variable → a registry entry
(and maybe a detector). A new kind of picture → one new shape.

---

### 8.6 Scenes: what the server tells the island
A chapter's stage is drawn by its module in `static/chapters/` from one small JSON,
`GET /scene/<chapter>?run=<id>&year=<y>` (built by `app/scenes.py` from `chapters.yaml`, the
catalog, the summary and the digest). **The server says what exists and what it means; the
page decides how it stands and moves.**

```json
{"context": {"world": "default", "seed": 42, "year": 180, "years": 300},
 "status":  "2 140 people, Gini 0.44",
 "objects": [{"id": "bakery", "kind": "bakery", "label": "The bakery",
              "tip": "the price of bread", "value": 0.61,
              "opens": {"depth": "sheet", "panel": "B2", "args": {"notion": "food_price"}}}],
 "lists":   [{"title": "Every series", "items": [{"label": "Wage", "opens": {"panel": "B2", "args": {"notion": "wage"}}}]}]}
```
- `kind` is one of the object kinds `toy.js` can draw; an unknown kind is listed on the notice
  board only. `value` (0..1 or a number with its unit) is what the object shows on itself
  (house size, flag colour, progress of a house being built).
- Per chapter: **rules** → one hut per notion and the edges; **worlds** → islets (worlds), their
  houses (runs) with progress, the empty plot; **years** → places, the village's counts for the
  year (houses by size, people, graves) from the digest; **people** → the sample of people alive
  that year (id, name, family, age, needs), and for the roots a laid-out lineage (positions by
  birth year computed in Python); **findings** → the findings with verdict and a location hint
  (a place or a notion); **bets** → open and revealed bets.
- Positions on the island are computed in the page from stable ids (the same world always
  looks the same), except the family roots, whose layout comes from the server.
- The exact fields of each scene are fixed at the start of that chapter's milestone.

---

## 9. Detailed specs of some panels

Written for the first plan and still valid for **content and rules** (what is computed, what
"done" means). **How each one is shown and reached is in `app/LAYOUT.md` §4**; where a sentence
below describes a page layout, LAYOUT.md wins. Each spec is completed at the start of its milestone.

### 9.1 A new world: the catalog and the run card (R1, R2)
The catalog as a tree: experiments → worlds → runs, then "other worlds", "scratch", "older
model versions". Per world: label, number of seeds, mean ± spread of four headline numbers
(population, Gini of wealth, mean happiness, λ₂). Per run: seed, years, date, size, flags,
buttons (open, delete). Buttons: "New run", "Trash". A click on a world makes it the
current world; a click on a run opens its page: identity card (version, commit, config diff),
the overview series, and links to the chapters. No links to the old views (`report.html`,
`sea.html`): the app replaces them and M10 deletes them (owner, 2026-12-04).

**M9 spec (owner, 2026-12-04).** What A new world shows and does (`app/LAYOUT.md` §2, the
reference mockup's sea of worlds):
- **Scene `worlds`** (`GET /api/scene/worlds`): `context`, `status` ("4 worlds · 2 being built ·
  230 MB"), and `worlds`: one per catalog world `{id, label, experiment, knobs, current,
  n_seeds, headline: {key: {mean, sd, n}}, bytes, runs: [{id, seed, state, progress, failed,
  logs_deleted}]}` (a run being built is a job of the queue, with its state and progress);
  `plot` (the empty plot), `trash` `{n, bytes}`, `idle_builders` = `max_workers` − running jobs.
  Islets of one experiment stand in a row ordered by the knob's value (the Atlas comes in M11);
  positions are computed in the page from stable ids. Scratch and older-version worlds are
  listed in the notice board only.
- **A world's sign and sheet (R2)** give the four headline numbers `catalog.headline`
  (population, Gini of wealth, mean happiness, λ₂: kept by the owner, 2026-12-04) as mean ±
  sd over seeds, its seeds with their state, "Enter this world" (makes it the current world:
  every chapter then opens its typical seed), "Move to trash".
- **A house per run (R3):** walls rise with progress, scaffolding and pegs carrying logs while
  `running`, a pause sign while `queued`, the roof goes on during `digesting` and is finished
  at `done`; a cracked wall = `failed` (its sheet shows the last 50 lines); `cancelled` and
  `interrupted` houses are removed. Idle builders fish from the shore.
- **The empty plot** opens the launch form (§6, a plain form in a sheet): defaults, sweeps,
  the live world label, the estimate, the dirty-tree warning, "Build".
- **Trash (R4):** a crate on the shore; its sheet lists the trashed runs with size, "Restore"
  and "Empty the trash" (confirmation with number and size). The delete dialog offers `logs`
  (preselected) or `all`, for a run, a world, "all scratch runs" or "all runs of an older
  model version".
- **Routes** (§5): `/catalog`, `/params`, `/jobs` (GET, POST), `/jobs/<id>/cancel`,
  `/jobs/resume`, `/runs/<id>/delete`, `/trash`, `/trash/<name>/restore`, `/trash/empty`,
  `/scene/worlds`. Every path is checked against the runs folder (no `..`, no slash in an id).

**Done when:**
- the catalog lists the existing runs grouped into worlds in under 2 s; the sea shows one islet
  per world, one house per seed, the current world flagged, and the headline numbers;
- a launch from the form with 2 years and N₀ = 100 builds a house whose walls rise, then gets
  its roof once the summary and digest exist, and opens in The years and The people;
- a sweep of one knob over two values × two seeds queues 4 runs and draws two islets in a row;
- cancel removes the job's folder; a failed run shows its last lines; after a server restart a
  running job is `interrupted` and the queue waits for "resume";
- delete `logs` then restore gives back identical files; delete `all` moves the folder to the
  trash; emptying the trash frees the stated size;
- tests green (§11: the real engine for 2 years with `--n0 100` in a temporary folder, never
  the real `runs/`); the page compared with the mockup at 1000 and 1400 px.

### 9.2 The rules: registry, curves and edges (T1–T3, T8)
A clickable influence map of the notions; a side panel with the
equation, what feeds the notion, what it feeds, its parameters with their values, and a
workbench: sliders that redraw the curve.

- **Notions registry** (`app/notions.py`): one entry per notion with `id`, `title`, the
  `MODEL.md` section, the equation as text, a two-sentence explanation ("what each term means,
  why that shape" — copy it from `MODEL.md`, do not invent), the config keys involved, the
  inputs and outputs (other notions), and a `curve(cfg, sliders) → series` function.
  First list: hunger/food (A3), fatigue (A3), comfort and aspiration (A4), security (A4),
  happiness (A4), shadow price λ and spending (A5), wage (A6), skill (A6), effort (A6),
  mortality (A7), food price (A10), attraction (A11), birth decision (A12), care (A12),
  gifts and bequests (A13), school decision (A14).
- **Curves call the model**: `systems.labor.effort_utilities` and `fatigue_star`,
  `systems.happiness.satisfactions` and `happiness`, `systems.weights.security_satisfaction`
  and `need_weights`, `systems.spending.solve`, `systems.market.food_price`,
  `systems.mortality.hazard`, `systems.births.birth_utility_terms` and `birth_probability`,
  `systems.education.enrol_utility` and `pass_probability`, `systems.pairing.attraction`.
  Since M6 also `systems.labor.wage`, `skill_rate` and `skill_star`, `systems.needs.hunger_rise`
  and `hunger_fed`, `systems.spending.one_household`, `systems.lifecycle.leaving_gift`: the
  systems themselves call them.
- **Edges** come from the registry's inputs and outputs. A test checks them against the
  `READS:` / `WRITES:` lines in each system's docstring: every state variable a notion's
  system reads must be explained by an incoming edge or be listed as "context" in the entry.
- **Sliders change a copy of the config** (one slider per config key of the notion, range
  from half to double the default unless the registry says otherwise) plus the notion's state
  inputs (λ, skill, age, traits…). They never write to `config/default.yaml`.
  A button "launch a world with these values" opens the launch form prefilled.
- **"Put a person on the bench"**: choose a person of the current run (search by name or id,
  or "random adult"); the sliders jump to that person's values in a chosen year, and the
  curve shows where the person's actual choice sits. This reuses what `life_v2.py` does.
- **Sensitivity** (after the Atlas exists): the panel lists, for each parameter of the notion
  with an experiment in the catalog, the measured change of the headline outcomes.

**Done when:** every notion in the list has a panel; the effort curve for a person matches
`effort_utilities` called directly (test); moving λ up moves the chosen effort up.

### 9.3 The people: names, family river, person, casting (Z3, Z4, Z7, Z9)


- **Names** (`analysis/names.py`): deterministic, no storage. First name: from a list of at
  least 200 per sex, index = hash(run seed, person id). Surname: each founder gets one from a
  list of at least 400 (index by founder id, a numeric suffix if the list runs out); a child
  takes the surname of its founder lineage (the father's line, else the mother's;
  `analysis/names.py`). Names are labels
  only and never enter the model. `biography.name` gains the name in front of the id.
- **The river** for one family = a founder (or founding couple) and all descendants, through
  sons and daughters. x = year; y = wealth rank that year (`Run.wealth_rank`, the within-year
  rank of `money_pc`; offer `money_pc + K_pc` as an option); a person's strand starts at
  birth inside the parents' household, so it leaves the parent's strand visibly when the
  child leaves home; colour = `H_mean`; a dot at death; a ring where a partner joins, with
  the partner's name and family (click to jump to that family). Families can exceed 200
  people after 300 years: draw at most the 60 strands of the selected person's ancestors and
  descendants in full, the rest thin and grey, and let the owner pick the generation depth.
- **Click a strand** → the person panel: name, dates, traits in words (`biography.traits_in_words`),
  start and end class, children, and the narrated life (`biography.story`), with a link to
  The rules with this person on the bench (the report's "Une vie racontée" page is retired in M8).
- **Casting** (`GET /casting`): extend `analysis/stories.py` (which already finds the largest
  rise, the richest dynasty, the happiest, unhappiest and longest lives) with family-level
  finders, each returning a family, a caption, and the numbers behind it:
  the fall (largest drop of a lineage's mean rank over 2 generations), the climb (the
  reverse), the floor (most generations never leaving the bottom fifth), the ceiling (same at
  the top), the biggest family (most living descendants at the end), the spread gene (the
  founder whose gene variant is most over-represented at the end compared with drift,
  reusing `analysis/evolution.py`), the extinct line, the longest couple.
  Each card says how the family was selected, in one line.
- **The casting, exactly (M8).** Two kinds of family. A **line** ℓ(i) is the founder reached
  through the father, else the mother (the surname line, as for the names); its generation is
  g(i) = 0 for the founder, g(parent on the line) + 1 otherwise. A **founder's family** D_f is f
  and every descendant of f through sons and daughters. A person's **adult rank** r_i is their
  mean within-year wealth rank (of `money_pc`) over the ages `mobility.adult_ages` (35–45), as in
  the mobility pairs; a line's rank in generation g is R_ℓ(g) = mean of r_i over its members of
  generation g who have one, kept only when at least `people.casting.min_members` (3) do.
  - *The fall*: the (ℓ, g) with the largest R_ℓ(g) − R_ℓ(g + 2); *the climb*: the largest
    R_ℓ(g + 2) − R_ℓ(g). *The floor*: the line with the longest run of consecutive generations
    with R_ℓ(g) < 0.2 (the bottom fifth); *the ceiling*: the same with R_ℓ(g) ≥ 0.8. Ties: the
    line with more members, then the smaller founder id.
  - *The biggest family*: the f with most living descendants at the end, |{i ∈ D_f alive}|.
    *The extinct line*: among the f with no descendant alive at the end, the one with most
    descendants ever.
  - *The spread gene*: for founder f and trait gene k, c_fk = number of people alive at the end
    who carry f's value of gene k exactly (an exact copy, as in the gene thread of ANALYSIS.md).
    Every founder starts with one copy among N₀, frequency p₀ = 1/N₀; under neutral drift the
    end frequency p has mean p₀ (less with mutation) and variance
    V = p₀(1 − p₀)(1 − Π_t (1 − 1/N_t)), with N_t the people alive at the start of each
    generation of `digest.gen_years` (30) years (Wright–Fisher, haploid: each gene is copied
    from one parent). The card is the (f, k) with the largest z = (c_fk / N_end − p₀) / √V;
    since p₀ and V are the same for every founder, it is also the largest c_fk.
  - *The longest couple*: the woman and man who are each other's partner in the most yearly
    snapshots. The person finders already in `stories.py` stay (rags to riches, richest dynasty,
    happiest, unhappiest and longest life).
  - A card is `{id, chip, kind: line | family | gene | couple | person, pid (the person a chip
    opens: the line's or family's youngest member alive at the end, else its founder), how (one
    line: how it was chosen), caption, numbers: [[label, value]], n (people lit)}`. The people it
    lights on the island: the line's members, the founder's family, the gene's carriers, the
    couple, the person.
- Search box: by name or id, anywhere in the run.

**M8 spec (owner, 2026-12-04).** The math of the roots, the gene thread and two fates is in
`docs/ANALYSIS.md` ("The people: ancestry, roots and gene threads"); the sample and the roots'
size are decided in §12.

- **Modules.** `analysis/names.py` (above); `analysis/ancestry.py`: pure functions on the
  parent arrays (`slots(pid, depth)`, `bundles(pid, depth)`, `founder_shares(pid)`,
  `gene_thread(pid, k)`), each tested on a hand-drawn family of about
  twelve people (a folded line included); `analysis/fates.py`: `alike_pairs(...)` (two
  fates, Z8), tested on a small table; `analysis/stories.py` gains the family finders
  above. Nothing new in the digest: everything is computed on request from `yearly.parquet`,
  `events.parquet` and the digest's `lenses_*` and `people.parquet`, and cached
  (`app_cache/`).
- **Scene `people`** (`GET /scene/people?run=&year=`): `context`, `status` ("134 people of
  1,312 · 1 in 10 households"), and `people`: one entry per member of the sample alive that
  year, `{id, name, sex, age, hh, family (founder line, for the colour), H, hunger (the year's
  mean, drawn with the peg states of `DESIGN.md` §5 as in the lenses), cast: [casting ids that
  match]}`, plus
  `homes` as in the years scene. Positions are the years scene's (same homes, same spots).
  To scrub the year without asking the server again, the scene also carries every year as the
  years scene does (`timeline`, `homes` per year, the Village's `lens` slots) and `sample`: the
  static facts of every person of the sample (`{id: [sex, birth, last, name, family, cast]}`).
- **The three bubbles** of a person in hand (LAYOUT.md "The people"), from their yearly row:
  food = the year's mean hunger h (clipped to 1); work = the year's mean effort e; comfort =
  1 − s_c(κ, a), the comfort need of the model's own function (MODEL.md A4,
  `happiness.satisfactions`) at the household's possessions per member κ = `K_pc` and its
  aspiration a. (The household's comfort *spending* is a flow per year while the aspiration is a
  level of possessions, so the stock κ is the one compared with it.) The bubble's fullness is
  the need, as in the mockup.
- **Routes.** `GET /runs/<id>/person/<pid>` (§5, plus `name`, `family`, `founders`: the n and
  top five shares), `GET /runs/<id>/roots/<pid>` (the layout below), `GET /runs/<id>/thread/<pid>?gene=<k>`
  (the list of `{id, year, from: mother|father, knot: bool}` down to the founder),
  `GET /runs/<id>/family/<pid>` (the river, §9.3), `GET /runs/<id>/casting`,
  `GET /runs/<id>/fates?a=<pid>&b=<pid>` (no ids: the first alike pair), `GET /runs/<id>/search?q=`
  (name prefix or id, at most 20 results).
- **Roots layout** (Python): faces `{id, name, slot: [g, s], x, birth}` for the 14 slots (a
  person in several slots once, with every slot listed), bundles `{b, n, x, birth, colour}`
  for the 16 next slots, children `{id, name}` (folded into "+n" past `people.roots_children`
  = 8), and the soil lines. x is the slot's position in a balanced binary tree (mother left),
  depth y is the birth year; the page only scales and draws. Thread and bundles use the same x.
- **Retired (M8)**: `analysis/pages/life_page.py`, `analysis/pages/life_v2.py` and `analysis/replay.py`
  (nothing in `app/` used `life_v2.py`; `rebuild_households` moved into `sea.py`; the report keeps two tabs).

**Done when:**
- the island of The people shows the sample of the chosen year from `/scene/people`; its
  caption gives the count and the rule; the year is the shared year;
- each casting chip lights its people (or says that its family has nobody in the sample
  that year) and its card says how it was chosen;
- picking someone up opens their life (Z4) with the name, story and board; the search finds
  anyone by name or id;
- lifting the island shows the roots of the picked person: 14 faces at most, ≤ 16 bundles
  whose n matches a count by hand on the test family, depth = birth year; clicking a face or a
  bundle refocuses; the keys ← → ↑ S Esc work;
- the gene chip draws one thread to a founder with its knots; on fstable_s42 the share of
  exact copies is 98 %;
- the family river (Z3) and two fates (Z8) open from the roots and the hand;
- the people's story sheet of The years (M7b) links to the life;
- tests green, the page compared with the mockup at 1000 and 1400 px.

**Done when:** on `runs/fstable_s42` (300 years) the casting returns in under 10 s the first time,
each family opens as a river, and every person's strand agrees with their yearly rows (test on
`analysis/fake_run.py` output: ranks, birth and death years).

**A household's year (Z5), approved by the owner on 2026-12-22.** The math is MODEL.md A9.1.

- **Log.** Seven new columns in `yearly.parquet`, the same for every member of a household, like
  `hh_income_year`: `hh_start_year` (m₀), `hh_inherited_year` (X), `hh_brought_year` (B),
  `hh_food_minors_year` (F_c), `hh_tuition_year` (T), `hh_given_year` (G), and `hh_minors` (minors in the home
  at the year's end). The model's version does not change, because no rule does: the runs on disk stay
  comparable.
- **Runs made before.** Their houses still open. They show earned, food and comfort, and say that the
  rest was not logged. Nothing is guessed.
- **The way in.** On the island of The people, a house can be pointed at (tooltip: the family, how many
  live there, saved or not) and clicked: you walk into its room. The life's sheet gets a pill, "Their house
  this year".
- **The room**, top to bottom:
  1. One sentence: "In year 10 the four of them earned 1,760 coins, spent 1,749 and kept 10 more than they
     started with."
  2. **The money board.** Two bars of the same length, one above the other. Top, what came in: had, earned,
     inherited, brought. Bottom, where it went: children's food, adults' food, comfort, school, given, kept.
     They have the same length because of A9.1. A thin slice is never widened: its number is written beside it.
  3. **Who did what.** Each member as a peg with their mean effort, care and daily wage.
  4. **What a coin was worth.** λ (`lambda_mean`) over the household's life, a peg at the shared year.
  5. **The house over the years.** The bottom bar as one strip per year of this household, as shares.
     Dragging the peg moves the shared year, and the whole room follows.
- **Routes.** `GET /runs/<id>/household/<hh>` returns every year of the household at once, so changing the
  year does not ask the server again.
- **Kit first.** The money board is a new shape in `shapes.js`, shown in the style guide in its own commit.

**Done when:** the balance holds in every household-year of a 300-year run; the daily and yearly
columns of before are bit-identical; a hand-made household (a couple, a child at school, a leaver) gives
the numbers computed by hand; every house of the sample opens in the browser without errors, in a new run
and in an old one; the page is compared at 1000 and 1400 px.

**Built (2026-12-22).** On 300 years, N0 = 1000, seed 42: 151,382 household-years, the largest imbalance 2e-11 coins;
every column of before identical in the four tables; `yearly.parquet` 36 → 39 MB. The 63 houses of year 250 open
in that run and in the same run made with the code of before.

### 9.4 The Gazette (B7) — M11
A small village newspaper, one issue per `gazette.years_per_issue` years (issue k covers the
years [k·10, k·10 + 10)). It is for **watching**: the stories of real people of the run, told
like a small-town paper. Nothing is invented: every name, number and year comes from the logs.

**An issue** has a masthead ("The Island Gazette", issue number, years), a **lead story** (big
headline + two or three sentences), **three or four short stories**, and **the numbers** box
(people alive at the end, births, deaths, deaths of hunger, Gini of wealth and its change,
mean happiness, food price, new diplomas). Under each headline, in small print, the rule
that chose it ("chosen because: the largest rise of a family in this decade").

**Rules.** Each rule is a small function `(run, year0, year1) → [candidate]`, a candidate =
`{rule, value, title, text, people, years}`; `value` is the rule's raw size (a rise in
fifths, a price, a number of deaths…). First rules:
the climb and the fall (a lineage's mean wealth fifth rises or falls by ≥ 2 within the
decade); rags to riches (a person born in the bottom fifth reaches the top fifth); records
(highest food price, population, Gini, births so far); a hungry year (most deaths of hunger
in one year); the largest inheritance and its heirs; the longest couple still together; the
oldest person dies; the first diploma of a family; the baby boom (most births of a decade).

**Choosing the page (the only math).** Values of different rules are not comparable, so a
candidate's **score** is its rank among the same rule's values over all issues of the run:

  score = (number of the rule's values over the run that are ≤ this value) / (their count)

(a percentile in (0, 1]; for a record rule, the size of the jump over the previous record).
The page takes the best candidate of each rule, sorts them by score (ties: the rule order in
the config), the first is the lead, the next `gazette.short_max` are short stories. An issue
with fewer than 3 candidates prints "A quiet decade" with the numbers box only.

**Tone.** Headlines from templates, playful and short, with the people's names
(`analysis/names.py`): "Rags to riches: Ada Moreau, born among the poorest, now among the
richest", "Bread at record price: 1.9 coins a day", "The Lefèvres tumble two rungs". Several
templates per rule, the choice seeded by (run seed, issue, rule) so it is stable. Every named
person is a link to The people (`person:<id>`). No language model is called.

**In the world (The years).**
- **The newspaper stand** at the square: a small kiosk; a pile of papers on it whose height
  grows with the issues printed up to the shown year.
- **The paper boy:** while Play runs, each time the year crosses a new issue a peg runs out
  of the stand along the island's edge, waving the paper; a small paper sign over him shows
  the lead headline for `gazette.boy_seconds` seconds. Off when reduced motion is asked: the
  sign alone appears.
- **The front page:** clicking the stand (or the boy) opens the sheet of the issue of the
  shown year: the page drawn as a newspaper (`toy` paper texture, columns), a strip of small
  papers to move between issues (moving sets the shared year to the issue's last year).
- **Time-lapse:** "Read through the years" flips the issues one after the other
  (`gazette.flip_seconds` each), moving the shared year and the village with them; any
  click stops it.

**Data.** `analysis/gazette.py` computes every issue of a run at once into
`digest/gazette.json` (cached; recomputed when the digest version changes);
`GET /api/gazette?run=<id>` returns the issue list (years, lead title) and
`GET /api/gazette?run=<id>&issue=<k>` one issue.

**Done when:** every issue of `runs/fstable_s42` (300 years) has a lead and at least two
short stories or says "A quiet decade" (at most 10 % of issues), the whole Gazette computes in
under 15 s the first time, every printed number is recomputed from the logs in tests for
three rules (on `analysis/fake_run.py` output), and the paper boy runs while Play crosses
decades.

### 9.5 The Atlas (B9)
What one rule does to the world, at a glance. Works on one experiment of the catalog. The math is in
`docs/ANALYSIS.md` ("The Atlas").

**M15 spec (owner, 2026-12-11): one knob.**
- **Where:** a telescope on the shore of A new world, there only when a one-knob experiment exists. Walk in: its room.
- **Experiments:** those of the catalog with one knob whose values are all numbers, the default world included. So never a
  scratch world, nor one of an older model version.
- **The board:** x = the knob's value, y = the outcome. A line through the worlds' means, a band (mean ± one sd over the
  seeds), one dot per seed. A world with fewer than `compare.min_seeds` finished seeds has a hatched mark: "too few seeds to
  trust". A world with no finished seed has no mark.
- **Outcomes:** every numeric key of `summary.json`, the headline ones first.
- **Click a world:** its headline numbers and "Enter this world" (the app then shows its typical seed). The same list stands
  as a table under the board.
- **Sealed worlds** (§9.6) are named, without a number, and cannot be entered.
- **How much the knob moves the world:** the span in seed spreads, beside what luck alone would give.
- **Tipping points**, with at least `atlas.tip_values` values: the steps where the mean moves by more than `atlas.tip_spreads` seed spreads.
- **Opens on** the one-knob experiment with the most worlds (then by name); maps come after the lines.
- **Route:** `GET /api/atlas?experiment=&outcome=` → `{experiments, experiment, knob, outcomes, outcome, topic, points, spread, span, luck, tips}`.
- **Done when:** hand-made runs give the means, sds and span worked out by hand; an older world is never a point; a
  sealed world's numbers are not in the answer; a click on a world opens its typical run.

**M16 spec (owner, 2026-12-11): two knobs.** The same room; an experiment with two knobs, both numbers, shows a map.
- **The map:** one cell per world; x = one knob, y = the other (it grows upward). The number in the cell is the mean over the
  seeds; a darker cell is a higher number. Hatched: too few seeds. "Sealed" and "+" as below.
- **Rows and columns:** the values of the worlds that change both knobs, plus each knob's default. The edges of the
  map are worlds that change one knob or none: they belong to other experiments, of the same version, years and N0, and are fetched there.
- **A missing world** shows "+"; a click leaves the room and opens the launch form, filled in with that world.
- **Click a world:** as above. The table under the board is the map again, with the seeds' spread.
- **In words:** what each knob does alone, and the twist, beside what luck alone would give (only when the map is full).
- **Route:** the same. `kind` is `line` or `map`. A map has `knobs: [x, y]`, `xs`, `ys`, `cells` (row by row, each a point with `x`, `y`,
  `missing`), `years`, `n0`, `spread`, `alone: [x, y]`, `twist`, `luck`.
- **Done when:** hand-made runs give the twist worked out by hand, and 0 when the effects add up; a world of one knob lands
  in its cell, one of other years does not; a missing or sealed world is named without a number; "+" opens the form with the right values.

### 9.6 The Betting Book (G1)
**M13 spec (owner, 2026-12-10).** "Predict first, then check" as a game: chapter 6. The math is in
`docs/ANALYSIS.md` ("The Betting Book").

- **The questions.** Those of `bets.questions` in `config/app.yaml` (a knob, its values, a sentence; the
  worlds need not exist yet), and every one-knob experiment of the catalog whose knob is a number.
  The default world must have at least one summarised run: it gives the known starting point.
- **The outcomes** of `bets.outcomes`, each with a fixed axis (a fixed axis cannot give the answer away).
- **The bet.** In the question's room the owner drags the points (or types the numbers), may
  write why, and locks. It is appended to `findings/bets.yaml` (tracked in Git: a prediction
  written before the result is evidence): id, date, experiment, knob, outcome, x, start, guess, why,
  model version, commit, `worlds_open`. A locked bet is never edited; one bet waits at a time
  per question and outcome; a new bet on the same question is a new entry.
- **Sealed worlds.** The worlds of a question of the config are sealed until a first bet on it is
  revealed; those of any experiment are sealed while one of its bets waits. The default world never is. The server
  takes a sealed world's numbers out of the catalog and refuses to open its runs (423), so no
  chapter can show them. Once revealed, the worlds are open: a later bet there carries
  `worlds_open: true`, which the book says.
- **The reveal** needs `compare.min_seeds` summarised runs at every x of the bet, else it is refused. It
  writes the means, spreads, number of seeds, both scores and the floor into the bet, once. A peg
  hikes the real curve; the seed band, the guess and the flat opponent stay on the board.
- Not built: the theory as a third player (no rule predicts a headline number yet), and the saved
  bet pre-filling the empty plot of chapter 2.
- **Routes.** `GET /api/scene/bets` (the island: one easel per question, the book);
  `GET /api/bets?question=<id>` → `{id, knob, say, xs, start_x, outcomes: [{key, label, lo, hi, topic, start}],
  bets: [..], done, need, missing: [x], sealed}`; `POST /api/bets` `{question, outcome, guess, why}`;
  `POST /api/bets/reveal` `{id}`; both answer like the GET. Before a reveal no answer holds a result.
- The file is `findings/bets.yaml` for the project's own `runs/`, `<runs>/_bets.yaml` for any other
  runs folder (tests, scratch servers).

**Done when:** nothing about a sealed world's results leaves the server; a locked bet cannot change; hand-made
runs give the score worked out by hand; `bets.yaml` round-trips; a reveal is refused while runs are missing.

### 9.7 Adopt a Newborn (G2)
**M13 spec (owner, 2026-12-10).** The math is in `docs/ANALYSIS.md` ("Adopt a newborn"). The game
starts in the nursery of The years: its sheet has "Adopt a newborn", which walks into the room.

- **The cradles.** Eight babies of one birth year, in cradles: name, parents, the parents' wealth
  fifth, older siblings, the seven traits as bars. The year is the shared year when it is
  eligible, else one drawn by the server; a slider chooses another, "Other babies" deals again.
- **The question** (switch): *rich at 50*, *happy*, *most descendants*. "Adopt" on a cradle answers.
- **The race.** The eight stand on wooden posts whose height is the question's measure, year by
  year (wealth rank among age-peers, until 50; mean happiness so far; living descendants). The
  peg's colour is its happiness; a grave stands where one died; yours wears the follow mark; a
  dashed line is the height to beat. Play bar, like the test tube's.
- **The end.** Won or lost in a sentence, the eight lives in a table (a click opens the life in
  The people), then the strategies' scores over the whole run. Your own score per question, next to
  what luck would have given, is kept by the browser; a deal counts once, whatever the question
  (its lives are known afterwards).
- `GET /api/runs/<id>/newborns?year=&draw=` → `{run, year, draw, n, range, babies: [{id, name, sex,
  parents, fifth, rank, siblings, n_hh, traits}], questions, traits, last, age, years_per_second}`.
  **It never holds anything later than the birth year** about a baby. Same run, year and draw: same babies.
- `POST /api/runs/<id>/newborns/reveal` with `{"year", "draw", "question", "pick"}` deals again,
  checks that the pick is one of the eight, and returns `{won, luck, say, line, years, babies:
  [{id, won, value, says, path, H, age, died}], strategies: [{label, score}], n_deals}`. `path`, `H`, `age` have one
  entry per race year (`path` null before and after the life, except descendants, who outlive it).

**Done when:** every baby is in exactly 8 deals; a hand-made world gives the expected winners;
luck's score equals the exact chance; the deal does not change when the future is cut off.

### 9.8 Twin Worlds (G3)
Two worlds, same seed, one rule changed, side by side: the same
founding families followed through the generations (mean rank per generation, then the
river of each on click).

**The engine change it needed is done (D-020, `docs/MODEL.md` A15):** with `sim.luck: personal` each
person carries their own dice, so twins share far more than their founders. Twin worlds run for
about 100 years. The panel must always say that a baby's twin can have another father, show one
founder's two lives as a story, and show the distribution over all available seed pairs, next to
the pairs with other dice (`sim.dice`), as the conclusion.

**M14 spec (2026-12-11).** The math is in `docs/ANALYSIS.md` ("Twin worlds").
- **Where:** a mirror on the island of The next bet, there only when a twin pair exists. Walk in: its room.
- **Pairs** are found in the catalog: worlds with `sim.luck: personal`; the base has no other knob,
  a twin exactly one, a stranger only `sim.dice`; same version, years and N0. Sealed worlds never appear.
- **The mirror board:** one founder's life in the base world above the line, its twin's below,
  upside down; x = years, height = wealth per member (money + possessions) or happiness, same scale. Heart = marriage, cradle = birth, grave = death;
  an event the other life has not is ringed in coral, and a coral flag stands where the lives part.
- **Founders:** "Another founder" draws one; a list finds one by name. Seeds and twins by switches.
- **The conclusion:** the room's second view ("All the lives"): S(t), twins and strangers, and the table of what the rule did.
- **Route:** `GET /api/twins?set=&seed=&founder=` → `{sets, set, seeds, seed, founders, life, part, effects}`.
- **Done when:** a hand-made pair parts on the expected day; a world against itself never parts; a
  sealed world is in no pair; the room works with no console error.

---

### 9.9 The years and the findings, rest (M10)
**M10 spec (owner, 2026-12-04).** The math is in `docs/ANALYSIS.md` ("The years and the
findings, rest (M10)"). Owner's choices: "by generation" is its own board (in the customs
room); comparing worlds gives a band and a difference only from 3 seeds per world (seed 11 is
run for both reference worlds); the personality map uses two chosen traits; nothing of the old
report's leftovers is ported (survival against Gompertz, the written findings list, the birth
waves, the world tab's text). Numbers measured on the four 300-year reference runs.

**B3 Distributions moving.**
- **Data:** `digest/yearly_hist.parquet`: columns `column, group (all|sex_0|sex_1), year,
  zero, below, above, c0…c23`; and `digest/meta.json` gains `hist: {column: {lo, hi, log,
  values?}}`.
- **Route:** `GET /api/dist/<column>?run=&group=` →
  `{id, title, topic, unit, log, edges: [B+1], values: [..] | null, years: [..], shares:
  [[B] per year], zero: [per year], outside: [[below, above] per year], q50: [per year],
  note}` (≈ 300 × 24 numbers, about 40 kB). The page scrubs the year without asking again.
- **Board (new shape `distBoard`, not to be confused with the bench's `stripHist`):** x = the
  column's value, one thin strip per year stacked top (year 0) to bottom, darkness = share; the
  shown year's strip is ringed and drawn again as a histogram above, with a peg standing at its
  median; a "0" cell at the left for the exact zeros. Switch "Everyone | Women and men": for
  women and men the shown year's histogram is drawn mirrored (age gives the pyramid).
- **Where:** the notice board of The years → a series → its sheet's view "Over the years |
  Distribution" (only for logged columns; headline numbers have no distribution).
- **Done when:** money_pc's strip is on a log axis and its median peg matches the B2 median of
  that year; age with "Women and men" at year 299 gives the pyramid whose bars sum to the
  population; the zero cell of wage says about 41 %; pinned, it follows the workbench year.

**B4 By class, age and sex.**
- **Data:** `yearly_quantiles.parquet` with the new groups (digest v6).
- **Route:** `GET /api/series/<id>?run=&split=none|rich_poor|fifths|age|sex` (the old
  `split=1` stays as `rich_poor`). Each group is a series `{label, y, role: "group", k, of}`
  (k = its rank, of = the number of groups) besides the main line; `rich_poor` too (role
  "group", k 1 and 2 of 2: the roles "poor" / "rich" of M4 are gone, m10-data with the page,
  2026-12-04). The body also says `split` (bool: whether the switch shows), `group_split` (the
  split drawn) and `splits` (the names).
- **Board:** seriesBoard; k ordered groups are a ramp of the topic's colour, light → dark
  (new rule in DESIGN.md §2 with a style-guide demo, before the page uses it).
- **Where:** the same sheet's switches: "Everyone · Rich and poor · All five fifths · By age ·
  Women and men" (headline numbers have no split: they are not per person).
- **Done when:** for H_mean, the five fifths' medians lie between the poorest and richest of
  `rich_poor`; the age lines exist from year 0; the legend sentence names the groups.

**B5 Mobility in the richest house.**
- **Data:** `mobility.json` (+ ige, ige_se, n_ige, curve, eigenvalues per era).
- **Route:** the existing `GET /api/rules/mobility/matrix?run=` (no new route).
- **Where:** the richest house's sheet in The years gets a second board (`also: [B5]` in the
  years scene): the matrix of the era of the shown year (matrixBoard, already built), its
  memory, rank slope and IGE in words, and "Walk into the mobility room" (The rules' room).
- **Done when:** the era follows the shared year; an era with too few families says so; the
  IGE of the whole run equals `report.mobility_stats(...)["ige"]` on a test run (a test
  written before report.py is deleted, then kept against fixed numbers).

**B8 Seeds and compare.**
- **Scene:** the years scene gains `seeds: [{run, seed}]` (the current world's runs with a
  digest) and `compare: [{id, label, n_seeds, years}]` (comparable worlds: same model version,
  not scratch, the experiment's other worlds first).
- **Routes:** `GET /api/series/<id>?run=&split=&seeds=1&compare=<world id>` adds series of role
  `seed` (faint, one per seed of both worlds; `world: "this" | "other"`, `world_id`, `run`),
  `other` (the other world's mean, dashed, `world: "other"`), `seed_band: {lo, hi, mean, label}`
  = the world's mean ± sd when n ≥ 3 (the people's `band` stays), and `diff: {d, n_a, n_b,
  mean_a, mean_b, say} | {too_few: "2 seeds", n_a, n_b, say}`.
  `GET /api/seeds?run=&compare=` → the seeds table `{world, seeds: [..], rows: [{key, label,
  values: [per seed], mean, sd}], other?: {..}, d: {key: d | null}}`.
- **The living village (M19):** the scenes `years` and `findings` also carry `slots` (the most homes at once: it decides
  the number of streets), `names` and, per year, `events` = {born, died, moved, came, left: person ids; built, closed, richer,
  poorer: households; say: the same in words}, each year against the year before (`panels/lenses.py`). `/api/chapters`
  carries `look` (`config/app.yaml`): the range of the happiness colours and the two paces of Play.
- **"Live it" in The people (M19):** the scene `people` carries the same `events` as `years`, and its year in words ends with them.
- **The cover's night (M19):** the scene `cover` carries `night` = {homes of the year (as in `years`), at (their slots), slots, sample_every,
  lit (homes whose people all ate enough)}, or null when the digest has no lenses.
- **The year bar's hill (M19):** the scenes `years`, `people` and `findings` all carry `seeds`,
  `compare` and a `timeline` with one row per year; each row holds the bar's four numbers as
  numbers: `pop`, `happiness` (mean H of everyone alive), `gini` (wealth), `food` (coins a day).
  The other lines of the hill come from the series `pop`, `mean:H_mean`, `gini_wealth` and
  `p_food`; `mean:<column>` is a logged column's mean (`col:<column>` shows its median).
- **Where:** the year bar of The years, The people and The findings: "Compare" opens a "Compare with"
  select and a "Show the seeds" checkbox (standard controls, LAYOUT §3.3); every board in a sheet and every pinned board
  follows them. The seeds table: a row "The seeds of this world" on The years' notice board,
  and "All its numbers" in A new world's world sheet.
- **Done when:** with "Show the seeds" on fstable_s42's Gini board shows the line of seed 7
  too; comparing with the young world draws its dashed line and says "2 seeds each: too few to
  tell a difference from luck"; with a test world of 3 seeds the band and d appear; the seeds
  table's mean ± sd matches the catalog's headline for its four keys.

**P4 Relation explorer (My workbench).**
- **Module:** `analysis/relations.py` (pure: `binned(x, y, cluster, bins, log)`,
  `slope(x, y, cluster, log)`), `app/panels/relations.py` (columns, groups, cache).
- **Routes:** `GET /api/relation/columns?run=` → the columns by topic (logged + derived), with
  unit and whether household-level (`{topics: [{topic, title, columns: [{id, title, unit,
  household, derived}]}], groups, years, presets}`); `GET
  /api/relation?run=&x=&y=&group=&years=&year=&compare=` → `{title, xlabel, ylabel, xlog, x: [B],
  y: [B], lo: [B], hi: [B], n: [B], people: [B], slope: {b, se, z, say}, other?: {x, y, lo, hi},
  note}`. group ∈ everyone, adults (18–64), children, retired, wealth_1…wealth_5, women, men;
  years ∈ `burn` (after the burn-in, default) | `window` (the `relation.window` = 10 years up to
  `year`, the shared year; no year = the last) | `all`. The derived columns' ids are
  `food_share`, `income_pc` (income per member), `wealth_pc`, `wealth_rank`; compare = a world
  id, drawn from its typical seed.
- **Where:** My workbench: "Draw a new chart": show [y] against [x] for [group] in [years],
  compared with [no world | a world]; four ready-made charts (the report's cross-sections):
  the Engel curve (food share against income per member), money and happiness, effort against
  λ (workers), effort against wealth rank (workers). "Keep on the workbench" pins it.
- **Done when:** the Engel preset on fstable_s42 falls from about 0.82 to 0.41; a curve's
  points equal a hand computation on `fake_run` output, including the clustered se; the answer
  comes in under 2 s cold, at once from the cache.

**Pins become general.**
A pin is `{kind, args, run, world, seed, title}` with kind ∈ series, dist, mobility, relation,
landscape, customs, personality; a pin without `kind` (stored before M10) is read as a series.
Each kind redraws from its route; all follow the workbench year, compare and seeds.
**Done when** an old pin still shows after the upgrade, and each new board can be pinned once.

**P2 Fitness landscape (room).**
- **Module:** `analysis/landscape.py` (`curve`, `quadratic`, `map2`), `app/panels/findings.py`.
- **Route:** `GET /api/landscape?run=&trait=&trait2=&half=all|early|late` → `{trait, bins:
  [{lo, hi, w, se, n}], beta, gamma, se_beta, se_gamma, map?: {rows, cols, value, strength,
  n}, cohorts: [..], note}`.
- **Room:** chips for the 16 genes (the character traits first), the curve board (dotWhisker),
  β and γ in words ("a best inside value" when γ̂ < 0 by ≥ 3 se), a second trait chip row opens
  the map (heatTable). Reached from The findings' notice board ("Rooms"), pinnable.
- **Done when:** pooled ω̄ over all bins is 1 by construction (test); γ̂ for θ equals the C5.2
  number of hypotheses.parquet when computed on the same cohorts; cells under 30 people blank.

**P7 Emerging customs (room + cards).**
- **Data:** `digest/customs.parquet`: `custom, k, from, to, n, value, se` + one row per custom
  with `slope, se_slope, z`. A detector `analysis/detectors/customs.py` writes a card per
  custom with |z| ≥ z_flag: verdict-free (word "a change over generations"), topic family or
  money, place by topic as the others; listed with a chip "Customs", no flag (flags stay for
  supported and refuted predictions).
- **Route:** `GET /api/customs?run=` → `{customs: [{id, title, unit, topic, windows: [{from,
  to, n, value, se}], slope, se, z, say}], note}`.
- **Room:** one small board per custom (value per window with its error bar, the trend line),
  sorted by |z|, then the "By generation" board (a column chip, x = generation); the leaving gift's goods are read from the event's `info` ("goods=76.1").
- **By generation's route (m10-data's choice, 2026-12-04):** `GET /api/generations?run=&column=`
  → `{column, title, unit, rows: [{g, mean, se, n}], note}` (a logged column of yearly.parquet;
  computed from the yearly logs and cached, so a run whose logs were deleted says so). The
  room's column chips are the series of the notice board's logged columns.
- **The cards:** a custom's card has `verdict: "custom"` (not a verdict: never a flag, counted
  apart in the sign's line as "k customs"), word "a change over generations"; the findings list's
  chips gain `{id: "custom", label: "Customs"}` in the same row as the verdicts, so the list filters
  it like a verdict.
- **ρ's se:** the window's value is ρ and its se is Fisher's 1/√(n−3) carried back to ρ's scale,
  (1 − ρ²)/√(n−3), so the trend weighs every custom the same way.
- **Units:** a mother's interval or first-birth age is the mean of hers in the window (one value
  per mother); a heir's bequest is the sum of what he received in the window; a child leaving
  home with no gift counts as a gift of 0 (the share given is the custom).
- **Done when:** `care_lower_wage` on fstable_s42 falls over the windows as measured above;
  every number of a card can be recomputed from the logs (test on `fake_run`).

**P8 Personality map (room).**
- **Route:** `GET /api/personality?run=&outcome=wealth|happiness|fitness&x=&y=` → `{outcome,
  thirds: [{id, trait, name, low, mid, high, n, gap, se, z}], map: {x, y, mean, rows, cols, value,
  strength, n}, note}` (id = trait = the gene id used for x and y).
- **Room:** the seven traits list (bars by third, sorted by |gap|), then the map of the two
  chosen traits (heatTable, coral above the mean, sky below). Pinnable.
- **Done when:** the thirds equal a hand computation on people.parquet; the default axes are
  the two largest |gap|; the legend sentence says what a cell's colour means.

**The findings' and The years' lists.**
- The findings' notice board "Rooms" gains Fitness landscape (P2), Emerging customs (P7),
  Personality map (P8) (`ROOMS` in `app/panels/findings.py`).
- The years' notice board gains "The seeds of this world" (B8).
- `tests` check (as for every milestone) that every new panel is reachable.

**Digest v6.**
`DIGEST_VERSION = 6`: `yearly_hist.parquet`, the new quantile groups, `customs.parquet`,
mobility's additions. A run with an older digest keeps every M0–M9 view; the M10 boards say
"This run's digest is older than the app: compute it again" (the existing words). Measured
cost: about +6 s and +3 MB per 300-year run. The four reference runs are digested again at the
end of the branch.

**Retiring `report.py` and `sea.py`.** `report.py` renders two tabs: tab 1 is `analysis/pages/model_page.py`; tab 2 the dashboard.
Already retired: the headline numbers and two time-series sections (M4), the evolution
section (M5), the model page's diagram, equations and mechanisms list (M6), the stories'
life page (M8). What is left:

| Old section | Replaced by | Notes |
|---|---|---|
| Header: run, seed, N₀, version, burn-in | the caption's context line; A new world's run sheet | – |
| Broken-invariant warning | A new world: a run with invariant errors is `failed` (cracked wall) | – |
| Démographie · age pyramid (last year, by sex) | B3: age, "Women and men", any year | gains every year |
| Démographie · survival vs Gompertz, age at death by cause | dropped (owner, 2026-12-04) | the graveyard keeps age at death and hunger deaths as series; Gompertz may return with T7 (M12) |
| Coupes · money per person (log histogram, median, Gini, zeros, top 10 %) | B3 money_pc (log), the Gini series, top10_share in the seeds table | – |
| Coupes · Engel curve | P4 preset "Engel curve" | see the Engel note below |
| Coupes · money and happiness | P4 preset; card AN.5b | – |
| Coupes · effort vs λ, effort by wealth fifth | P4 presets; B4 effort by fifths; card AN.1 | – |
| Mobilité · matrix, λ₂, generations, rank slope | B5 (richest house) and The rules' room | – |
| Mobilité · elasticity (IGE) and the log-log scatter | B5: IGE per era + rank–rank curve | the raw scatter of 3,241 pairs is dropped: the binned curve says it |
| Mobilité · eigenvalue list | B5 board note | – |
| Personnalité · H and money by trait third | P8 thirds list (wealth rank instead of mean money: robust to the tail) | – |
| Vies remarquables (stories + PNG family trees) | The people: casting (Z7), a life (Z4), roots (Z1) | `family_tree.py` retired with it |
| Tab 1 §1 starting situation | The rules: MODEL.md A1 in the sheets; mechanisms on the meadow's notice board | – |
| Tab 1 §2 a character (16-gene table, state table) | The rules: genome hut (MODEL.md A2) | – |
| Tab 1 §3 a life, §4 a day in order | dropped (owner, 2026-12-04) | – |
| Tab 1 §5 founding decisions D-002…D-013 | dropped: `Work History/decisions/` is the source | – |
| Tab 1 §6 why the curves wave (Leslie) | dropped (owner, 2026-12-04) | may return with T7 (M12) |
| Tab 1 §7 findings F-001…F-006 | dropped (owner, 2026-12-04) | the findings stay in `findings/F-*.md` |

`sea.py` (La Mer des λ: boats = households, depth = log λ, x = age of the oldest member,
sail = H, oars = effort, red flag = hunger, dinghies leaving home, sinking boats):

| What it shows | Replaced by |
|---|---|
| λ of each household, by life stage | P4: λ against age (B4: λ by age group over the years; B3: λ's distribution, log) |
| happiness, effort, hunger per household | the Village lens homes and the Happiness / Hunger lenses (B10) |
| households forming, merging, children leaving, dying | the lenses' homes walking, Follow someone (B10), the family river (Z3) |
| `rebuild_households` (its check against the snapshots) | dropped with it: its only user is sea.py; the engine's invariants check households every day |

Files deleted: `analysis/report.py`, `analysis/pages/` (model_page.py, `__init__`),
`analysis/family_tree.py`, `analysis/sea.py`, `analysis/sea/template.html`; the `report` entry
of `.claude/launch.json`; README.md and ARCHITECTURE.md lose their report lines and say
`python -m app`. Tests that import them change: `test_mobility.py::test_lambda2_is_the_reports`
(compare with fixed numbers instead), `test_app_years.py`, `test_app_genes.py`,
`test_app_rules_rest.py` (their "retired parts are gone" checks become "the file is gone").
`app/trash.py` keeps `report/` and `sea.html` in `LOG_ITEMS` (old runs still have them).

**Doc fixes in M10** (the data contradicts them): §1's "~36 s / ~370 MB cold read" (measured
0.57 s and 172 MB for 300 years: re-measure and reword); the predictions waiting for "M10"
two-world tests (C5.3, C5.6 a, AN.2, AN.4) wait for M11's Atlas instead; §3's reuse of
`sea.rebuild_households` goes with sea.py; §8.5's shape for B3 is `distBoard` (`stripHist` is the
breeding bench's); `analysis/selection.py`'s hardcoded 60 becomes `digest.complete_years`.
**The Engel note:** the test AN.5a averages each household over its life and says "undecided"
(b = +0.002) while the within-year curve falls from 0.82 to 0.41: a separate spec change, not M10.

**Two branches (D-019).** Split by layer, as M8 and M9: the route JSON above is the contract, frozen by this spec.

**Branch `m10-data` (analysis and server)** owns:
`analysis/digest.py`, `analysis/mobility.py`, new `analysis/customs.py`, `analysis/relations.py`,
`analysis/landscape.py`, `analysis/detectors/customs.py` (+ the detectors' list),
`app/notions.py` (derived columns), `app/scenes.py`, `app/panels/years.py`,
`app/panels/findings.py`, new `app/panels/relations.py` and `app/panels/seeds.py`,
`app/server.py`, `app/rules.py` (if the written findings or "the day" list are taken),
`config/app.yaml`, the retirement (deletions, launch.json, README.md, ARCHITECTURE.md, the four
tests above), new `tests/test_app_m10_*.py`, re-digesting the four reference runs.
Order: digest v6 + `/api/dist` + `/api/series` splits first (the page needs them first), then
seeds/compare, relation, landscape, customs, personality, retirement last.

**Branch `m10-page` (the page)** owns:
`app/DESIGN.md` + `app/static/theme/tokens.css` (the k-group ramp rule), `theme/base.css`,
`design/styleguide.html`, `lib/shapes.js` (`distBoard`, group lines in seriesBoard, a
customs mini-board, error bars on curveBoard if missing), `app/static/app.js` (series sheet
views and switches, time bar compare/seeds, general pins, workbench "Draw a new chart"),
`app/static/index.html` (time bar controls), `chapters/years.js` (manor's B5 board),
`chapters/findings.js` (rooms P2, P7, P8, written findings), `chapters/worlds.js` (the seeds
table in the world sheet), `tests/test_app_kit.py` if the kit test grows.
It builds against the JSON of §2 and merges `m10-data`'s route commits as they land.

**Shared, touched by both:** `Work History/logs/<date>.md` (append only; the lead resolves),
`config/chapters.yaml` (should not need a change; if it does, `m10-data` only). `docs/APP.md`,
`docs/ANALYSIS.md`, `docs/PARAMETERS.md` are written in the spec step before the branches and
updated by the lead after the merge ("what was built").

### 9.10 The rules, part 2: theory vs runs, the test tube, the ripple (T7, T6, T5) — M12
Built in this order (owner, 2026-12-08). The math is MODEL.md C6, C8, C7; the app only draws it.

**T7 Theory vs runs.** Registry field `prediction(cfg, runs) → board` on the notions with a
closed-form prediction: `genes` (neutral variance, C6.1), `food_price` (Malthus N*, C6.2),
`mortality` (Gompertz survival, C6.3). `runs` = the digested runs of the current world, one per
seed (`panels/seeds.seed_runs`). In the schoolroom a pill "Put the runs on the board" swaps the
curve board for the prediction board; "Back to the curve" swaps it back.
- `GET /api/rules/<id>/theory?run=` → a curve board (§8.5 shape) plus `say` and `legend`:
  `{"x", "xlabel", "ylabel", "series": [{"label", "y", "x"?, "role"}], "band"?: {"lo", "hi"},
  "lines"?: [...], "say": str, "legend": str, "seeds": [int]}`. The theory is the first series
  (role `main`, the topic colour) or the band; each seed is a series of role `seed` (faint).
  A rule without a prediction answers 409.
- `GET /api/rules/<id>` gains `"prediction": bool`.

**T6 The test tube.** One object on the meadow, `{"id": "testtube", "kind": "tube", ...,
"opens": {"depth": "room", "room": "testtube"}}`: a small house under a glass bell at the meadow's
edge. Its room: the family builder (left) and the house with its pegs and four daily boards
(right).
- `GET /api/testtube?run=&year=` → the builder's defaults `{"year", "years", "years_max",
  "kids_max", "seed", "days_per_second", "N_market", "p_food", "p0", "eta", "N_ref", "h_starve",
  "adult_age", "R", "adults": [member], "kids": [member], "money", "K", "traits": [{"key",
  "label"}]}`; a member is `{"sex", "age", "traits": {I..G}, "S", "E"}` (adults) or `{"sex",
  "age"}` (children). Defaults: the run's typical person (C7) as the adults (two when the typical
  household has two people or more), as many children as it has beyond them (ages
  `testtube.kids_ages`), its money and possessions. (Two small children at a price of 1.4 often
  starve the typical couple: the default family is the typical one, not that one.)
- `POST /api/testtube?run=` with body `{"adults": [...], "kids": [...], "money", "K", "years",
  "seed", "N_market"}` → `{"days": n, "price": [per day], "seed", "years", "runtime_s", "stopped":
  "" or "nobody is left in the household", "household" (as checked), "N_market", "members": [{"id", "sex", "role": "adult" | "child" | "born", "first", "last"}],
  "hh": {"m", "K", "a", "lam", "income", "food", "comfort"} (one list per key, length n),
  "people": {"<id>": {"age", "h", "F", "e", "t", "wage", "H", "school"}} (lists of length n,
  null on the days the person is not in the household), "events": [{"day", "type", "person",
  "say"}]}`. Days are computed at once (a few seconds at most) and then played by the page at
  `testtube.days_per_second`.
- The house: pegs inside, drawn as everywhere else (DESIGN.md §5: colour = happiness H, slump =
  unhappy, the bread bubble = hunger, a moon bubble = fatigue F; no faces); a worker of the day walks to the woodpile by the door and carries
  a log (effort e > 0); a carer bends over the small ones; a newborn appears, a death leaves a
  small grave in the yard, a leaver walks off the meadow. The four boards fill day by day
  (one line per member; money is the household's). A peg on the play bar is the day.

**T5 The ripple.** Registry field `ripple(cfg, x) → (y, updates)` (MODEL.md C7's table).
- `GET /api/rules/<id>/ripple?run=&year=&<param>=<value>…` → `{"from": id, "year", "typical":
  {var: value}, "order": [{"id", "dist", "before", "after", "r", "sign": "up" | "down" | "",
  "measure": str}], "edges": [{"from", "to"}] (the arrows the pass followed), "threshold"}`.
  Only parameter sliders ripple (state sliders change one person).
- Schoolroom: under the parameters, a line "Downstream:" with each reached rule and its ↑ / ↓
  (or "no change"), as plain text. Meadow: the last ripple is kept by the chapter; when the
  meadow shows again, a bead runs along each followed arrow, one distance after the other, twice,
  gently; the reached huts show a small ↑ or ↓ plate until the sliders go back to the run's
  values. Reduced motion: the plates only.

**Done when:** each piece is checked in a browser on `fstable_s42` (and a world with three seeds);
tests check the exact JSON shapes above, that the tube's same seed gives the same days and keeps
the invariants, that the ripple's order is breadth-first and that a rule upstream of the slider
never changes.

### 9.11 Which knobs matter (T9) — M17
**Spec (owner, 2026-12-11):** a screen at 100 years, each knob of `screen.knobs` at half and double its default, 3 seeds.
The math is in `docs/ANALYSIS.md` ("Which knobs matter"); the app only draws it.
- **The runs:** `python analysis/screen.py plan` prints one line per run to make: `seed folder [knob=value]`, folders
  `screen_default_y100_s<seed>` (the default world, first: no other 100-year world stands in for it, those of Twin Worlds use
  personal luck) and `screen_<knob>_<value>_y100_s<seed>`. They are ordinary runs; the catalog makes each knob a one-knob
  experiment with the default world. A run already in `runs/` is not printed again.
- **Where:** a lever rack at the meadow's edge in The rules, one lever per knob, there only when the screen has a finished
  world. Walk in: its room.
- **The numbers:** those of `screen.outcomes` (population, Gini of wealth, mean happiness, parent–child rank correlation; not
  λ₂, owner 2026-12-21, F-009). The other rooms keep the headline numbers of `catalog.headline`.
- **The board** (`shapes.leverBoard`), for the number picked above it: one lever per knob, ranked by |E| of that
  number, the placebo last. A lever leans from the middle to E; the grey zone of its row is what luck alone reaches; its knob is
  in the number's topic colour when beyond luck, stone within it; a small arc when bent; hatched when a world has too few
  seeds; "+ not run yet" when a world is missing. Pointing at a lever gives its range and E.
- **The table** under it: every knob (ranked by its largest |E| over the numbers) × every number, E with ● beyond
  luck and ⌒ bent.
- **Click a row:** beside the board, that knob's three worlds as an Atlas line (`shapes.atlasBoard`, from `GET /api/atlas`)
  for the chosen number, with "Enter this world" on each world.
- **Route:** `GET /api/screen` → `{"years", "n0", "factor", "beyond", "placebo", "outcomes": [{"key", "label", "topic"}],
  "spread": {key: s}, "knobs": [{"key", "label", "x0", "lo", "hi", "experiment", "missing": bool, "few": bool,
  "cells": {key: {"E", "B", "luckE", "luckB", "beyond": bool, "bent": bool}}}]}`, knobs ranked. 409 when no world of the
  screen is finished. Sealed and older worlds never count.
- **Done when:** E and B by hand on made-up runs; a knob that does nothing flags beyond luck at the rate the formula says
  (simulation); the value rule (halves, doubles, whole numbers); on the real screen the placebo gives E = B = 0 exactly and
  Φ moves the population up, beyond luck; the board renders at 1400 and 1000 px and a row opens its line.

---

### 9.12 Subjects and lessons — M18
**Spec (owner, 2026-12-22, [D-022](../Work%20History/decisions/D-022-subjects-and-lessons.md)):** a newcomer chooses a
subject and gets an interactive maths lesson about it. The food lesson is built first; the owner tries it before the other eight.
The owner approved its level and pace on 2026-12-22: the other eight are written the same way.
- **Nine subjects** (`config/subjects.yaml`): a title, an opening question, a topic colour and its rules. Each of the 17 rules is in
  exactly one subject (tested). A subject is **a way across the six chapters, not a seventh** (LAYOUT.md §3.5).
- **Choosing:** "Choose a subject" on the caption, in every chapter. Its sheet lists the nine; one with a lesson opens it, the others open
  their sheet and say the lesson is not written yet. The subject then stays in the address (`subject=food`) and in the caption;
  clicking it opens the subject's sheet: its lesson, its rules, its series of The years, this world's findings about it, and
  "All subjects". On the meadow the subject's huts stay bright and the others fade.
- **The lesson** is a room of The rules (`#/rules?subject=food&open=lesson:food`), five steps, one at a time:
  1. **Look:** the question, and something that happened in this world (food price over the years, the hungriest year).
  2. **Build the rule:** the equation one term at a time, each with its sentence. "Words only" writes it without symbols.
  3. **Guess, then try:** a question, a slider for the guess, then the model's curve with the guess and the answer on it, and sliders.
     The answer leaves the server only with a guess.
  4. **Work it out:** the derivation, one line per press ("Next line").
  5. **Check it in the world:** the result drawn over what the runs of this world did, one sentence of numbers, then what to do next:
     "Change this rule" opens the subject's experiment (§9.13), and "What emerged around food?" the pattern search (§9.14) and "Findings about food" the subject's sheet.
- **What each lesson works out, and checks:** Food: days until starvation, the largest crowd (C9.1). Money: a coin's falling worth, the food
  share of a budget; checked on homes' budgets (C9.2). Work: where skill settles, the best effort; checked on workers' skill (C9.3).
  School: how poor parents can be, the chance to finish; checked on enrolment at 15 (C9.4). Love: an evening's chance, the mean wait;
  checked on the time to a first couple (C9.5). Children: 18 discounted years, when to stop; checked on births by family size (C9.6).
  Happiness: days to get used to a gain, one empty need; checked on comfort by possessions (C9.7). Ageing and death: doubling of the
  risk, median life; checked with a life table (C9.8). Genes: a gene lost by luck, drift; checked on the two idle genes (C9.9).
- **The maths:** MODEL.md C9 only. The derivation's lines are read from there; curves and answers call the model's functions.
- **Routes:** `GET /api/subjects`, `GET /api/subjects/<id>?run=`, `GET /api/lessons/<id>?run=&year=`,
  `GET /api/lessons/<id>/try/<k>?run=&guess=&<slider>=`, `GET /api/lessons/<id>/check?run=`.
- **Done when:** the subjects partition the rules; each lesson's two results equal the model's own functions; its check
  is right on a small world made by hand; every lesson can be walked from the cover to its last step at 1400 and 1000 px with no page error.

---

### 9.13 The experiment room — M20
**Spec (owner, 2026-12-22, [D-024](../Work%20History/decisions/D-024-experiment-room.md)):** from a lesson, ask "what if?", guess one number,
and pairs of twin worlds answer in one sentence. The maths is in `docs/ANALYSIS.md` ("The experiment room").
- **Where:** a room of A new world (`#/worlds?subject=food&open=experiment:food`, or `experiment:X-001` for one already asked).
  Opened from a lesson's last step ("Change this rule"), the subject's sheet, and the sea's empty plot and list.
- **1. Ask:** the subject's ready question, or another numeric knob of its rules with "Half" and "Double"; the one number to
  watch; a slider for the guess (a change, in % for a count). A noisy number carries a warning. "The form with every parameter" opens the launch form.
- **2. Run:** the worlds to make and those reused, the time, the disk; nothing starts before "Run". Then how many pairs are finished,
  and nothing else. When a world failed or a restart stopped the queue, "Make the missing worlds".
- **3. Read:** the sentence; the board (`shapes.pairBoard`): one dot per pair, the mean with I, the band ±m, the guess as a flag;
  what the guess was worth; the other numbers worth testing next; "Add pairs", "Enter this world", "Two lives compared" (Twin Worlds).
- **Worlds:** seeds 1 to S, `sim.luck: personal`; ordinary runs made by the queue. A finished, not failed run of the same
  version, years, N0 and seed is reused, and so is one already in the queue: the bases serve every experiment.
- **Kept** in `findings/experiments.yaml` (beside the runs for any other runs folder): `{id, date, subject, ask, knob, from, to, outcome, m, guess, years,
  n0, pairs, version, commit, looks: [{date, pairs, …answer}]}`. Written before the first world starts; the number and m never change
  afterwards. An answer is kept once read, so it survives the deletion of its runs.
- **Routes:** `GET /api/experiments?subject=` (what can be asked, and the experiments asked before); `POST /api/experiments/preview`
  `{knob, value, pairs}`; `POST /api/experiments` `{subject, knob, value, outcome, guess, pairs}`; `GET /api/experiments/<id>`;
  `POST /api/experiments/<id>/pairs` `{pairs}`; `POST /api/experiments/<id>/missing`.
- **Settings:** `experiment` in `config/app.yaml` (pairs, years, N0, the numbers with their m, one question per subject).
- **Done when:** each answer by hand on made-up pairs; F(S) and the four answers' rates by simulation; a knob no rule reads gives
  exactly 0 for every pair; no route gives a number while a pair is missing; the trial's table comes out of the room; the three steps
  walked at 1400 and 1000 px with no page error.

### 9.14 The pattern search — M21
**Spec (owner, 2026-12-22, [D-025](../Work%20History/decisions/D-025-pattern-search.md)):** "What emerged around food?" shows the links between
two facts of people's lives that hold in every world and that no rule contains. The maths is in `docs/ANALYSIS.md` ("The pattern search").
- **Where:** a room of The findings (`#/findings?subject=food&open=patterns:food`), opened from a lesson's last step, the subject's sheet and the notice board.
- **Guess first:** three pairs of facts; for each: rise together, move apart, no link. The cards come after the three answers, or "Skip".
- **Cards:** a list on the left, the chosen one on the right: one sentence, r in each world, the label (emerged, tug of war, against the rule), what explains it. The chart (`shapes.fifthsBoard`):
  the mean place (0 to 100, among people born in the same decade) of one fact for the five equal groups of the other, one line per world.
- **The switch:** "Compare only people alike in <fact>" redraws the lines with that fact's part removed.
- **"Test it"** opens the experiment room on the subject of the later fact.
- **Order:** by |r|. A link explained by a fact q goes under the card of a link with q, when there is one. The links written in the rules are in a closed list below. When nothing
  emerged around a subject, the room says so. The room gives the weakest link these worlds could confirm.
- **Subjects:** each fact belongs to one or more subjects (`patterns.facts` in `config/app.yaml`); a card shows if one of its two facts does.
- **Which worlds:** the current world's settings and version, at least three seeds of at least 100 years. With fewer, the room says what is missing and offers the launch form with the seeds filled in
  (`#/worlds?open=grow:<years>:<seeds>`, the current world's rules). Two runs with the same seed are one world.
- **Every subject:** `patterns:all` shows every card; the notice board opens it when no subject is followed. Ageing has no fact here (the search follows people who
  reach 60), and the room says so.
- **Speed:** each world's facts are measured once, when its digest is made, into `digest/lives.parquet` (one row per life). The room reads only these files.
  Worlds without one are measured in the background when the room first opens, with a progress bar.
- **Routes:** `GET /api/patterns?run=&subject=` (`{"state": "ready" | "measuring" | "few", ...}`, the guesses, the cards); `GET /api/patterns/board?run=&x=&y=&q=` (the lines).
- **Done when:** each formula by hand on small made-up worlds; every arrow agrees with its rule's inputs and outputs in the registry, and every rule is listed; the trial's 31
  links come out of the room; idle links pass 5 % near 5 % of the time and none is confirmed; the room answers in under half a second on measured
  worlds; walked at 1400 and 1000 px with no page error.

---

## 10. Build order

Each milestone is useful alone, ends with green tests, a Work History entry and commits
(`CLAUDE.md`). Do them in order. **Each milestone starts with a short spec step with the owner**
(the exact objects, fields and "done when" of that chapter) and **ends with the page compared to
the reference mockup** (screenshots at 1000 and 1400 px). Panels marked "needs a spec first" in
§8.3 get their MODEL.md section, approved by the owner, before any code.

**Version 0 (the first deliverable) = M0 to M5**: the real shell, The rules, The years and the
first findings on genes, on the reference run `runs/fstable_s42` (current model, default
config, 300 years). Launching runs stays on the command line until M9.

| # | Milestone | Contents | Commit areas |
|---|---|---|---|
| M0 | Data foundations | `meta.json` gets `commit`, `dirty`, `created`; `analysis/summary.py`; `analysis/digest.py` (first parts: yearly quantiles overall and by wealth fifth); `config/app.yaml` + PARAMETERS section; std-lib server with `/api/catalog` and a run picker | `code`, `analysis`, `test`, `spec` |
| M1 | The drawing kit | promote every object and component of the reference mockup to `toy.js`, `base.css` and the style guide, drawn with care (list in `app/LAYOUT.md` §7); `toy.stage` re-measures after a zoom; vendor the Fredoka font; add the `--gene` token. No app page yet: the style guide shows each piece alive | `code` |
| M2 | The shell | `index.html` + `app.js`: branch menu with the climber, stage, caption with world · seed · year, sheet and room mechanics (point, click, walk in), next-chapter row, search box, shared year, `chapters.yaml`, `/api/scene`; the cover showing the reference run's village from its summary | `code`, `test` |
| M3 | The rules | registry for the notions whose pure function exists (fatigue, effort, happiness, comfort, security, food price, mortality, children, school, love, genes); the meadow and its paths (T1); **the schoolroom generated from the registry** (T2, T3, doors, a person on the board); `terms` lists added to MODEL.md where missing | `spec`, `code` |
| M4 | The years | digest v3 (food price, Gini, age at death, diploma share, couples per year); the registry's `columns`; the village driven by the digest from one scene with a per-year `timeline`, the time bar with Play, seven places and the notice board (B1, B2) via `/api/series/<id>`, `shapes.seriesBoard` with its peg at the shared year, pin and a first workbench (grid of pins, its own year); retire `report.py`'s headline numbers and its two time-series sections | `analysis`, `code` |
| M5 | First findings: genes | P1 gene fate board (with joint gradients), P3 winners by criterion, Z2 breeding bench (`genetics.inherit`); digest: gene trajectories; flags and the findings list | `analysis`, `code` |
| M6 | The rules, rest | expose the missing pure functions (skill S*, wage, spending for one household, hunger, gifts) and their rooms; mobility matrix per era in the mobility hut's room (`digest/mobility.json`); retire `model_page.py` §5 and §6 (owner: only what the app covers), its list of mechanisms moves to the meadow's notice board | `spec`, `code` |
| M7 | Hypotheses | the tests of MODEL.md C5.6 in `analysis/hypotheses.py` (one function per prediction, `digest/hypotheses.parquet`), one detector for their cards, the verdict *undecided*, the rank slope's se in `mobility.json`; P6 board (a room), P5 list with chips, flags for supported and refuted cards | `spec`, `analysis`, `code` |
| M7b | The years, lenses | `analysis/lenses.py` (`digest/lenses.parquet`: n, moves, arrivals, departures per lens, year and class) and the sample; scene `years` gets a `lens`: the server places homes and people (stable spots, the islets' sizes) and writes a followed person's story; kit: `toy.home` and peg states already in, plus bridge, islet moods (dry, lush), trail; the chips, the islets, the follow sheet (B10). Built beside M7 (D-019) | `analysis`, `code` |
| M8 | The people | names, search (Z9), the sample alive in a year, casting (Z7), a life (Z4), the family roots under the lifted island (Z1, Z6) with the layout from Python, family river (Z3), two fates (Z8); Z5 deferred (§12); the sample and the roots as decided in §12; retire `life_page.py`, `life_v2.py`, `replay.py` | `analysis`, `code` |
| M9 | A new world | the sea of worlds (R1), world sheet (R2), trash (R4), launch as building, queue, sweeps (R3) | `code` |
| M10 | The years and the findings, rest | B3, B4, B5, P2, P4 on the workbench, P7, P8; compare with a world and seeds (B8); retire the rest of `report.py` and `sea.py` | `code` |
| M11 | The Gazette | the Gazette (B7): the newspaper stand, the paper boy, the front pages and the time-lapse (§9.4); the Atlas (B9) waits for sweeps worth comparing (owner, 2026-12-07) | `analysis`, `code` |
| M12 | The rules, part 2 | MODEL C6–C8 first; T7 theory vs runs (registry `prediction`), then T6 the test tube (`founders.mode: household`, frozen market, the house at the meadow's edge), then T5 the ripple (registry `ripple`, one pass, the meadow's pulse and signs) (§9.10) | `spec`, `code` |
| M13 | The next bet | G2 Adopt a Newborn and G1 the Betting Book (built 2026-12-10) | `code`, `findings` |
| M14 | Twin Worlds | personal luck (D-020, MODEL A15), then G3 (built 2026-12-11) | `spec`, `code` |
| M15 | The Atlas | B9 for one knob: the telescope of A new world and its room (§9.5, built 2026-12-11) | `spec`, `code` |
| M16 | The Atlas, two knobs | the map of two knobs in the same room, the twist (§9.5, built 2026-12-11) | `spec`, `code` |
| M17 | Which knobs matter | T9: the screen at half and double (ANALYSIS), its runs, the lever rack and its room (§9.11) | `spec`, `analysis`, `code` |
| M18 | Subjects and lessons | nine subjects across the chapters, the lesson room and the food lesson (MODEL C9, §9.12); then the other eight lessons | `spec`, `code` |
| M19 | The living island | the full window, streets and lived years, a camera, named huts and flags, night (`app/LIVING_ISLAND.md`, five steps, D-023) | `spec`, `code` |
| M20 | The experiment room | one question, one number, pairs of twin worlds, one sentence (ANALYSIS "The experiment room", §9.13, D-024) | `spec`, `code` |
| M21 | The pattern search | every pair of life facts, confirmed in three worlds, the rules set aside, what explains each link (ANALYSIS "The pattern search", §9.14, D-025) | `spec`, `code` |

Rules for every milestone:
- Nothing from `static/design/reference/` or `static/design/archive/` is imported by the app.
  They are pictures of the intent; the app is written properly, with tests.
- A new object or component goes to `toy.js` / `base.css` and the style guide first, in its own
  commit (`app/CLAUDE.md`).
- Update `docs/ARCHITECTURE.md` (layout, `meta.json`, `summary.json`, `digest/`) and `README.md`
  (how to start the app) in the milestone that makes them true, not before.

---

## 11. Testing

- `python -m pytest -q` must pass before every commit. New tests go in `tests/test_app_*.py`.
- Use small synthetic runs: `analysis/fake_run.py` writes a folder with the engine's schema in
  a second; for anything involving the launcher, run the real engine for 2 years with
  `--n0 100` in a temporary directory. Tests never touch the real `runs/`; every app module
  takes the runs directory as an argument.
- Server tests start the server in a thread on port 0 and call it with `urllib`.
- The shell itself (`app.js`: start, routing) is driven in a real browser by `tests/test_app_deeplink.py`
  (playwright with its chromium; skipped without them).
- What must be tested: catalog grouping and labels (two seeds → one world; one changed key →
  one experiment with the default as reference; older version → not comparable); typical seed;
  summary values against hand-computed numbers on a tiny table; delete `logs` then restore
  gives back identical files; a run id with `..` or a slash
  is rejected; a queued job ends as a run with a summary; a cancelled job leaves no folder;
  names are stable for a given seed and id; river data matches the yearly rows; each rule's
  curve equals the model function it wraps; every panel in `chapters.yaml` is reachable.
- After each milestone with a visible page, open it in the browser preview, compare it with the
  reference mockup and the checklist of `app/DESIGN.md` §11, and check the
  "Done when" lines of §9 on a real run (`runs/fstable_s42` for long histories, `runs/_found_t`
  for a 5-year smoke test).

---

## 12. Decided and still open

**Decided by the owner (2026-12-03):**
- One local app; it loads a run when it is opened, not all runs at start; runs can be launched
  and deleted from the app; a plan is written first and another agent builds it (D-015).
- The look is Wooden World (D-016).
- Every panel of §8.3 except T4 and T9 (later); all 17 notions seen in four chapters; runs write
  their findings and the app only reads them; the registry is in Python and the explanation is
  read from MODEL.md; the app replaces every old page; KaTeX for equations; only current-version
  runs are shown; the 20-seed baseline comes later; interface in English (D-017).
- **The story and the layout (D-018):** one experiment as six chapters on one island; the world
  is the page; every object has an inside; menu = signs hanging from a branch; family tree =
  roots under the lifted island; a workbench for side-by-side charts. `app/LAYOUT.md` is the
  source of truth and `app/static/design/reference/mockup.html` the reference.
- Version 0 = M0 to M5 (§10).

**Defaults until the owner says otherwise:**
1. Standard-library server, no new dependency.
2. Deletion goes through a trash, no protected runs.
3. Surnames follow the father's line (to match the village replay). It is only a label.
4. Bets are stored in Git under `findings/bets.yaml`.
5. Hypothesis tests start with MODEL.md C5, then ANALYSIS 1 and 5.

**Decided by the owner for M8 (2026-12-04):**
- The people's sample is the lenses' homes (households whose id is a multiple of
  `lenses.sample_every`), the same homes as The years.
- Family roots: the last `people.roots_thick` = 3 generations one by one; older ancestors
  (about 1,000 per person after 300 years) as one bundle per great-great-grandparent (≤ 16),
  thickness ∝ √(people in it). Founder bundles were tried first and dropped: a person
  descends from about 360 founders, the largest at about 1.3 % (ANALYSIS.md); the founder
  shares are said in the sheet instead. The server computes the layout.
- Z5 is deferred past M8 (no new engine logging now); the house's inside shows
  `hh_income_year`, `hh_food_year`, `hh_comfort_year`.

**Decided by the owner for M10 (2026-12-04):** "by generation" is its own board; worlds are
compared with a band and Welch's d only from 3 seeds per world, and seed 11 is run for both
reference worlds; P8 uses two chosen traits; none of the old report's leftovers is ported
(survival against Gompertz, the written findings list, the birth waves, the world tab's text).

**Decided by the owner for M11 (2026-12-07):** the Gazette only; the Atlas waits for sweeps
worth comparing. The Gazette lives in the world: a stand at the square, a paper boy while Play
runs, an archive to flip, a time-lapse; a playful village-paper tone. The app is for seeing
the runs and enjoying them, not for analysing or fixing them.

**Decided by the owner for M12 (2026-12-08):** build all three, in the order T7, T6, T5.
- T7: "Put the runs on the board" draws what the runs did over the formula's prediction
  (registry `prediction(cfg)`); first the neutral gene variance V* = N_e μ σ_m² against the
  digest's variances by generation and the Malthusian N* against the population; others only
  if they come for free (Gompertz survival did); the current world's runs, one line per seed.
- T6: "you build the family": adults, children, traits and money with sliders; the real
  engine (a founders mode and a frozen market population, never a copy of the rules) runs that
  household alone a few years at a fixed food price; its pegs eat, work, tire and smile day by
  day in a little house at the meadow's edge, the daily curves filling beside it; seeded, a few
  seconds for 3 years.
- T5: "one pass": each downstream rule recomputed once, in arrow order, for a typical person of
  the run (its median inputs); no feedback loop; the paths pulse and the huts show ↑ or ↓, gently.
- The spirit: "We're not here to fix the runs. We're just here to see the runs and how fun they are."

**To settle at the start of the milestone concerned (the owner said: later):**
- M3: the exact registry fields for a room, and how fine the precomputed slider grid is.
- Z5 "a household's year": add household-level logging (savings, child costs, gifts per
  year: a spec change and more disk) or drop the panel? The owner chose to build it (2026-12-22); the spec
  is MODEL.md A9.1 and §9.3.
- ~~Which outcomes are the four "headline numbers"~~: kept as population, Gini of wealth, mean
  happiness, λ₂ (owner, 2026-12-04).
