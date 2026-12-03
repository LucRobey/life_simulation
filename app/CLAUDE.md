# Working in `app/` (rules for every agent)

The root `CLAUDE.md` still applies (Git, Work History, math first). In addition:

## Read before touching anything here
1. [`VISION.md`](VISION.md): what the app should feel like (a toy world on your desk) and its five laws.
2. [`DESIGN.md`](DESIGN.md): the Wooden World rules (color, type, shape, cast, motion, mouse, layout).
3. [`../docs/APP.md`](../docs/APP.md): what the app does (server, catalog, rooms, milestones).
4. [`IDEAS.md`](IDEAS.md): the owner's grades of every explored idea: what to build, what never to do.
5. [`LAYOUT.md`](LAYOUT.md): the layout plan: page skeleton, three registers, titles, writing,
   and where each kept idea lives (proposal until the owner approves it).
6. Open the style guide: start the `styleguide` server from `.claude/launch.json` (or run
   `python -m http.server 8767 --directory app/static`) and go to `/design/styleguide.html`.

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
    design/playground.html   exploration of silly ideas (not rules: promote what we keep)
    fonts/               Fredoka (to vendor; falls back to Nunito/Segoe UI until then)
    vendor/katex/        KaTeX 0.16.11 (MIT), typesets equations: put the LaTeX in data-tex,
                         plain text inside as fallback (see the style guide). Never edit vendor/.
  (server, catalog, rooms: see docs/APP.md §3, not built yet)
```
