# Life Sim — the app: build plan

Status: **plan, nothing built yet** ([D-015](../Work%20History/decisions/D-015-local-app.md)).
This file is written so that an agent who was not in the design discussion can build the app
milestone by milestone. Read `CLAUDE.md` first (math first, Git, Work History), then this file.

**Look and feel:** the app follows the Wooden World design system in `app/` (read
`app/CLAUDE.md`, `app/VISION.md`, `app/DESIGN.md`; decision D-016). Where this file and
`app/DESIGN.md` disagree on visuals, `app/DESIGN.md` wins.

Clickable mockups of every room: open `docs/mockups/idea-gallery.html` in a browser. The
mockups show the intended interaction. Their data is invented, except "The Machine", whose
equations and values come from `MODEL.md` Part A.

---

## 1. What the app is

One local web app that replaces the scattered views (`report.html`, `replay.html`, `sea.html`,
PNG family trees) with a single place to:

1. **see the rules**: every big notion, what impacts it, how, and move its parameters;
2. **see results** across many runs;
3. **follow families** and find interesting lives;
4. **play**: predict before looking, then check;
5. **manage runs**: list them, open one, launch new ones, delete old ones.

It is a tool for the owner on his own machine. No accounts, no internet, no deployment.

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
  (the pattern already used by `analysis/pages/life_v2.py`). If a system has no pure function
  for a curve, refactor the system to expose one and keep its tests green; do not copy the formula.
- **Load on click.** At start the app reads only small summaries. The heavy logs of a run are
  read when the owner opens that run.
- **Every number is a parameter.** App settings (port, workers, burn-in, cache size…) live in
  `config/app.yaml`, mirrored in a new section of `docs/PARAMETERS.md`.
- **Keep previous behavior working.** `analysis/report.py`, `replay.py`, `sea.py` keep working
  from the command line. The app links to their output; it does not replace them yet.
