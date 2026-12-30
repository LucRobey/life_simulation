# Life Sim — code architecture (v1)

How the code is organized. The math lives in `MODEL.md`; this file describes the code and
the data it writes.

## Layout
```
config/default.yaml        every parameter (mirrored in docs/PARAMETERS.md)
src/lifesim/
  config.py                load YAML config into a nested dict-like object
  state.py                 State: struct-of-arrays for persons and households (NumPy)
  sim.py                   World: owns state + RNG, runs systems in a fixed order each day
  luck.py                  who draws what: one sequence (default) or each person's own dice (MODEL A15)
  genetics.py              genes: founders, Mendelian copy + mutation, trait = sigmoid(gene)
  hall.py                  the village hall's books: coins, land, harvest (MODEL A16, off by default)
  ledger.py                money accounting (all money flows in/out of the world)
  invariants.py            checks run every day (or every K days)
  logger.py                events, yearly person snapshots, daily aggregates -> parquet
  systems/                 one file per mechanism; each declares READS / WRITES
  __main__.py              CLI: python -m lifesim run ...
tests/                     unit tests, analytic prediction tests, determinism
check.py                   is the project healthy? also called by the Git locks in .githooks/
project_checks.py          the rules of this project a script can judge (systems apart, no new numbers)
analysis/                  biography.py, stories.py, compare.py (runs side by side), leslie.py (demography),
                           twins.py (twin worlds: who is who, when two lives part),
                           atlas.py (one number along one knob, or over two: the twist),
                           screen.py (which knobs matter: E, B, the runs to make),
                           screen_power.py (what the screen can see: smallest visible shift, λ₂'s floor),
                           character.py (F-010: what each trait is worth, work for pleasure or for money),
                           catchup.py (F-011: can a poor able child pass a rich coasting one, leaving home),
                           luck_check.py (do the two lucks obey the same laws? A15),
                           evolution.py (Price equation, drift benchmark, gene trajectories),
                           summary.py (summary.json), digest.py (digest/), settings.py (config/app.yaml),
                           mobility.py (mobility per era), selection.py (genes per generation, winners),
                           customs.py (customs over generations), relations.py (the relation explorer),
                           landscape.py (fitness landscape, personality map),
                           detectors/ (one module per finding detector: digest/insights.json)
app/                       the local app (docs/APP.md): python -m app; catalog.py, server.py, static/,
                           launch.py (the launch form), jobs.py (the queue of runs), trash.py (deleting runs)
config/app.yaml            app settings (docs/PARAMETERS.md Part C)
runs/<run_name>/           outputs of one run (not tracked in git)
runs/_running/<job_id>/     a run being computed by the app's queue; renamed runs/<run_id>/ when it succeeds
runs/_trash/<run_id>__<t>/  deleted runs or logs (docs/APP.md 7) until the trash is emptied
runs/_jobs.json            the app's queue: every job and its state
```

Run from the project root (PowerShell):
```
$env:PYTHONPATH="src"; python -m lifesim run --config config/default.yaml --years 100 --seed 42 --out runs/demo
python -m app          # the app: http://127.0.0.1:8766
```

Note: pandas cannot be imported on this machine (Windows application control blocks one of
its DLLs). Code uses NumPy + pyarrow + matplotlib only.

## Daily order of systems
0. market (food price from population) → 1. needs (hunger rises, possessions wear) → 2. work (effort, wage, skill, fatigue) →
3. pension → 4. spending (household solver: food, comfort, savings) → 5. aspiration →
6. happiness → 7. mortality + inheritance → 8. births → 9. lifecycle (leave home at 18,
retire at R) → 10. pairing → then ledger check, invariants, logging.
Leaving home runs before pairing so a new adult never pairs from their parents' home
(bug found by the invariant "partners in different households").
With a village hall (A16): harvest before the market, the grain store after it, tax and spending after the pension.

