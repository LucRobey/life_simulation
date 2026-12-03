# D-018 — The app is one story on one island: the world is the page
**Date:** 2026-12-03 · **Status:** Accepted

## Context
D-016 fixed the look (Wooden World) and D-017 the content (six sections, views, panels). They
had never been joined: how the pages are laid out, named and navigated. The owner compared two
stories (`proposal-a.html`: one island seen from six distances; `proposal-b.html`: one
experiment in six chapters), chose the second, rejected its first mockup as "a nice picture
above a normal dashboard", and iterated through `proposal-b2`, `-b3` and, after an independent
review, `-b4`. He then said: this is the story and the direction to follow for all later work.

## Decision
- **Story:** the app tells one experiment as a loop of six chapters: The rules → A new world →
  The years → The people → The findings → The next bet → back to the rules, plus a cover (The
  story so far) and a workbench outside the story. They replace the names Theory, Runs, Big
  picture, Zoom, Patterns, Play and Home of D-017; the panels and the data contract of D-017 stay.
- **The world is the page:** each chapter is one big stage showing the current world's island.
  You find things in the world and read them on paper (sheets and rooms).
- **Every object has an inside**, at three depths: point (tooltip), click (side sheet), walk in
  (zoom into a full room).
- **Menu:** chapter signs hanging from a tree branch, with a peg that sits on the current sign
  and climbs to the next. Standard controls stay standard; pegs do jobs on them.
- **Family tree:** with someone in hand the island is lifted and the roots hang under it
  (depth = birth year, colour = family).
- **A tool, not a tour:** every chapter has a plain list of everything it holds; the world,
  seed and year are always shown; the year is shared; any board can be pinned to the workbench.
- **Source of truth:** `app/LAYOUT.md`; reference mockup `app/static/design/reference/mockup.html`
  (was `proposal-b4.html`; the earlier proposals are in `app/static/design/archive/`).

## Consequences
- `app/LAYOUT.md` rewritten as the decided plan (story, seven rules, skeleton, each chapter,
  where every panel of APP.md §8.3 lives, writing rules, what must never happen).
- `app/VISION.md`, `app/DESIGN.md` (§7, §8, §11), `app/CLAUDE.md`, `app/README.md` and
  `docs/APP.md` (§8.1, §12) updated to point to it.
- The stage + 340 px panel layout and the top bar of pills of `DESIGN.md` are replaced.
- Before the first real page: promote the new objects and components to `toy.js`, `base.css`
  and the style guide (list in `app/LAYOUT.md` §7); add a `--gene` token.
- The build plan `docs/APP.md` was rewritten around the chapters (file list, scene contract
  §8.6, milestones M0–M14, Version 0 = M0–M5).
- Open, to settle at the milestone concerned (from the review): rooms generated from the notion registry, family layout computed by
  the server, slider curves precomputed on a grid, a location hint for each finding.
