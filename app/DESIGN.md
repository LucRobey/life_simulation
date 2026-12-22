# Wooden World: the design rules of the app

The source of truth for how the app looks, moves and reacts. Every page follows it. If a page
needs something this file does not cover, **add the rule here first** (with a demo in the style
guide), then build the page: the same "spec first" habit as `docs/MODEL.md`.

- Values live in [`static/theme/tokens.css`](static/theme/tokens.css). This file explains them.
- Components live in [`static/theme/base.css`](static/theme/base.css).
- Drawing (pegs, houses, islands, boards) and reactions live in [`static/lib/toy.js`](static/lib/toy.js).
- The living style guide is [`static/design/styleguide.html`](static/design/styleguide.html):
  open it to see every rule below in action.
- `tests/test_app_style.py` fails if a color is written outside `tokens.css`.

---

## 1. The idea in five words
**Warm · tactile · cozy · playful · alive.** A wooden toy island on a cream desk, lit from the
top-left by a soft window, that you can poke.

## 2. Color
Every color is a CSS variable in `tokens.css`. **Never write a hex or `rgb(…)` value anywhere
else** (pages, components, canvas code). Canvas code reads tokens through `toy.tokens()`.

### 2.1 Surfaces and ink
| Token | Value | Use |
|---|---|---|
| `--paper` / `--paper-2` | `#fbf3e6` → `#f3e2c8` | page background (vertical gradient) |
| `--card` | `#fffdf8` | cards, panels, pills |
| `--card-2` | `#fbf3e6` | inset areas inside a card (stats, list rows) |
| `--lip` | `#e7d3b8` | the solid "thickness" under every raised object (see §4) |
| `--ink` | `#4a3b31` | body text, numbers |
| `--ink-soft` | `#7a5f4e` | secondary text, labels on wood |
| `--ink-muted` | `#a8826a` | axes, captions |
| `--label` | `#c69a7e` | small uppercase section titles |

### 2.2 Accents
| Token | Value | Use |
|---|---|---|
| `--coral` / `--coral-lip` | `#e0796b` / `#b85d50` | the one accent: active tab, primary button, selected thing, key curve |
| `--sky` | `#8ab4f8` | second accent: toggles, "now" markers, the readout box tint (`--sky-wash` `#eef6ff`) |
| `--danger-wash` / `--danger` | `#fde2dc` / `#b85d50` | destructive buttons (delete) |

Coral is the only strong color in the chrome. If two things on screen are coral, one of them
is wrong.

### 2.3 The world
| Token | Value | | Token | Value |
|---|---|---|---|---|
| `--sea-top` / `--sea-bottom` | `#cdeef3` / `#a3d6e2` | | `--grass` | `#b5dc8f` |
| `--sea` | `#9fd3e0` | | `--grass-2` / `--grass-3` | `#9fd27f` / `#86c272` |
| `--sea-deep` | `#5f95a8` | | `--sand` | `#f3dfae` |
| `--earth` / `--earth-dark` | `#b08b68` / `#95724f` | | `--leaf` / `--leaf-light` | `#5fa86a` / `#78bf7c` |
| `--wood-light` / `--wood` / `--wood-dark` | `#f6d7b0` / `#c79a6b` / `#a5765a` | | `--trunk` | `#a77b55` |
| `--wall` / `--wall-shade` | `#fff4e0` / `#ead9bd` | | `--roof` / `--roof-shade` | `#e0796b` / `#c6604f` |
| `--stone` / `--stone-shade` | `#c9c3b8` / `#9c9488` | | `--hair-old` | `#ece5da` |

### 2.4 Meaning colors (law 5: one meaning, one color)
| Meaning | Token | Value | Object it appears on |
|---|---|---|---|
| money, wealth | `--money` | `#e6b450` | coins, gold rings, the "richest" terrace |
| food | `--food` | `#e3a45a` | loaves, baskets, the food price |
| love, couples | `--love` | `#f28b82` | hearts, marriage rings |
| school, skill | `--school` | `#8ab4f8` | books, diplomas |
| work, effort | `--work` | `#81c995` | tools, fields |
| genes | `--gene` | `#9b87c9` | gene threads, the Genes topic |
| death, age | `--stone-shade` | `#9c9488` | graves |
| happiness | `--happy-1` … `--happy-5` | `#8ab4f8` `#a6c8f0` `#f2d48a` `#fbbc6a` `#f28b82` | strands and pegs colored by H, sad → happy; five equal steps over `look.happiness` (0.4 to 0.95: cuts 0.51, 0.62, 0.73, 0.84), the same in every chapter |

