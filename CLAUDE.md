# Life Sim — instructions for Claude Code

This folder contains an agent-based simulation of human lives: people are born into families,
eat, love, study, work, earn and spend money, age, die and pass on wealth. The goal is to
**watch social patterns emerge from simple mathematical rules, then analyze them**.

## Read first
- `docs/CONTEXT.md` — vision, scope, research questions, design principles
- `docs/MODEL.md` — the full mathematical specification (source of truth for every rule)
- `docs/PARAMETERS.md` — every parameter with a starting value
- `docs/ANALYSIS.md` — what we measure, the experiments, and the hypotheses to test
- `Work History/decisions/README.md` — decisions taken so far (they override older text in
  the docs until the docs are updated) and open questions

## Work History (mandatory for every agent)
- Before finishing any task that adds or changes something, append a **short** entry to
  today's log `Work History/logs/YYYY-MM-DD.md` (create it if missing): title + 2–6 bullets.
- When a big decision is taken (model, scope, architecture, way of working), add
  `Work History/decisions/D-NNN-name.md` and list it in `Work History/decisions/README.md`.
- Format and rules: `Work History/README.md`. Keep it brief: no details that live in
  the docs, the code or git.

## How to work on this project
- **The math comes first.** The owner is interested in the mathematics above all. Before
  writing or changing code for a rule, write or update the equation in `docs/MODEL.md`, and
  explain it (what each term means, why that shape). Code follows the spec, not the reverse.
- **Nothing is hardcoded as an outcome.** Never write rules like "20% of people are farmers"
  or "rich people are unhappy". Outcomes must emerge from needs, prices, choices and luck.
- **One rule, one place.** Each mechanism lives in its own module (system) that declares
  which state it reads and writes. Modules never call each other directly.
- **Every number is a parameter** in a config file, mirrored in `docs/PARAMETERS.md`.
- **Reproducible:** all randomness goes through one seeded RNG. Same seed = same history.
- **Invariants are checked every run** (see `docs/MODEL.md` §13). A broken invariant is a bug.
- **Log everything** needed for later analysis (events + periodic snapshots). Analysis runs on
  logs, not inside the simulation.
- Keep it simple. Add complexity only when asked, one mechanism at a time, and keep the
  previous behavior working.
- Suggested stack: Python 3 + NumPy (vectorized over agents), pandas / matplotlib / Jupyter
  for analysis.
