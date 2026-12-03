# Working in `app/` (rules for every agent)

The root `CLAUDE.md` still applies (Git, Work History, math first). In addition:

## Read before touching anything here
1. [`VISION.md`](VISION.md): what the app should feel like (a toy world on your desk) and its five laws.
2. [`DESIGN.md`](DESIGN.md): the Wooden World rules (color, type, shape, cast, motion, mouse, layout).
3. [`../docs/APP.md`](../docs/APP.md): what the app does (server, catalog, rooms, milestones).
4. [`IDEAS.md`](IDEAS.md): the owner's grades of every explored idea: what to build, what never to do.
5. [`LAYOUT.md`](LAYOUT.md): **the decided story and layout (D-018)**: six chapters on one island,
   the seven rules, the page skeleton, each chapter, where every panel lives, what must never
   happen. Then play with the reference mockup `/design/proposal-b4.html`.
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
  CLAUDE.md  VISION.md  DESIGN.md  README.md
  static/
    theme/tokens.css     all design values (the only place with colors)
    theme/base.css       components
    lib/toy.js           drawing kit and mouse reactions
    design/styleguide.html   living style guide (check your page against it)
    design/proposal-b4.html  THE REFERENCE MOCKUP of the app (with proposal-b4.js, proposal-kit.js,
                             proposal.css). Invented data; exploration code, not app code.
    design/proposal-*.html   the earlier steps (a, b, b2, b3), kept for history
    design/playground.html   exploration of silly ideas (not rules: promote what we keep)
    fonts/               Fredoka (to vendor; falls back to Nunito/Segoe UI until then)
    vendor/katex/        KaTeX 0.16.11 (MIT), typesets equations: put the LaTeX in data-tex,
                         plain text inside as fallback (see the style guide). Never edit vendor/.
  (server, catalog, rooms: see docs/APP.md §3, not built yet)
```