## Output format (`runs/<run>/`)
All tables are parquet files (read with `pyarrow.parquet.read_table(path).to_pydict()` or
`.column(name).to_numpy()`).

### `config.yaml`, `meta.json`
Exact config used; meta = seed, years, n0, runtime_s, version, n_persons_ever, invariant_errors,
and (written by the CLI) commit (`git rev-parse HEAD` or null), dirty (uncommitted changes),
created (ISO date and time).
A run that failed in the app's queue also has `failed.json` (exit code, last 50 lines of output).
`summary.json` (analysis/summary.py) gets `logs_deleted: true` when its logs went to the trash.

### `daily.parquet` — one row per day
| column | meaning |
|---|---|
| day, year | day index (int), year = day/365 (float) |
| pop, n_households, n_children, n_workers, n_retired | counts of living people (children < 18, workers 18..R-1, retired ≥ R) |
| births, deaths, deaths_starvation | events that day |
| mean_H | mean happiness of living people |
| mean_hunger | mean hunger after eating |
| mean_effort, mean_skill, mean_wage | over workers |
| mean_lambda | mean shadow price of money (households) |
| p_food | today's food price (Malthusian limit, A10) |
| total_money | sum of household money |
| wages, pensions, food_spend, comfort_spend, tuition, estate_lost | money flows that day |
| n_couples | number of couples |