### 2.4b Topics
A topic colours the roofs of its huts, the edge of its sheets and its chips:
Money `--money` · Body `--food` · Mind `--happy-4` · Family `--love` · Learning `--school` ·
Genes `--gene` (`#9b87c9`, a soft violet kept clearly apart from `--fam-4`, which is for people).
`toy.topicColor(topic)` returns the colour of a topic in canvas code.

### 2.4c Ordered groups: a ramp of one colour (M10)
When a board splits people into **k ordered groups** (the wealth fifths, the age groups, the poor
and the rich), the groups are **one ramp of the board's topic colour, light → dark**, never k
different hues: the order is read from the colour, and the topic stays one colour (law 5).
Group k of n (k = 1 the lowest rank: poorest, youngest) is
- for k ≤ the middle: the topic colour laid over `--card` at a strength from `--ramp-light`
  (0.45, the first group) up to 1 (the middle group);
- above the middle: the topic colour mixed toward `--ink` up to `--ramp-dark` (0.45, the last group).
Two groups (rich and poor) are the two ends. Groups without an order (women and men) use the same
ramp with n = 2 and say so in the legend sentence, which always names the groups.
The main line (everyone) stays the plain topic colour and thicker; groups are thin lines.
`toy.rampColor(color, k, n)` returns group k's colour (color = a token value or a topic name).

### 2.5 Families
Eight peg colors, `--fam-1` … `--fam-8`: `#f28b82 #fbbc6a #8ab4f8 #c58af9 #81c995 #f6aea9 #78d9ec #e6c36a`.
A family keeps its color in every room (index = founder lineage id mod 8). **Family colors are
only for people** (pegs, life strands). In a chart that colors by family, do not also color by
meaning: pick one.

## 3. Type
- **One family: Fredoka** (400, 500, 600). Fallback stack in `--font`. The font files are
  served from `static/fonts/` (the app works offline: no Google Fonts link in app pages).
- Scale (`--fs-*`): 12 · 13 · 15 · 18 · 22 · 26 · 34 · 48 px. Body is 15.
- Section titles: 13 px, weight 600, uppercase, letter-spacing .08em, color `--label`.
- Page and card titles: 26 px, weight 600, `--ink`. Coral titles are allowed at 22 px or more only.
- Numbers: `font-variant-numeric: tabular-nums` when they change live.
- Body text is always `--ink` on `--card` or `--paper`. Never put body text in coral or on a
  colored fill (the contrast is too low).
- Write like a storyteller, not a report: "Hugo was born in year 91 into the middle" rather
  than "birth_year=91 rank_q=3".

## 4. Shape, light and depth (the "toy" look)
- **Everything is a physical object.** Raised things (cards, pills, buttons, tags) have a
  **lip**: a solid shadow straight down, `0 4px 0 var(--lip)` (6px for big panels), plus,
  for floating panels only, a soft drop `var(--drop)`. Pressed buttons lose the lip and move
  down 2px.
- **Radius scale** (`--r-*`): 8 (tags) · 14 (rows, inset boxes) · 18 (small cards) · 26 (panels)
  · 30 (the stage) · 99 (pills). There are no sharp corners in the chrome.
- **Light comes from the top-left, always.** In drawings, the left face of a box is the base
  color × 0.86 and the right face × 0.74; highlights are top-left white at 55 %; shadows fall
  down-right with the shadow token `--shadow-rgb` at 15–20 %.
- **Matte, never glossy.** No glows, no neon, no pure black (`#000`) and no pure white
  shadows. The darkest color on screen is `--ink`.
- **Isometric** when the world is shown in space: 2:1 tiles, projection
  `sx = ox + (gx − gy)·tw/2`, `sy = oy + (gx + gy)·th/2 − elevation`, draw in order of `gx + gy`
  (back to front). Use `toy.iso()`.

