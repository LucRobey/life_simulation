# D-024 — The experiment room: one number, twin worlds, four answers
**Date:** 2026-12-22 · **Status:** Accepted (owner approved the [spec](https://claude.ai/artifact/3FYR7b2NwBjwEQeQKn4hku))

## Context
The owner wants experiments to be easy to run from a subject, and an answer a newcomer can read. A trial of 60 small twin worlds
showed that with shared dice a rule can be clearly real and still tiny.

## Decision
- One question changes one knob. One number is chosen, with a guess, before any world is made, and only it gets an answer.
- Pairs of twin worlds (D-020), 5 by default, 100 years, 1,000 founders. The unchanged worlds are reused by every experiment.
- Two tests, "more than luck" (|t| > 3) and "worth noticing" (a size m fixed per number), give four answers: moved, very little,
  nothing worth noticing, cannot tell (with the number of pairs that would).
- No result is shown while pairs are missing. Pairs can be added; all of them are then judged together.

Spec: `docs/ANALYSIS.md` "The experiment room", `docs/APP.md` §9.13.
