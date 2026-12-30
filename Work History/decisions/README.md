# Decisions index

| # | Date | Decision | Status |
|---|---|---|---|
| [D-001](D-001-initial-spec.md) | 2026-11-30 | Adopt the initial spec written from the design chat | Accepted |
| [D-002](D-002-no-food-production.md) | 2026-11-30 | No food production: wages come from outside, food is bought at a fixed price | Accepted (in MODEL.md Part A) |
| [D-003](D-003-project-organization.md) | 2026-11-30 | `docs/` for documentation, `Work History/` for logs and decisions | Accepted |
| [D-004](D-004-project-layout.md) | 2026-11-30 | Project layout (config, src, tests, analysis, findings, runs); NumPy/pyarrow, no pandas | Accepted |
| [D-005](D-005-decisions-maximize-happiness.md) | 2026-11-30 | Households and workers maximize ln H; λ = shadow price of money | Accepted |
| [D-006](D-006-valuing-stocks.md) | 2026-11-30 | Durables valued by user cost; savings by a 30-day security horizon with a floor | Accepted |
| [D-007](D-007-v1-placeholders.md) | 2026-11-30 | v1 scope; random pairing, outside pension, money-independent births as placeholders | Accepted |
| [D-008](D-008-mendelian-genome.md) | 2026-11-30 | Mendelian genome (copy + mutation, trait = sigmoid(gene)) replaces averaged traits | Accepted |
| [D-009](D-009-v2-evolution-design.md) | 2026-11-30 | v2 design: evolving preferences for love and children, "perception not opinion", care fatigue | Accepted |
| [D-010](D-010-malthusian-limit.md) | 2026-12-01 | Malthusian limit: food price ∝ (N/N_ref)^η, wages anchored to base price | Accepted |
| [D-011](D-011-git-workflow.md) | 2026-12-01 | Work through Git: small logical commits, one log entry ≈ one commit, push each task | Accepted |
| [D-028](D-028-locks.md) | 2026-12-27 | Every change through a branch and a pull request, only the owner merges, locks hold the rules (completes D-011) | Accepted |
| [D-029](D-029-run-representation.md) | 2026-11-30 | Represent a run as inputs → observables → verdicts against pre-registered hypotheses (docs/REPORTING.md) | Proposed |
| [D-012](D-012-love-market.md) | 2026-12-01 | Love market: 7 preference genes, relative perception, two-sided acceptance, no age limit | Accepted |
| [D-013](D-013-indexed-pension.md) | 2026-12-01 | Pension indexed on the food price (1.2 days of food), so old-age starvation does not set the population | Accepted |
| [D-014](D-014-stable-founders.md) | 2026-12-02 | Founders from the stationary age pyramid, in viable families, still equal in endowment | Accepted |
| [D-015](D-015-local-app.md) | 2026-12-03 | One local app (rules, results, families, games; launch and delete runs), planned in `docs/APP.md` | Accepted (plan only) |
| [D-016](D-016-wooden-world.md) | 2026-12-03 | The app looks like "Wooden World"; its design rules, tokens, drawing kit and style guide live in `app/` | Accepted |
| [D-017](D-017-app-sections.md) | 2026-12-03 | App = six sections (Theory, Big picture, Zoom, Patterns, Runs, Play), notion × lens grid as home, preset views; runs write insights, the app only reads | Accepted (names and navigation changed by D-018) |
| [D-018](D-018-world-is-the-page.md) | 2026-12-03 | The app is one story on one island (six chapters in a loop); the world is the page, every object has an inside; `app/LAYOUT.md` is the source of truth | Accepted |
| [D-019](D-019-parallel-milestones.md) | 2026-12-03 | Two app milestones with separate subjects may be built at once by sub-agents on their own branches; the lead agent merges and checks; tests run with `-n auto` | Accepted |
| [D-020](D-020-personal-luck.md) | 2026-12-11 | Personal luck (option `sim.luck`): each person carries their own dice, so twin worlds stay comparable | Accepted |
| [D-021](D-021-birth-gap.md) | 2026-12-11 | A mother's births are at least 270 days apart (`family.birth_gap`); model v1.8 | Accepted |
| [D-022](D-022-subjects-and-lessons.md) | 2026-12-22 | Nine subjects across the six chapters, each with a five-step maths lesson (MODEL C9); food first | Accepted |
| [D-023](D-023-living-island.md) | 2026-12-22 | The living island: the island fills the window, a village with streets, lived years, chapters that change on the same island | Accepted |
| [D-024](D-024-experiment-room.md) | 2026-12-22 | The experiment room: one number chosen before the runs, pairs of twin worlds, four possible answers | Accepted |
| [D-025](D-025-pattern-search.md) | 2026-12-22 | The pattern search: every pair of life facts, luck measured between worlds, confirmed in three, four labels | Accepted |
| [D-026](D-026-keeper-separate-app.md) | 2026-12-23 | The Keeper becomes a small app of its own (`keeper/`), not a room of the main app | Accepted |
| [D-027](D-027-the-mayor.md) | 2026-12-23 | The Mayor: a village hall in the model (off by default), and a game of its own in `mayor/` | Accepted |

## Open questions (not decided yet)
- ~~Urgency vs. happiness~~ → decided in D-005.
- ~~Order within a day~~ → fixed in `docs/ARCHITECTURE.md` (implementation choice).
- ~~Households~~ → defined in MODEL.md A1 (children count fully in food needs; no double count).
- **Neighbors:** what social network or geography defines "neighbors" (needed for love,
  wage information, envy θ). Not built in v1.
- **Savings and retirement:** v1 saves only for "security" over 30 days and relies on an outside
  pension. Real planning needs the Bellman module. Should the pension stay?
- **The app:** open questions in `docs/APP.md` §12 (the headline numbers were kept, 2026-12-04; household logging for Z5 was approved and built, 2026-12-22).
- **Calibration targets:** what should a "realistic" run look like (share of hungry people,
  birth rate, Gini)? Φ = 2.0 is a first guess.