## 5. The cast (drawn only through `toy.js`)
- **People are wooden pegs** (`toy.peg`): a tapered body in the family color, a darker right
  half, a round wooden head with a highlight. Women have a flared body, men a straight one.
  Children are 0.62× size, and people over 60 get a pale head (`--hair-old`). No faces, arms or
  text on pegs. A peg's size never encodes data (data goes into color, position or count).
  **States of one person** (owner, 2026-12-03: "easily see if someone is happy, rich or hungry"):
  colour = happiness; **posture** = unhappiness (`slump`: the peg leans and its head drops);
  **a bread bubble** = short of food, **a pale body and a pulsing bubble** = hungry (`need`).
- **Houses** (`toy.house`) in three sizes: hut, house and manor. Size = share of wealth when a
  village shows inequality (aggregate villages).
- **Homes** (`toy.home`): one real household, its **condition = its wealth** (money + possessions
  per member against the year's median): ruin, shack, house, nice house, manor. **Chimney smoke**
  = the household ate. A ruin is grey, cracked, leaning and has a hole in its roof; a manor has two
  storeys, a garden and a pennant.
- **Lenses** (The years, B10): a lens splits the world into **islets** (`toy.island`, radius ∝
  √share) joined by **plank bridges with rope rails** (`toy.bridge`); walking across a bridge =
  changing class. **Islet moods** (`toy.isletMood`): for a living condition (money, happiness,
  hunger, wage) the bad islet is **dry** (sand patches, cracks, bare trees, stones) and the good one
  **lush** (deep grass, more trees, flowers); other lenses stay **plain**. A **followed person**
  (`toy.followMark`) wears a solid ring and a small coral flag; their path is a **dotted coral
  trail** (`toy.trail`), ended by a grave when they die.
- **The village** (`static/chapters/village.js`): `toy.land` (a coast that is not quite round), `toy.streets`, `toy.place`
  (a public place with its picture sign, `toy.icon`), `toy.pier` (to and from the homes we do not follow) and `toy.field`
  (decoration). `toy.wordTag` = what just happened, to whom; `toy.nameTag` = a name that must be read over
  grass or earth. `toy.night` = the dark and its lights,
  on the cover only: a lit window is data, a lamp is not. Homes and people move the same way in The years and The people (`static/chapters/crowd.js`).
- **Trees** (`toy.tree`) mean happiness or health of a place, flowers mean happiness, and
  **graves** (`toy.grave`) are deaths. Graves pile up where deaths happen: they *are* the
  histogram.
- **Cradles** (`toy.cradle`) are newborns, all alike: what is known of a baby is on its card. **Posts**
  (`toy.post`): in a race, the height of the post a person stands on is the measure raced for.
- **Easels** (`toy.easel`) are questions to bet on: a blank paper waits for a guess, a drawn one is a
  locked bet, a coral flag = ready to reveal.
- **The mirror** (`toy.mirror`) holds twin worlds: the same person, the same dice, one rule changed.
- **The telescope** (`toy.telescope`) is the atlas: it looks along an experiment, one world per value of a knob.
- **Islands** (`toy.island`) are worlds (runs grouped by config). **Boards** (`toy.board`)
  hold charts, so a chart is always an object on the desk, never a bare plot.
- **Flags** (`toy.flag`) are findings planted where they live. A verdict is said three times,
  on the flag and on its paper pill (`.verdict`) alike: colour, mark and word. Supported = green
  with a tick, refuted = red with a cross, not testable yet = grey with a dot. **Undecided** (M7:
  the run cannot tell, |z| below the flag) has the same grey dot but its own word, so "the data
  cannot tell" is never read as "nothing to test"; **within drift** is a supported "no effect"
  finding (green tick). Only supported and refuted findings get a flag; the others live in lists.
- Drawing a new kind of object? Add it to `toy.js` and to the style guide first, then use it.

## 6. Motion: the world is alive
- **Idle motion on every page** (law 1): islands bob (±0.8 px, ~4 s period, phase per
  object), waves drift, pegs wander slowly, trees can sway. Idle motion is slow and small, and
  must never pull the eye away from what the owner reads.
- **Three kinds of movement**, told apart in "How to read": an **event of the run** (only in "Live it", each from the log),
  a **change of view** (a lens, a sheet: your click), and **decoration** (walks to the field, seasons, waves, smoke: no data).
- **Durations:** 150 ms (press), 250 ms (hover lift, fade), 400 ms (panel change, page
  change). Lift and settle use a spring (`toy.spring`), so objects overshoot slightly, like wood.
- **Time** in a world never runs by itself: Play passes the years ("Live it" or "Fast"), and scrubbing takes over.
- **`prefers-reduced-motion`:** idle motion stops, auto-play stops, and state changes become
  instant. `toy.stage` exposes `reduced`.
- **Performance:** one `requestAnimationFrame` loop per page (`toy.stage`), paused when the
  stage is off-screen or the tab is hidden; static layers (terrain, board) are drawn once on an
  offscreen canvas; aim for under 4 ms per frame.
  A village that falls under 48 frames a second drops its decoration by itself: smoke becomes one still puff, foam and walks stop.

## 7. God's hand: how the world reacts to the mouse
Every page uses at least one pattern from **A–E** (law 3). All reactions are reversible: when
the mouse leaves, things settle back within 300 ms. Reactions never change data.

| | Pattern | What happens | Example |
|---|---|---|---|
| A | **Lift** | the hovered object rises 3–5 px, its shadow widens and fades, a dashed cream ring appears | an islet in A new world |
| B | **Wake** | the pegs on the hovered object hop (`toy.hop`, staggered phases) | villagers of a hovered island |
| C | **Scrub** | the horizontal mouse position is time; pegs move along their paths | the years of the year bar |
| D | **Bloodline** (relate) | pointing at one thing highlights everything related to it; the rest fades to 35 % but never disappears | ancestors and descendants of a life |
| E | **Pin** | a click freezes D or selects A; a click on empty space releases it | pinning a person |
| F | **Attention** | pegs near the cursor drift toward it (radius ≈ 130 logical px) | a crowd following God's hand |
| G | **Tilt** | the diorama leans ≤ 2° and its layers shift ≤ 6 px with the mouse (parallax) | the sea of worlds |
| H | **Tooltip card** | a small card follows the cursor at (+16, +12) with the object's story in one or two lines | world stats |
| I | **Walk in** | a click on a hut or a sign zooms the stage into the object (≈ 400 ms) and its room fades in; "Back to the island" zooms out | a rule's schoolroom |
| J | **Lift the island** | with someone in hand the island rises and shrinks to the top of the stage; what is under it (the family roots) grows in | the family roots |
| K | **Go closer** | the camera goes to who you picked and follows them; the wheel zooms, dragging moves, Esc goes back; `toy.thread` ties them to their sheet | a life in The people |

- The cursor over a stage is an arrow. Clickable objects show `pointer`; an island you can drag shows `grab`.
- A reaction must answer "what is this?" or "what is related?" (A, B, D, H), or let the owner
  **act** on the world (C, E, F, G). Pure decoration with no meaning is not allowed.
- **Originality:** for each new page, invent at least one physical metaphor of its own (a
  market whose crowd grows with N, graves stacking into a curve…) before reaching for a plain
  chart.

## 8. Layout
The layout is decided in [`LAYOUT.md`](LAYOUT.md) (D-018); this section only fixes its measures.
The older "top bar of pills + stage + 340 px panel" layout is replaced.

- **The window** (`.win`, D-023): one screen, never scrolled; the sea fills it. `--menu` 216 px, `--side` 404 px
  (a sheet; 504 for a wide one).
- **Branch menu** on the left: chapter signs hanging from a branch (`--wood-light` on a `--wood` lip, active =
  coral), the climber peg on the active sign, then the workbench sign, the search box and the job indicator.
- **Floating on the sea:** the title card (top left, 300 px) with the lens chips, the subject and the world (top
  right), the year bar (bottom centre, at most 560 px) and the ways on (bottom right, 260 px).
- **The island** takes the largest place left free (`place()` in `app.js`): round, it may pass beside a card's corner,
  never under it. It glides there in about half a second; with reduced motion it jumps.
- **Sheet** (right, 380 px, radius 26, slides in) and **room** (everything but the menu, after a zoom). A room's
  wooden floor is 14 px, so no line cuts its text. The stage stands still under a room.
- **Under 900 px:** the signs are a row at the top, a sheet rises from the bottom (60 % of the height).
- Spacing scale (`--sp-*`): 4 · 8 · 12 · 16 · 20 · 24 · 32 · 48.
- **Canvas coordinates:** draw in **logical units 320 × 200**. In the window `opts.frame` says where that frame
  sits; `s.view` is what the canvas shows (`toy.sea` fills it). `toy.stage` scales to the real size × devicePixelRatio, so drawing code never deals with
  pixels. Text on canvas uses `toy.label` (Fredoka).
- **A chart is always on a board** with one peg standing on the curve.
- Every mapping on the stage has a **legend sentence** (law 4) in "How to read", the sheet or the
  room, for example "houses follow the wealth shares, deeper roots are older".
- Invented or placeholder data is labelled "invented".

## 9. Components (in `base.css`; see the style guide)
`.pill` (tabs and buttons, `.on` = coral), `.switch` (segmented toggle, `.on` = sky),
`.panel`, `.card`, `.stat` (small label + big number), `.row` (list item with actions),
`.mini` (small button; `.danger` for delete), `.chip` (filter tag), `.eq` (equation box),
`.readout` (live sentence, sky wash), `.tip` (cursor tooltip), `input[type=range]` (wooden
knob), `.legend` (color ramp + words), `.section-title`.
The components of the layout: `.win` (the window), `.branchmenu` with
`.signs` and `.sign` (`.on`, `.bench`), `.find`/`.results` (search), `.jobs`, `.topleft` with
`.titlecard`, `.topright`, `.dock` with `.mid` and `.corner` (`.nextpill`), `.yearbar` with `canvas.hill`, `.nums` and
`.barrow`, `.markrow` with `canvas.mark`, `.sheetbox` (`.open`, `.wide`,
topic edge `.topic-money` … `.topic-genes`), `.inside` (room, `.room`) with `.inhead` and
`.roomgrid`, `.doors`/`.door`, `.bb` (blackboard, `.term`), `.verdict` (`.ok`, `.no`), `.chips`,
`canvas.signpegs` + `.knobs`, `.hide`. Characters that live on them are drawn by
`toy.js` (`branch`, `climber`, `rider`, `hill`, `carrier`, `blackboardTeacher`).
Added in M2: `table.plain` (a room's table of numbers, `td.n` right-aligned figures) and
`button.row` (a list row that opens what it names).
Added in M7: `button.hyp` (a row of the hypothesis board: number, prediction, verdict, z; `.on`
while its evidence card is open under it) and the mark before a `.verdict`'s word (✓, ✕, ●).
Added in M9: the launch form `.form` of `.field` (`.changed` = differs from the default, `.wide`),
`details.group` (a config section), `.choice` (a radio row), `.confirm` (before an action that
cannot be undone), `.warn` (one warning line) and `pre.lines` (a job's last output lines); in
`toy.js`, `runHouse` (a run's house by job state: queued, running, digesting, done, failed),
`emptyPlot` and `crate` (the trash).
`tests/test_app_kit.py` fails if a `base.css` class or a `toy.js` export is missing from the style guide.
**A page that needs a new component adds it to `base.css` and the style guide; it does not
style things locally.**

## 10. Accessibility
- Text contrast ≥ 4.5:1 (ink on card or paper is fine; coral is for fills and big titles).
- Every action is a real `<button>`, keyboard reachable, with a visible focus ring
  (`--focus`: 3 px coral outline, 2 px offset).
- Canvas content is summarized in text in the panel, so nothing is *only* on the canvas.
- Color is never the only code: a selected island also has a flag, and a dead peg also has a grave.

## 11. Checklist before committing a page
1. No color, font or radius written outside `tokens.css` (`python -m pytest -q` checks colors).
2. Pegs, houses, trees, graves, islands and boards are drawn through `toy.js`.
3. Idle motion exists and stops with reduced motion.
4. At least one God's-hand pattern from A–E, and it settles back on leave.
4b. The page follows `LAYOUT.md`: the island is the page, every object has an inside, a plain
   list reaches everything, and the top right says which world, seed and year is shown.
5. "How to read", the sheet or the room has a legend sentence for every visual mapping, and invented data is labelled.
6. It works at 1000 px and at 1400 px wide, and at 390 px (a row of signs, a sheet from the bottom); the page never scrolls.
7. A screenshot of the page sits next to the style guide and looks like the same toy.
