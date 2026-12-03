# D-016 — The app looks like "Wooden World", with its rules written down in `app/`
**Date:** 2026-12-03 · **Status:** Accepted

## Context
The owner wanted the app to be beautiful, fun and original, a game more than a dashboard
("playing God" over a world that grows from simple rules), and every agent that builds a page
to keep the same style. Five directions were compared (`docs/design/art-directions.html`),
then two in depth on three pages (`docs/design/two-styles.html`).

## Decision
- The visual direction is **Wooden World**: a toy island on a cream desk, wooden pegs for
  people, pastel and matte, light from the top-left, coral as the single accent, Fredoka type.
  Colors are the ones of the prototype.
- Its rules live in `app/` and override older visual text in `docs/APP.md`:
  `VISION.md` (the feeling and five laws), `DESIGN.md` (rules), `static/theme/tokens.css` (the only
  place with colors), `static/theme/base.css` (components), `static/lib/toy.js` (all drawing
  and mouse reactions), `static/design/styleguide.html` (living reference), and `app/CLAUDE.md`
  (the hard rules, loaded by agents working in `app/`).
- Consistency is enforced, not just asked for: `tests/test_app_style.py` fails on any color
  written outside `tokens.css`.
- Every page must be alive (idle motion) and use at least one "God's hand" mouse pattern.

## Consequences
- Pixel Garden is dropped. The pages themselves are not decided yet (candidates in `docs/APP.md` §8).
- Fredoka must be vendored into `app/static/fonts/` (offline app); until then, it falls back to Nunito or Segoe UI.