- **No build step.** Plain HTML, CSS and JavaScript modules served as static files. Charts are
  hand-drawn SVG or canvas, as in `analysis/replay/template.html`. No CDN (the app works offline).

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
app/
  __main__.py              python -m app  -> starts the server, prints the URL
  server.py                http.server.ThreadingHTTPServer bound to 127.0.0.1; routes /api/* and static files
  catalog.py               scans runs/, builds runs -> worlds -> experiments (section 4)
  runstore.py              lazy access to one run (wraps analysis.load.Run), LRU cache, per-run JSON cache
  jobs.py                  queue of runs to launch; one subprocess per run (section 6)
  trash.py                 delete, restore, empty trash, protected runs (section 7)
  notions.py               registry of the notions shown in The Machine (section 8.2)
  rooms/                   one module per room, each exposes functions returning JSON-ready dicts
    saga.py  gazette.py  atlas.py  bets.py  newborn.py  twins.py
  static/
    index.html  app.js (router, top bar, fetch helper)
    theme/tokens.css  theme/base.css   design system (exists, see app/DESIGN.md)
    lib/toy.js         drawing kit and mouse reactions (exists)
    rooms/library.js  machine.js  saga.js  gazette.js  atlas.js  betting.js  newborn.js  twins.js
    lib/plot.js            shared SVG line plot, heat map, river (from the mockup)
analysis/
  summary.py               writes summary.json for one run (new, section 4.2)
  names.py                 deterministic names for people (new, section 8.3)
tests/
  test_app_*.py            one file per milestone (section 10)
```

- `app/` imports `analysis/` (add the path the way `analysis/pages/life_v2.py` adds `src/`).
  Reuse `analysis/load.py` (`Run`, `gini`, `mobility_pairs`, `rank01`…), `analysis/stories.py`,
  `analysis/biography.py`, `analysis/replay.py` (`rebuild_households`) before writing anything new.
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
runs/<run_id>/app_cache/  JSON built on demand by the rooms; safe to delete            (new)
runs/_running/<job_id>/   a run being computed; renamed to runs/<run_id>/ when it succeeds
runs/_trash/<run_id>__<timestamp>/   deleted runs, until the trash is emptied
runs/_jobs.json           the queue (pending, running, done, failed, cancelled)
```
Folders starting with `_` are not runs, **except** the existing test runs (`_t1`, `_fam3`…),
which the catalog lists under a "scratch" group so the owner can delete them. `_running` and
`_trash` are never listed.

Run ids stay flat and readable, in the existing style: `<label>_s<seed>` (for example
`tau0.3_s7`). The label is typed by the owner or generated from the config diff. If the id
exists, append `-2`, `-3`…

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
Built at server start and after every job or deletion. No state is stored: everything is
recomputed from the run folders, so a folder copied in by hand just appears.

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
7. **Comparable** = `version` equals the current `sim.VERSION`. Other runs are kept, in a
   collapsed "older model versions" section.

---

## 5. API

All under `/api`. Errors are `{"error": "plain sentence"}` with a 4xx status.

| Method and path | Returns or does |
|---|---|
| `GET /catalog` | experiments → worlds → runs, each run with its summary, flags (`protected`, `logs_deleted`, `comparable`, `typical`), disk size |
| `POST /runs/<id>/summarise` | computes `summary.json` |
| `GET /runs/<id>/overview` | yearly series for the run page: population, mean H, Gini, food price (one point per year, from `daily` and `yearly`) |
| `GET /runs/<id>/views` | which classic views exist (`report/report.html`, `replay.html`, `sea.html`); `POST /runs/<id>/views/<name>` builds one by calling the existing script's `build`/`main` |
| `GET /runs/<id>/person/<pid>` | name, dates, traits, yearly path (wealth rank, H, effort, skill, edu), events, the text of `biography.story` |
| `GET /runs/<id>/family/<pid>` | the river data of §8.3 for the founder line containing `pid` |
| `GET /runs/<id>/casting` | the notable families and people of §8.3 |
| `GET /runs/<id>/gazette?issue=<k>` | headlines of decade k (§8.4) |
| `GET /runs/<id>/newborns?year=<y>` and `POST /runs/<id>/newborns/reveal` | §8.7 |
| `GET /model/graph` | notions and edges of The Machine (§8.2) |
| `GET /model/notions/<name>` | equation, text, parameters, sliders |
| `POST /model/curve` | body: notion, slider values, optional `run_id` → the series to draw |
| `GET /atlas?experiment=<key>&outcome=<key>` | grid or line of worlds with mean and spread over seeds (§8.5) |
| `GET /bets`, `POST /bets`, `POST /bets/<id>/reveal` | §8.6 |
| `GET /params` | the launch form: sections, keys, default values, types, help text |
| `POST /jobs` | queue runs (§6); `GET /jobs` lists them with progress; `POST /jobs/<id>/cancel` |
| `POST /runs/<id>/delete` | body `{"mode": "logs" \| "all"}` (§7) |
| `POST /runs/<id>/protect` | body `{"protected": true \| false}` |
| `GET /trash`, `POST /trash/<name>/restore`, `POST /trash/empty` | §7 |

`runstore.py` keeps at most `server.open_runs` `Run` objects in memory and writes each room's
derived JSON to `runs/<id>/app_cache/<room>-<key>.json`, so the second visit is instant.
The cache file name includes the app's cache version constant; bump it when a room's output changes.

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
- **Seeds**: a list, default `42, 7, 11` (the project's convention so far) or "n seeds from 1".
- **Years** and **N₀** (these are `sim.years` and `sim.n0`).
- Optionally **sweep** one or two fields: give a list of values for each. The app queues the
  cartesian product × seeds. This is how an experiment for the Atlas is created.

Before confirming, the form shows the number of runs, the **estimated time** and the
**estimated disk use**. Estimate from the catalog: median of `runtime_s / (years × n0)` and of
`bytes / (years × n0)` over summarised runs of the current version, times the new
years × n0, with time divided by `min(max_workers, number of runs)`. With no reference run,
use 2.3 s and 180 kB per (year × 1000 people).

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
- **Success** (exit code 0): rename `runs/_running/<job_id>` to `runs/<run_id>`, run
  `analysis/summary.py` on it, refresh the catalog.
- **Failure** (non-zero exit, for example a broken invariant): keep the folder as
  `runs/<run_id>` (the CLI already writes the logs for debugging), mark the job failed with
  the last output lines. The run shows in the catalog with a "failed" flag.
- **Cancel**: terminate the subprocess, remove its `_running` folder.
- `runs/_jobs.json` is rewritten at every state change. At server start, jobs marked
  running are marked "interrupted" and their `_running` folders removed; pending jobs are
  **not** restarted automatically (the owner presses "resume queue").
- Parameter validation happens before queueing: unknown key → error (same rule as
  `config.set_value`), value of the wrong type → error.

---

## 7. Deleting runs

- **Two modes.** `logs`: remove the parquet files, `report/`, `replay.html`, `sea.html` and
  `app_cache/`; keep `config.yaml`, `meta.json`, `summary.json` and set `logs_deleted: true`.
  The run still counts in the Atlas and the bets but cannot be opened in the Saga.
  `all`: remove the run entirely. The dialog offers both; `logs` is preselected.
- **Trash.** Nothing is erased at once. Deleted files are moved to
  `runs/_trash/<run_id>__<timestamp>/` (same structure). `restore` moves them back (for a
  `logs` deletion, it merges the files back and clears the flag). `empty` erases the trash
  for good, after a confirmation that states the number of runs and the size.
- **Protected runs.** A run is protected when (a) its id appears in any `findings/F-*.md`
  (search for `runs/<id>`, and expand the notation `runs/name_s{42,7,11}` used there), or
  (b) the owner protected it (an empty file `runs/<id>/.protected`). A protected run cannot
  be deleted until the owner unprotects it; for case (a) the dialog names the finding.
- Bulk actions in the Library: select several runs, or "all scratch runs", "all runs of an
  older model version", "all non-typical seeds of this world (logs only)".
- The Library shows disk use per run, per world, in the trash, and in total.

---

## 8. The rooms

A top bar is always visible: the room tabs, the **current world** (and the seed in use), and
the job indicator ("3 running, 12 waiting"). The current world follows the owner from room to
room and is kept in `localStorage`. Each room states which level it works at.

| Room | Level | Needs full logs |
|---|---|---|
| Library | all runs | no |
| The Machine | none, or one run for real people | optional |
| The Saga, The Gazette, Adopt a Newborn | one run | yes |
| The Atlas, The Betting Book | one experiment | no (summaries) |
| Twin Worlds | two runs | yes |

When a room needs one run, it uses the **typical seed** of the current world unless the owner
picked another. If that run's logs were deleted, it says so and offers the nearest seed that
still has logs, or "launch this run again" (same config, seed and, if recorded, a note when
the current commit differs from the run's commit).

### 8.1 Library (home page)
The catalog as a tree: experiments → worlds → runs, then "other worlds", "scratch", "older
model versions". Per world: label, number of seeds, mean ± spread of four headline numbers
(population, Gini of wealth, mean happiness, λ₂). Per run: seed, years, date, size, flags,
buttons (open, protect, delete). Buttons: "New run", "Trash". A click on a world makes it the
current world; a click on a run opens its page: identity card (version, commit, config diff),
the overview series, and links to the rooms and to the classic views (report, village replay,
La Mer des λ), built on demand.

**Done when:** the existing 80 folders are listed and grouped with readable labels in under
2 s; opening a 600-year run shows the overview in under 5 s the first time and under 1 s after.

### 8.2 The Machine (rules and parameters)
*Mockup: "The Machine".* A clickable influence map of the notions; a side panel with the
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
  Skill's S* and the wage have no standalone function today: expose them from
  `systems/labor.py` (or `work.py`) and use them in the system itself.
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

### 8.3 The Saga (families)
*Mockup: "The Saga".*

- **Names** (`analysis/names.py`): deterministic, no storage. First name: from a list of at
  least 200 per sex, index = hash(run seed, person id). Surname: each founder gets one from a
  list of at least 400 (index by founder id, a numeric suffix if the list runs out); a child
  takes the surname of its founder lineage as defined in `analysis/replay.py` (the father's
  line, else the mother's), so the Saga and the village replay colour agree. Names are labels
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
  the full "Une vie racontée" page of the report and to The Machine with this person on the bench.
- **Casting** (`GET /casting`): extend `analysis/stories.py` (which already finds the largest
  rise, the richest dynasty, the happiest, unhappiest and longest lives) with family-level
  finders, each returning a family, a caption, and the numbers behind it:
  the fall (largest drop of a lineage's mean rank over 2 generations), the climb (the
  reverse), the floor (most generations never leaving the bottom fifth), the ceiling (same at
  the top), the biggest family (most living descendants at the end), the spread gene (the
  founder whose gene variant is most over-represented at the end compared with drift,
  reusing `analysis/evolution.py`), the extinct line, the longest couple.
  Each card says how the family was selected, in one line.
- Search box: by name or id, anywhere in the run.

**Done when:** on `runs/edu_s42` (600 years) the casting returns in under 10 s the first time,
each family opens as a river, and every person's strand agrees with their yearly rows (test on
`analysis/fake_run.py` output: ranks, birth and death years).

### 8.4 The Gazette
*Mockup: "The Gazette".* One front page per `gazette.years_per_issue` years: a lead
story, three or four short ones, "the numbers" box (births, deaths, Gini and its change,
mean happiness, food price, diplomas), and a strip to move between issues.

Headlines come from **rules**, each a small function `(run, year0, year1) → list of
(score, title, text, people, rule_text)`; the page prints the `rule_text` under each headline
so the owner sees why it was chosen. The best-scoring candidates fill the page, at most one
per rule. First rules: a lineage falls or rises by 2 fifths within the decade; a person born
in the bottom fifth enters the top fifth; record food price, population, Gini (highest so
far); a year with many starvation deaths; the largest inheritance and what the heirs did with
it; the longest couple alive; the oldest person dies; the first diploma in a family; a
household with the highest λ that survives the decade. Every person named is a link to the Saga.
Text is built from templates with the run's numbers. No language model is called.

**Done when:** every decade of a 150-year run produces a page with at least three headlines,
and every number printed can be recomputed from the logs (tests for three rules).

### 8.5 The Atlas
*Mockup: "The Atlas".* Works on one experiment of the catalog.

- **Two knobs** → a heat map: one cell per world, colour = mean of the chosen outcome over
  the world's seeds, the spread shown on hover and in the side panel. **One knob** → a line
  with a band (mean ± standard deviation over seeds) and the individual seeds as dots.
- Outcome selector: any numeric key of `summary.json`, with its definition as a tooltip.
- Cells with fewer than 3 seeds are hatched: "too few seeds to trust". A missing cell shows
  "+" and opens the launch form prefilled for that world.
- Click a cell → side panel with all headline outcomes, and "enter this world" (sets the
  current world; the Saga and the Gazette then show its typical seed).
- A world of an older model version never appears in an Atlas of the current one.
- **Tipping points**: for a one-knob experiment with at least 6 values, mark the interval
  where the outcome changes by more than 3 seed-spreads between neighbours.

**Done when:** the F-001 runs (`phi1.6`, `phi2.0`, `phi2.5`) appear as a one-knob experiment
on Φ without any manual tagging, and a fresh 2×2 sweep launched from the form shows up as a
heat map when its runs finish.

### 8.6 The Betting Book
*Mockup: "The Betting Book".* The project's rule "predict first, then check" as a game.

- A bet belongs to a one-knob experiment and one outcome. The owner draws the expected curve
  **before** the result is shown: the room never displays the experiment's results until the
  bet is saved. Bets can be placed on an experiment that is still running or not launched yet.
- Saved to `findings/bets.yaml` (tracked in Git, because a prediction written before the
  result is evidence): id, date, experiment key, outcome, the drawn points, an optional
  sentence "why I think so", the commit.
- **Reveal**: the simulation curve (mean and band over seeds) is drawn on top, and the
  **theory** curve when the notion has a mean-field prediction registered in `app/notions.py`
  (few do today; without one, the game has two players). Score = mean absolute error in units
  of the seed spread. A scoreboard keeps the history: owner, theory, per bet and over time.
- A bet is never edited after reveal. A new bet on the same question is a new entry.

**Done when:** a bet placed before a sweep is revealed after it; `findings/bets.yaml`
round-trips; the room refuses to show results for an experiment with an unrevealed bet.

### 8.7 Adopt a Newborn
*Mockup: "Adopt a Newborn".* On a finished run, the room picks a birth year after the
burn-in (or the owner chooses one) and shows 6 to 10 babies born that year, chosen to cover
the range of parents' wealth and of intelligence: name, parents' class, the seven traits as
bars, number of siblings. The question is one of: in the top fifth at 50; happier than the
median over their life; most descendants at the end. The owner picks, the room reveals each
life (rank at 50, lifetime happiness, children, one line from `biography.story`, link to the
Saga) and the score. It then states how simple strategies would have scored on **all** babies
of that cohort ("pick the richest parents", "pick the most intelligent", "pick the most
disciplined"), which is the real lesson. Only babies whose outcome is known are offered
(for the first question: born at least 50 years before the end and alive at 50 or dead before).
The server never sends outcomes to the page before the reveal request.

### 8.8 Twin Worlds
*Mockup: "Twin Worlds".* Two worlds, same seed, one rule changed, side by side: the same
founding families followed through the generations (mean rank per generation, then the
river of each on click).

**This room depends on an engine change and comes last.** Today one RNG stream feeds every
system, so two runs with the same seed share only their founders, and only if founders are
drawn before anything that depends on the changed parameter. `REPORTING.md` §4 proposes one
RNG stream per system ("common random numbers"). Before building the room:
1. write that change as a decision and in `MODEL.md`/`ARCHITECTURE.md` (it changes every
   history, so it bumps `VERSION`);
2. add a test: two runs with the same seed and a different `family.tau` have identical founders.
The room must always say that only the founders are the same people, show one pair as a
story, and show the distribution over all available seed pairs as the conclusion.

---

## 9. Build order

Each milestone is useful alone, ends with green tests, a Work History entry and commits
(`CLAUDE.md`). Do them in order; do not start a milestone before the previous one is done.

| # | Milestone | Contents | Commit areas |
|---|---|---|---|
| M0 | Foundations | `meta.json` gets `commit`, `dirty`, `created`; `analysis/summary.py`; `config/app.yaml` + PARAMETERS section; `app/catalog.py` with tests on fake runs | `code`, `analysis`, `test`, `spec` |
| M1 | Shell and Library | server, static shell, top bar, catalog tree, run page with overview, lazy loading and cache, links to classic views | `code` |
| M2 | Delete | trash, two modes, protected runs, bulk actions, disk use | `code` |
| M3 | Launch | params form, queue, progress, cancel, estimates, sweeps | `code` |
| M4 | The Saga | names, river, person panel, casting, search | `analysis`, `code` |
| M5 | The Gazette | rules, issues | `analysis`, `code` |
| M6 | The Machine | notions registry, graph, workbenches, person on the bench | `code` (+ `spec` if a system is refactored) |
| M7 | The Atlas | heat map and line, outcome selector, tipping points, missing cells | `code` |
| M8 | Games | Betting Book, then Adopt a Newborn | `code`, `findings` |
| M9 | Twin Worlds | RNG streams (decision + spec first), then the room | `spec`, `code` |

Update `docs/ARCHITECTURE.md` (layout, `meta.json`, `summary.json`) and `README.md` (how to
start the app) in the milestone that makes them true, not before.

---

## 10. Testing

- `python -m pytest -q` must pass before every commit. New tests go in `tests/test_app_*.py`.
- Use small synthetic runs: `analysis/fake_run.py` writes a folder with the engine's schema in
  a second; for anything involving the launcher, run the real engine for 2 years with
  `--n0 100` in a temporary directory. Tests never touch the real `runs/`; every app module
  takes the runs directory as an argument.
- Server tests start the server in a thread on port 0 and call it with `urllib`.
- What must be tested: catalog grouping and labels (two seeds → one world; one changed key →
  one experiment with the default as reference; older version → not comparable); typical seed;
  summary values against hand-computed numbers on a tiny table; delete `logs` then restore
  gives back identical files; a protected run refuses deletion; a run id with `..` or a slash
  is rejected; a queued job ends as a run with a summary; a cancelled job leaves no folder;
  names are stable for a given seed and id; river data matches the yearly rows; each Machine
  curve equals the model function it wraps.
- After each milestone with a visible page, open it in the browser preview and check the
  "Done when" lines of §8 on a real run (`runs/edu_s42` for long histories, `runs/_found_t`
  for a 5-year smoke test).

---

## 11. Decided and still open

**Decided by the owner (2026-12-03):** one app; it does not load all runs at start but loads
a run when it is opened; runs can be launched and deleted from the app; this plan is written
first and a cheaper agent builds it.

**Proposed here and used as defaults until the owner says otherwise:**
1. Standard-library server, no new dependency.
2. Deletion goes through a trash; runs cited in findings are protected; "delete logs, keep
   summary" is the preselected mode.
3. Surnames follow the father's line (to match the village replay). It is only a label.
4. Interface text in English, all strings in one file per room so it can be switched to
   French (the current report pages are in French).
5. Build order of §9: Library, delete and launch first, then the Saga.
6. Bets are stored in Git under `findings/bets.yaml`.

**Open questions:**
- Should the three-tab report, the village replay and La Mer des λ later become rooms of the
  app, or stay as separate pages linked from the run page?
- Which outcomes are the four "headline numbers" of a world (now: population, Gini of
  wealth, mean happiness, λ₂)?
- The baseline of `REPORTING.md` §4 (default config × 20 seeds of 150 years: about 2 h of
  computing, so roughly 15 to 20 min on 8 workers) would give every number a "is this luck?" reading. Launch it once M3 works?
