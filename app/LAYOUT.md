# The app: layout plan (structure × Wooden World)

**Status: proposal, waiting for the owner's OK (2026-12-03).** Once approved it becomes decision
D-018, `DESIGN.md` §8 is rewritten from §3–§5 below, and `docs/APP.md` §8.1 points here.

**Two clickable versions to choose from** (start the `styleguide` server, port 8767):
`/design/proposal-a.html` = this file's idea (one island, six distances: a place, free navigation,
home = notion x lens grid); `/design/proposal-b.html` = the alternative (the experiment as six
chapters in a loop: rules, a new world, the years, the people, the findings, the next bet; a
chapter rail, the island strip on every page, a "next chapter" sentence at the bottom).

**Owner's direction (2026-12-03): B, and the world must be the page**, not a picture above a
dashboard. `/design/proposal-b2.html` shows it: chapters as signs hanging from a branch, one big
stage per chapter, and every sheet (chart, equation, form) opens from an object clicked on the
island. Rule: *you find things in the world, you read them on paper.* §2-§5 below still describe
proposal A and will be rewritten once B2 is approved.

**Latest mockup: `/design/proposal-b3.html`** (owner liked B2 but wants a real tool). Added rule:
*every object has an inside.* A rule's hut opens a schoolroom (equation on a blackboard with a
teacher peg, curve, parameters as pegs carrying signs, doors to linked rules, a real person on the
curve); a picked person can be turned over into a family tree and river; the year is shared by the
chapters; any board can be pinned to a workbench where charts sit side by side and new ones are
drawn; search zooms to any rule, person or place.