### `yearly.parquet` — one row per living person at the end of each year
| column | meaning |
|---|---|
| year | int (end of year y) |
| id, sex (0 = F, 1 = M), age | |
| hh, n_hh | household id and its size |
| partner, mother, father | ids, −1 if none |
| money_hh, money_pc | household money, and per member |
| K_pc, aspiration | comfort stock per member, household aspiration |
| skill, effort_mean, H_mean, hunger_mean, wage_mean | person's yearly means (wage = daily wage) |
| hh_income_year, hh_food_year, hh_comfort_year | household money flows over the year |
| hh_start_year, hh_inherited_year, hh_brought_year | household money when the year began; inherited; brought in by a person (gift on leaving home, a partner's money) (MODEL A9.1; absent from runs made before 2026-12-22) |
| hh_food_minors_year, hh_tuition_year, hh_given_year, hh_minors | the part of the food the minors ate; tuition; gifts to leavers; minors in the home at the year's end (same) |
| lambda_mean | household shadow price of money, yearly mean |
| I, D, A, W, P, C, G | traits (= sigmoid of the genes) |
| g_I … g_G | trait genes (logit scale) |
| care_mean, n_children, edu, school | yearly mean care load; living children; completed education level; level being studied (0 = none) |
| g_b_age, g_b_gap, g_b_wealth, g_b_wage, g_b_happy, g_b_similar, g_theta | preference genes of the love market (A11) |

### `pairs.parquet` — one row per couple formed
day, a (searcher), b (partner), sex_a, age_a, age_b, wage_a, wage_b, wealth_a, wealth_b ((money +
possessions) per member of their households; `money_a/b` = money only in runs before step 3b), H_a, H_b, similarity (1 − mean |trait difference|). For assortative mating.

### `events.parquet` — one row per event
| column | meaning |
|---|---|
| day, year | when |
| type | `birth`, `death`, `pair`, `leave_home`, `inherit`, `estate_lost`, `orphan_moved`, `retire` |
| person, other | ids (−1 if none) |
| value | number (see below) |
| info | short string |

- `birth`: person = child, other = mother, value = father id, info = ""
- `death`: person, value = age, info = cause (`old_age` or `starvation`)
- `pair`: person, other = partner
- `leave_home`: person, value = new household id
- `inherit`: person = heir, other = deceased, value = amount
- `estate_lost`: person = deceased, value = amount (no heirs)
- `orphan_moved`: person = child, value = new household id
- `retire`: person, value = age
- `gift`: person = leaver, value = money given, info = goods given
- `school_start`, `school_done`, `school_fail`, `school_dropout`: person, value = level

### `summary.json` — the run card (written by `analysis/summary.py`)
A few dozen headline numbers over the years after burn-in, null when not computable; the keys
and their definitions are in `docs/APP.md` §4.2. Readers must tolerate new keys.

### `digest/` — precomputed series (written by `analysis/digest.py`)
- `yearly_quantiles.parquet`: one row per (year, group, column) with n, mean, q10, q50, q90;
  group = `all` or `wealth_1` … `wealth_5` (within-year fifths of money_pc + K_pc).
- `yearly_totals.parquet`: one row per year (digest_version 3):
  - from `daily.parquet`: pop, n_households, n_couples (on the year's last day); births, deaths,
    deaths_starvation (sums over the year); p_food (mean over the year's days);
  - from `yearly.parquet`: gini_wealth (money_pc + K_pc), gini_money (money_pc), diploma_share
    (edu ≥ 1 among people aged `edu_age` and over);
  - from `events.parquet`: age_death_mean, age_death_median (deaths of that year).
  A number the run did not log is NaN. `digest.version(run)` returns the version written.
- `mobility.json` (from digest v4, M6; written by `analysis/mobility.py`): the parent → child
  wealth-fifth matrix `P` (rows sum to 1) with `counts`, `lambda2`, `memory` (−1/ln λ₂, null when
  λ₂ ≥ 1), `rank_slope` and its OLS `rank_slope_se` (M7), `n_pairs`, for the whole run (`all`) and per era of `mobility.era_years` of the
  children's birth years (`eras`: `from`, `to`); an era with fewer than `mobility.min_pairs` pairs has
  `too_few: true` and a `say` sentence instead of numbers (docs/ANALYSIS.md "Mobility per era").
- Digest v4 (M5, written by `analysis/selection.py`, MODEL.md C1.1 and C5.5; columns in its doc):
  - `genes.parquet`: one row per (generation, gene): n, w̄, Var w, N_e, mean, V, selection S,
    transmission T, Δz̄ = S + T, se and z of S, the drift funnel D and σ_k, and the gene's pooled
    Z, r_drift (|D| / 2σ at the last generation) and K;
  - `gradients.parquet`: one row per (generation, gene): joint Lande–Arnold β, se, t, R²;
  - `people.parquet`: one row per person: sex, birth, reached 18, children who reached 18, mean
    wealth rank and happiness over the adult years, in the C5.5 population, first genome (g_*);
  - `winners.parquet`: winners by criterion (trait shifts in SDs, overlaps, Spearman ρ);
  - `insights.json`: `{detectors, cards}`, one card per finding, written by the detectors of
    `analysis/detectors/` (card format in `detectors/cards.py`, docs/APP.md §8.5).
- Digest v5 (M7, written by `analysis/hypotheses.py`, MODEL.md C5.6): `hypotheses.parquet`, one
  row per prediction's test or part: e, se, z, n, verdict (supported, refuted, undecided, not
  testable yet), the word shown, its numbers in words, what an untestable one waits for; the
  detector `detectors/hypotheses.py` turns each test into one card (lens P6).
- Digest v7 (MODEL.md C5.6, "ANALYSIS 6"): `hypotheses.parquet` gains the rows AN.6a and AN.6b (rich but
  unhappy), computed from `people.parquet` with the regression of `analysis/character.py`; 27 rows.
- Digest v8 (MODEL.md C5.6, "ANALYSIS 1"): the row AN.1 becomes AN.1a (the same numbers) and AN.1b (effort on
  the need for money within one life); 28 rows.
- Digest v9 (MODEL.md C5.6, "ANALYSIS 2"): the row AN.2 is tested. It reads the `leave_home` events and the yearly
  table, with the family errors of `analysis/catchup.py`; still 28 rows.
- `meta.json`: digest_version, groups, columns, quantiles.
