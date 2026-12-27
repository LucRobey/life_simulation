# Golden rules

These stay true for the whole life of the project. Only the owner changes them.

## Final goal
**Watch social patterns emerge from simple mathematical rules, then analyze them**: run a society
of ordinary lives, find patterns in what happened, and explain them mathematically.

## Always true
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

## How agents behave
- The owner decides the goal, the golden rules and what enters `main`.
- Prove it, don't claim it. Say how a result was obtained and how sure it is.
- Never weaken a test, a check or a reference to make it pass.