**After an independent review: `/design/proposal-b4.html`.** The family tree is no longer a
separate page: with someone in hand you lift the island and the roots hang under it (depth = birth
year, root colour = family, children on the island's edge, a gene thread, arrow keys). Also: more
places carrying data in The years plus a notice board listing every series, compare-with-world and
seeds on the time bar, a rich/poor split on each sheet, casting chips in The people, people alive
in the chosen year, world/seed/year always in the caption, captions that shrink after a first visit.
Reviewer points still open: where each of the ~35 planned panels lives, findings as a list beside
the flags, rooms generated from the notion registry, layouts computed by the server.

This file joins two things decided separately:
- the **structure** (`docs/APP.md` §8, D-017): six sections, views, topics, panels;
- the **art direction** (`VISION.md`, `DESIGN.md`, D-016) and the owner's grades (`IDEAS.md`).

It says, for every page: what is on screen, where, what it is called, how it is written, and
which toy idea lives there. It adds no panel and no model rule.

---

## 1. The one idea: one island, seen from six distances

There is **one world on the desk: the current run's island.** Every section looks at that same
island from a different distance, with a different job. That is the coherence: the owner never
changes app, he changes how close he stands.

| Section | Where the owner stands | Story it tells | Register (§2) |
|---|---|---|---|
| **Home** | above the desk, looking at the island | "here is the world, where do you want to look?" | Diorama + grid |
| **Theory** | at the workbench, the rules taken apart | "how each rule works" | **Paper** |
| **Big picture** | high above, watching the years pass | "what the society did" | Paper with a time bar |
| **Zoom** | down among the people | "what happened to them" | **Diorama** |
| **Patterns** | at the notebook, writing conclusions | "what emerged, and is it real?" | **Paper** (the most sober) |
| **Runs** | in the shed, building and tidying worlds | "which worlds exist" | **Workshop** |
| **Play** | at the game table | "guess first, then look" | Diorama |

## 2. Three registers, one style

The tokens, the font, the lip, the radius, the components and the pegs are the same
everywhere. What changes between sections is **how much world is on screen and how much moves.**

| | **Diorama** | **Paper** (research) | **Workshop** |
|---|---|---|---|
| Used by | Home, Zoom, Play, and the views "Connections", "Stories of the era" | Theory, Big picture, Patterns | Runs |
| Layout | one **stage** (16:10) + one **panel** (340 px) | **sheets**: cards in 1 or 2 columns, each one board + its text | list rows and forms, one column + a side card |
| World on screen | the island, the people | none, except **one peg helper per board** | pegs only where a job is being done |
| Motion | full idle life (waves, wandering, trees) | still by default; only the hovered board's helper moves | only running jobs move |
| God's hand | lift, wake, pick up, bloodline, pin | scrub: the mouse or a slider moves the peg along the curve | none beyond buttons |
| Voice (§6) | storyteller | math book (Theory), reporter (Big picture), scientist (Patterns) | plain and operational |
| Background | sea and sky inside the stage | `--paper` only, lots of cream | `--paper` only |

Rules that keep the three registers one family:
1. **A chart is always a wooden board** (`toy.board`), in every register. Never a bare plot.
2. **A person is always a peg in the family colour**, even as a 12 px dot in a chart legend.
3. **A control is always a standard control** (pill, switch, chip, slider, input, row). A peg may
   live *on* it; it never *replaces* it (`IDEAS.md`: decorate, never disguise).
4. **Paper pages are calm.** The research sections must read like a clean notebook: no sea, no
   weather, no day and night. This is what makes "research feel like research".
5. **Same skeleton on every page** (§3), so the eye always finds the same thing in the same place.

## 3. The skeleton of every page

```
┌──────────────────────────────────────────────────────────────────────────────────────┐
│ ● Life Sim   Home  Theory  Big picture  Zoom  Patterns  Runs  Play     [search]       │  top bar
│                                                   ⛰ default · seed 42 ▾   🪵 3 running │
├──────────────────────────────────────────────────────────────────────────────────────┤
│ Theory                                                                               │  section title (26 px)
│ How does each rule work, and how does it react to its parameters?                    │  the view's question (18 px)
│ ( One notion | Connections | In motion | Theory vs runs )                            │  views  = .switch (sky)
│ All · Money · Body · Mind · Family · Learning · Genes                                 │  topics = .chip (meaning colour)
├──────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                      │
│   body: Diorama (stage + panel)  or  Paper (sheets)  or  Workshop (rows + side card) │
│                                                                                      │
└──────────────────────────────────────────────────────────────────────────────────────┘
```

### 3.1 Top bar (the menu)
- **Standard pills**, as in `DESIGN.md` §8. Left to right: wordmark, the seven section pills,
  then on the right: search box, current-world chip, job indicator, sound switch.
- **Wordmark "Life Sim"**: Fredoka 600, the two "i" are pegs (tier A, 10). Click = Home.
- **Section pills**: text only, the names of §4. Active = coral with its lip (the only coral in
  the chrome). Hover = lift 3 px.
- **Current-world chip**: a tiny bobbing island + world label + seed ("default · seed 42").
  Click opens a standard drop-down list of worlds and seeds. This chip is what tells the owner,
  on every page, that he is still looking at the same island.
- **Job indicator**: hidden when nothing runs. When runs are computing: a peg carrying a log
  walks on the spot + "3 running, 12 waiting" (tier A, 10). Click = Runs.
- **Search**: a normal text input ("Find a person or a family"), opens Zoom › Find someone.
- **Sound**: a small switch, off by default (tier A, 9).
- Not in the top bar: day and night, weather, anything that changes the whole screen.

### 3.2 Page header
- **Section title**: the section name, 26 px. The only place a "letter made of the world"
  appears besides the wordmark: **T**heory gets the tree "T", B**i**g p**i**cture gets peg "i"s.
  Other titles are plain.
- **The view's question**, one sentence, 18 px, `--ink-soft` (from `config/views.yaml`).
- **Views row**: a `.switch` (segmented, sky). **Topics row**: `.chip`s.
- Three levels of navigation = three different components, so they are never confused:
  **section = coral pill, view = sky switch, topic = coloured chip.**

### 3.3 Topic colours (law 5)
| Topic | Colour token | | Topic | Colour token |
|---|---|---|---|---|
| Money | `--money` | | Family | `--love` |
| Body | `--food` | | Learning | `--school` |
| Mind | `--happy-4` | | Genes | `--gene` (**new token**, a soft violet, to add) |

The same colour is the left edge of every sheet and every home-grid row of that topic.

### 3.4 The three bodies
- **Diorama**: `DESIGN.md` §8 as it is: stage left, panel right (title, readout sentence,
  stats, legend sentence, actions).
- **Paper**: sheets on a 2-column grid (1 column under 1000 px). One sheet = one panel of
  APP.md §8.3:
  ```
  ┌▌ PANEL TITLE (section-title)            ⓘ │   ▌ = topic colour edge
  │  One sentence: what this shows.           │
  │  ┌─────────── board ───────────┐          │   the chart, on a board, with its peg helper
  │  └─────────────────────────────┘          │
  │  Legend sentence. Readout (sky) on hover.  │
  └────────────────────────────────────────────┘
  ```
  A sheet can be opened full width (a standard "expand" mini button).
- **Workshop**: `.row` lists with `.mini` buttons, a form, and one side card for the selected run.

### 3.5 Things that look the same everywhere
| Situation | What the owner sees |
|---|---|
| Loading | a peg carries a log across the empty board, with the sentence "Reading 300 years…" |
| Empty | one plain sentence + what to do; a peg sits on the card's edge (no scene) |
| Error | a plain sentence in a `.readout` with the danger wash. No storm, no shipwreck |
| A year is selected | a slider with the **slider rider**; where a stage is visible, **seasons follow the year** |
| A person is named | first name + surname, a peg dot in the family colour, always a link to Zoom › A life |
| A number | the unit, 2–3 significant figures, tabular figures, and its definition on hover |
| A job finishes | the job indicator's peg puts the log down; a `.tip` says "tau0.3 · seed 7 is ready" |

## 4. The titles

Section names stay the ones chosen in D-017: they are the four lenses of the home grid plus
Runs and Play, short, and not disguised.

| Section | Title on the page | Views (switch) and their question |
|---|---|---|
| Home | **Life Sim** | (none) "One island. Where do you want to look?" |
| Theory | **Theory** | **One notion**: How does this rule work? · **Connections**: What feeds what? · **In motion**: What does one household live through? · **Theory vs runs**: Did the formula predict the runs? |
| Big picture | **Big picture** | **Health check**: Is this world alive and stable? · **Over time**: How did each notion move? · **Classes & generations**: Who got what? · **Stories of the era**: What made the news? · **Across worlds**: What changes when a rule changes? |
| Zoom | **Zoom** | **Find someone**: Who is worth following? · **Heredity**: What was passed on? · **A family's fortune**: How did this family rise or fall? · **A life**: What happened to this person? |
| Patterns | **Patterns** | **Discoveries**: What emerged? · **Evolution**: Which genes won? · **Society's habits**: Which customs appeared? · **Free exploration**: How do two things relate? |
| Runs | **Runs** | (tabs) **Library** · **New run** · **Trash** |
| Play | **Play** | (tabs) **Betting Book** · **Adopt a Newborn** · **Twin Worlds** |

Panel titles are plain names (the "Panel" column of APP.md §8.3), in sentence case.
Notions are always called by the names of APP.md §8.4, never by a symbol alone or a column name.

## 5. Each section: layout and its one signature

Each section gets **one** signature idea from tier A. The others stay out, so sections feel
different without becoming a fairground.

### Home — the island and the grid
- Top: a wide, short stage (16:5): the **living village** of the current run (house sizes follow
  the wealth shares, pegs = family colours, graves = deaths). Trees shake and doors open under
  the hand (tier A). **Day and night** lives here and only here, eased and slow.
- Below: the **notion × lens grid** as one big card: 17 rows grouped by topic (colour edge),
  4 columns (Theory, Big picture, Zoom, Patterns), each cell one line and a link.
- Hovering a row wakes the matching thing on the island (hunger → need bubbles, mortality →
  graves ring, love → hearts). The island is the grid's illustration, not a separate toy.

### Theory — the workbench (Paper)
- **Signature: hiking the curve + slider rider.** Every curve sits on a board; a peg stands on
  the curve at the current input and walks when a slider moves. Each slider has its rider.
- *One notion*: left sheet = the notion sheet (name, equation in KaTeX in an `.eq` box, the
  MODEL.md text, parameters with values). Right sheet = the workbench (board + sliders).
  A notion picker (chips, filtered by topic) sits above both.
- *Connections*: the one Diorama view of Theory: notions are small houses on a calm meadow,
  dependencies are **paths in the grass**; pointing at a house lights what feeds it and what it
  feeds (bloodline pattern). No people, no sea.
- Voice: math book. "Hunger rises each day by h₀ and falls with food eaten."

### Big picture — the years from above (Paper + time bar)
- **Signature: one time bar for the whole section**, fixed at the bottom of the page: a slider
  with its rider over the run's years. Every board on the page shows a hiker at that year, and
  every readout speaks about that year. Scrubbing is God's hand here.
- *Health check*: six small boards (population, births and deaths, food price, Gini,
  happiness, mobility) + the seed-spread sheet.
- *Stories of the era*: Diorama: the village replay with **worn paths** and seasons, next to
  the **Gazette** front page as a paper sheet; pressing play is the Gazette time-lapse.
- *Across worlds*: the Atlas as a board (line with band, or heat map).
- Voice: reporter. "By year 180 the richest tenth held 41 % of the wealth."

### Zoom — among the people (Diorama)
- **Signature: the hand of God picks someone up.** Selecting a person anywhere in Zoom lifts
  their peg; the panel then tells that person's story. Clicking empty space puts them down.
- People wear **family hats**; a picked-up peg shows its **need bubbles**; deaths are **graves
  that bloom** when the family line continued.
- *Heredity*: the family tree is drawn as **roots under the island** (ancestors down, the
  living on the grass), gene bars in the panel.
- *A family's fortune* and *A life*: the river and the life timeline are boards on the stage;
  the panel holds the told story.
- Voice: storyteller. "Hugo was born in year 91 into the middle."

### Patterns — the notebook (Paper, the most sober)
- **Signature: the evidence card.** Every finding has the same anatomy: the claim in one
  sentence, the board that shows it, the "why it was picked" line, the effect size against
  drift and seed spread, and a **verdict tag**: supported · refuted · not testable yet.
- *Discoveries*: the feed, best first, 2 columns. *Evolution*: the gene fate board; on the
  fitness landscape the hiker is literal: a peg climbs toward the fitness peak.
- No village, no weather. The only living things are the hikers on hovered boards.
- Voice: scientist. Claim, number, caveat. Never "proves".

### Runs — the shed (Workshop)
- **Signature: launching a run = building a house.** In the queue, each run is a small house
  being built; its height is the real progress (year / years). Finished = roof on.
- Library = plain rows grouped by experiment and world, with disk sizes. Delete = a normal
  dialog and the trash. No sinking, no fog, no jars.
- Voice: plain. "3 runs, about 18 minutes, 80 MB."

### Play — the game table (Diorama)
- **Signature: bet on the trail.** The owner draws the trail on the board; at the reveal a peg
  hikes the real curve and the gap is the score. The scoreboard is a plain table.
- Adopt a Newborn uses pegs with hats and trait bars; Twin Worlds comes last (APP.md §9.8).

## 6. How things are written

- **English, sentence case** everywhere ("Find someone", not "Find Someone").
- **A title is a name, a subtitle is a question, a caption is an answer.** Section and panel
  titles are nouns; every view shows its question; every board has a legend sentence that
  answers "what am I looking at".
- **One voice per register** (§2), all in short sentences, present or simple past, no jargon.
- **No column names on screen** (`money_pc`, `H_mean`): use the notion's name and the symbol of
  MODEL.md in italics when it helps ("happiness *H*").
- **Small uppercase labels** (`.section-title`) only for panel titles and stat labels.
- **Numbers always carry their unit and their window** ("mean over years 120–300").
- **Uncertainty is written**, especially in Patterns: "3 seeds, spread ±0.04".
- Buttons are verbs: "Launch 6 runs", "Move to trash", "Put down".

## 7. Where each tier-A idea lives (and nowhere else)

| Idea | Home |
|---|---|
| Letters made of the world, tree "T" | wordmark, Theory and Big picture titles |
| Loading: a peg carries a log | every loading state, job indicator |
| Slider rider | every slider |
| Hiking the curve | Theory boards, Big picture boards, fitness landscape, Play reveal |
| Shaking trees, doors open, day and night | Home island |
| Seasons follow the years | any stage with a selected year (Home, Stories of the era, Zoom) |
| Paths worn into the grass | Stories of the era (replay), Connections map |
| Gazette time-lapse | Stories of the era |
| Hand of God, need bubbles, family hats, graves that bloom, roots as ancestry | Zoom |
| The village stomach | Big picture › Over time, topic Body |
| Launching a run = building a house | Runs queue |
| Bet on the trail | Play |
| Soft sounds | top-bar switch, off by default |
| Lantern at night | Home, only at night |

Tier B and C ideas are not planned anywhere; they are a reserve for a page that needs one.

## 8. What this changes elsewhere (after the owner's OK)
1. `DESIGN.md` §8: the three bodies, the page header, the navigation components; §6: the motion
   budget per register; checklist item 4 accepts "scrub" for Paper pages.
2. `tokens.css` + `DESIGN.md` §2.4: add `--gene`.
3. `base.css` + style guide: `.sheet` (card with topic edge), `.verdict` tag, the time bar.
4. `toy.js` + style guide: hiker on a board, slider rider, log carrier, hat, roots, building house.
5. `config/views.yaml` (M0): each view carries its `question` and its `body` (diorama / paper / workshop).
6. A style-guide page showing the three bodies side by side with the same header.

## 9. Open points for the owner
- Section names: kept as chosen (Theory, Big picture, Zoom, Patterns). Rename any?
- Day and night only on Home: agreed, or wanted elsewhere?
- Runs and Play use tabs instead of views + topics: agreed?
