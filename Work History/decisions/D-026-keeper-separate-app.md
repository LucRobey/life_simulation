# D-026 — The Keeper is an app of its own
**Date:** 2026-12-23 · **Status:** Accepted

## Context
Of the four prototypes of 2026-12-23 the owner chose The Keeper. A spec proposed a room for it in chapter 6 of the main app.
The owner's answer: "no, too soon, we can create a separated app".

## Decision
- The Keeper lives in `keeper/`, with its own start command, port (8780) and saved games. The main app, the engine and the config do not change.
- It uses the engine and the drawing kit as they are, read only.
- The link to the experiment room is left out: it would tie the two apps together.
- One life, the race and the film stay prototypes in `play/`.

Rules and maths: `keeper/RULES.md`.
