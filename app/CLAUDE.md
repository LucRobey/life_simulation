# Working in `app/` (rules for every agent)

The root `CLAUDE.md` still applies (Git, Work History, math first). In addition:

## Read before touching anything here
1. [`VISION.md`](VISION.md): what the app should feel like (a toy world on your desk) and its five laws.
2. [`DESIGN.md`](DESIGN.md): the Wooden World rules (color, type, shape, cast, motion, mouse, layout).
3. [`../docs/APP.md`](../docs/APP.md): what the app computes (panels, data, server) and the build order.
4. [`IDEAS.md`](IDEAS.md): the owner's taste: his reactions to every mockup, his grades of 110
   ideas, and the reserve of ideas not used yet. Read it before inventing anything.
5. [`LAYOUT.md`](LAYOUT.md): **the decided story and layout (D-018)**: six chapters on one island,
   the seven rules, the page skeleton, each chapter, where every panel lives, what must never
   happen. Then play with the reference mockup `/design/reference/mockup.html`.
6. Open the style guide: start the `styleguide` server from `.claude/launch.json` (or run
   `python -m http.server 8767 --directory app/static`) and go to `/design/styleguide.html`.

## The direction (owner, 2026-12-03: "follow this for the rest of our work")
- **One story on one island.** Chapters: The rules, A new world, The years, The people, The
  findings, The next bet (+ cover and workbench). Do not rename, reorder or add chapters.
- **The world is the page.** Never a picture above a dashboard. You find things in the world and
  read them on paper. Every object has an inside: tooltip, sheet, room.
- **It is a research tool.** Every chapter has a plain list of everything it holds; world, seed
  and year are always shown; any board can be pinned to the workbench.
- **Standard controls stay standard; a peg does the job on them.**
- A new page idea that does not fit `LAYOUT.md` is shown to the owner as a mockup first.

## Hard rules (the style stays the same everywhere because of these)
- **No color, font, radius or shadow value outside `static/theme/tokens.css`.** Use
  `var(--token)` in CSS/HTML and `toy.tokens()` in JS. `tests/test_app_style.py` enforces colors.
- **No local styling of components.** Use the classes of `static/theme/base.css`. A new
  component is added to `base.css` **and** to the style guide, in its own commit, before a page uses it.
- **Everything in the world is drawn by `static/lib/toy.js`** (pegs, houses, trees, graves,
  hearts, islands, boards, sea, flag, isometric projection, springs, hop, bob, attention, tooltip).
  A new kind of object is added to `toy.js` and the style guide first.
- **Canvas pages use `toy.stage()`**: logical units 320 × 200, one animation loop, paused
  off-screen, and `s.reduced` for reduced motion.
- **Every page passes the checklist in `DESIGN.md` §11**: idle motion, at least one God's-hand
  pattern (A–E), a legend sentence for every visual mapping, invented data labelled.
- **No CDN, no build step, no framework**: plain HTML, CSS and ES modules served from `static/`.
- **Never re-implement a model equation in JavaScript** in the real app (APP.md principle):
  curves come from the server. Mockups may, and say so.
- **Changing the style itself** (a token value, a rule) means editing `DESIGN.md` and
  `tokens.css` in the same commit, and recording a decision if it changes the direction.

## Folder map
```
app/
  CLAUDE.md  README.md
  VISION.md                what it should feel like
  LAYOUT.md                the story, the pages, how you move (source of truth, D-018)
  DESIGN.md                how it is drawn and moves
  IDEAS.md                 the owner's taste: reactions, grades, reserve of ideas
  static/
    theme/tokens.css       all design values (the only place with colors)
    theme/base.css         components
    lib/toy.js             drawing kit and mouse reactions
    design/styleguide.html     living style guide (check your page against it)
    design/reference/          THE APPROVED MOCKUP: mockup.html (+ mockup.js, mockup-kit.js, mockup.css).
                               Look at it, never import it: invented data, exploration code.
    design/archive/            earlier explorations, kept for ideas only (see its README)
    design/lenses/             the approved lenses mockup of M7b (index.html + lenses.js, data from
                               analysis/export_lenses_mockup.py): the reference of The years' lenses. Never import it.
    fonts/                 Fredoka (variable font, SIL OFL 1.1: OFL.txt); falls back to Nunito/Segoe UI
    vendor/katex/          KaTeX 0.16.11 (MIT), typesets equations: put the LaTeX in data-tex,
                           plain text inside as fallback (see the style guide). Never edit vendor/.
    index.html + app.js    the shell (M2): the window, where the island sits, menu, title card, year bar, sheets, rooms, address
    subjects.js            the nine subjects: chips on the cover, the button at the top right, their sheets (M18)
    marks.js               "How to read": the marks of each chapter, drawn, one sentence each (M19)
    lib/sea.js             where the islets and their signs stand on the sea of worlds (pure, tested in node)
    lib/streets.js         where the village stands: streets, homes' places, public places, walks (pure, tested in node)
    lib/shapes.js          the only drawing code for data (curve board with stacks and log axes, series
                           board, matrix board, the findings' boards: M3, M4, M5, M6)
    chapters/              one module per chapter island: cover.js, rules.js (meadow + schoolroom + mobility room),
                           village.js (the land and its places, shared by The years, The people and The findings), crowd.js (its homes and people: the events of a lived year, walks, the travel between islets; The years and The people), years.js (lenses: islets, bridges, follow), findings.js (flags,
                           evidence cards, the findings list with chips, rooms Hypothesis board, Gene fate, Winners,
                           Breeding bench), worlds.js (the sea of worlds, the launch form, the trash: M9), atlas.js (the telescope's room: a line or a map, B9, M15, M16), workbench.js,
                           newborns.js (Adopt a newborn: the nursery's room in The years, G2, M13),
                           bets.js (The next bet: the easels, the Betting Book's rooms, G1, M13), twins.js (the mirror's room, G3, M14),
                           levers.js (Which knobs matter: the lever rack's room on the meadow, T9, M17),
                           lesson.js (a subject's lesson in five steps, a room of the meadow, M18),
                           experiment.js (the experiment room: ask, run, read; a room of A new world, M20),
                           patterns.js (the pattern search: guess, links, alike in, test it; a room of The findings, M21),
                           building.js (not built yet)
  server.py catalog.py scenes.py   standard-library server, run catalog, scenes (docs/APP.md §3, §8.6)
  launch.py jobs.py trash.py       the launch form, the queue of runs, deleting runs (M9, docs/APP.md §6, §7)
  notions.py rules.py      the notion registry and the rules chapter's routes (M3, docs/APP.md §8.5)
  theory.py                theory against the runs: the registry's predictions (T7, MODEL.md C6, M12)
  typical.py tube.py       the run's typical person and household; the test tube's routes (T6, MODEL.md C8, M12;
                           the page is chapters/tube.js, a room of the meadow)
  subjects.py lessons/     the nine subjects (config/subjects.yaml) and their maths lessons (MODEL.md C9, M18);
                           a lesson = its derivations in C9 + one module of lessons/ (shared pieces in kit.py), the page needs no change
  ripple.py                the ripple: one pass along the arrows for the typical person (T5, MODEL.md C7, M12)
  panels/                  one module per chapter's panels (years.py: series B1 B2, M4; lenses.py: B10, M7b;
                           findings.py: scene, P1 gene fate and gradients, P3 winners, Z2 breeding bench, M5;
                           P5 findings list and P6 hypothesis board, M7; worlds.py: the sea of worlds, M9; atlas.py: the Atlas, B9, M15, M16;
                           household.py: a household's year, the inside of a house, Z5;
                           newborns.py: Adopt a newborn, G2, M13; bets.py: the Betting Book, the sealed worlds, G1, M13; twins.py: twin worlds, G3, M14;
                           screen.py: which knobs matter, T9, M17; experiment.py: the experiment room, M20;
                           patterns.py: the pattern search, its worlds measured in the background, M21)
```

## Starting the build
The app is built milestone by milestone from `docs/APP.md` §10, starting with **M0**. Each
milestone begins with a short spec step with the owner and ends with the page compared to the
reference mockup. Do not start a milestone before the previous one is done, except for a
pair the owner approved together, built side by side on their own branches
([D-019](../Work%20History/decisions/D-019-parallel-milestones.md)).
