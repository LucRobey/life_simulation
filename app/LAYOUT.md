# The app: story, layout and navigation

**Status: decided by the owner (2026-12-03), [D-018](../Work%20History/decisions/D-018-world-is-the-page.md).**
This file is the source of truth for *what is on screen, where, what it is called and how you
move*. `VISION.md` says what it should feel like, `DESIGN.md` how it is drawn, `IDEAS.md` what
the owner likes, `docs/APP.md` what the app computes (panels, data, server, milestones).

**The reference mockup is `static/design/reference/mockup.html`** (start the `styleguide` server,
then open `/design/reference/mockup.html`). Play with it before building any page: when this text
and the mockup disagree on a detail, ask the owner. The mockup's data and equations are
invented; its code is exploration, not the app's code.

How we got here (all kept in `static/design/archive/`, with the owner's reactions in `IDEAS.md`
part 1): proposal A (one island, six distances) and B (six chapters) → the owner chose B → B2
(the world is the page) → B3 (every object has an inside) → an independent review → B4, which
is the reference mockup.

**Only the overall design is fixed here.** The exact objects, fields and details of each
chapter are settled at the start of its milestone (`docs/APP.md` §10), with the owner.

---

## 1. The story

**The app tells the story of one experiment, and playing God is a loop.** You write the rules,
build a world, let the years run, meet the people, write down what emerged, bet on what a new
rule would do, and start again. Nobody decided this society: the app shows how it appeared.

There is **one island on the desk: the current world.** Every chapter looks at that same island.

| # | Chapter (the sign) | The question | The island shows | Was (D-017) |
|---|---|---|---|---|
| 0 | **The story so far** (cover) | Where were you? | the village today, alive | Home |
| 1 | **The rules** | What did you decide, and what does each rule do alone? | an empty meadow, one hut per rule, paths = what feeds what | Theory |
| 2 | **A new world** | Which world do you put under these rules? | the sea of worlds: one islet per world, one house per run | Runs (+ Atlas) |
| 3 | **The years** | What did the whole society do, year after year? | the village in the year of the time bar | Big picture |
| 4 | **The people** | What happened to this family, this life? | the people alive that year; the family roots under the island | Zoom |
| 5 | **The findings** | What emerged, and is it real? | flags planted where each finding lives | Patterns |
| 6 | **The next bet** | Guess first, then change a rule. | the bet board | Play |
| – | **My workbench** (outside the story) | Your own charts, side by side. | no island: a plain grid | new |

Every page ends with **one sentence that leads to the next chapter** ("One life is a story. Is
it a pattern?") and a button to go there. Chapter 6 leads back to chapter 1. Any chapter can
be opened directly from its sign.

## 2. The seven rules

1. **The world is the page.** Each chapter is one big stage. There is never a picture on top
   and a dashboard underneath.
2. **You find things in the world, you read them on paper.** Objects on the island are how you
   reach data. Equations, exact numbers, tables and forms stay plain and legible, on sheets.
3. **Every object has an inside. Three depths, always the same:**
   - *point* at it → a tooltip card (what is this?);
   - *click* it → a **sheet** slides in from the right (one board, its sentence, its switches);
     the island shifts so the object stays visible;
   - *walk in* (huts, the workbench, the family river) → the view **zooms into a room** that
     fills the stage. "← Back to the island" zooms out.
4. **Standard controls stay standard; a peg does the job on them.** Buttons, sliders, selects,
   chips and the search box are normal controls. Pegs live on them: the climber on the menu,
   the rider on a slider, the teacher at the blackboard, pegs carrying parameter signs, pegs
   carrying logs while something loads or is built. Never replace a control by an object.
5. **Every chapter has a plain list.** A notice board (or its equivalent) lists everything the
   chapter holds, so no data depends on finding the right object. Objects are shortcuts.
6. **You always know where you are.** The top right shows the world, the seed and the year. The
   year is **one shared "now"**: set in The years, used by The people, the findings and every
   pinned chart.
7. **Any board can be pinned.** "Pin to my workbench" sends a copy to the workbench, the one
   place that is deliberately a grid of charts.

## 3. The skeleton (every page)
The living island (D-023, M19): one window, never scrolled. The island takes the place left free by what floats
on it, and moves there when a sheet opens; nothing written ever covers it.

```
┌ branch ──────────┬ title card ────────┬──────────────── [Food ▾] [default · seed 42 · year 180 ▾] ┐
│ 🌳═══════════     │ CHAPTER 3 OF 6     │                                        ┌ sheet (380) ────┐ │
│  ┆  Cover         │ The years          │                                        │ title           │ │
│  ┆  1 The rules   │ What did they do?  │                                        │ sentence        │ │
│  ┆  2 A new world └────────────────────┘             the island                 │ board + pin     │ │
│  ┆ ●3 The years    (Village) (Money) …                                          │ switches        │ │
│  ┆  4 The people                                                                └─────────────────┘ │
│  ┆  5 The findings          ┌ year bar ───────────────────────┐                                     │
│  ┆  6 The next bet          │ ▶ Year 180   ▁▂▃▅▆●▆▇   Compare │      [How to read] [Everything here] │
│  My workbench               │ people · happiness · Gini · food │    Who lived inside it? Chapter 4 →  │
│  [search]  jobs             └─────────────────────────────────┘                                     │
└───────────────────────────────────────────────────────────────────────────────────────────────────┘
```

### 3.1 The branch menu (left, over the sea)
- A tree trunk and a branch; **the chapters are wooden signs hanging from it** on two ropes,
  each sign hanging from the one above, swaying very slightly. Each sign is a real `<button>`:
  small line ("Chapter 3"), name; the current sign adds one status line for the current world ("300 years").
- Active sign = coral. **The climber**, a peg, sits on the active sign and climbs along the
  rope to the next one when you change page.
- Below a gap: the **My workbench** sign (card colour, with the number of pinned charts).
- Under the signs, plain controls: the **search box** ("Find a chapter, a run or a person") and the
  **job indicator** (a peg carrying a log, only while runs compute).
- Under 900 px the signs are one row at the top, the title card under them, and a sheet rises from the bottom.

### 3.2 The title card (top left), and where you are (top right)
Chapter number, title, the question; The years adds its lens chips under the card. Top right: the subject you
follow (§3.5), then **the world, the seed and the year**, always shown; a click opens the list of worlds.

### 3.3 The year bar (bottom centre): The years, The people, The findings
A normal slider over the run's years, and above it **the hill**: the curve of one number over the whole run, solid
up to the shown year, with a peg hiking on it. Four numbers under it (people alive, happiness, Gini of wealth, food
price) give the year's values; a click changes the hill. It plays when you press **Play** (never by itself: motion
must not pull the eye while you read; owner, M4). **Compare** opens **Compare with** (another world, dashed) and
**Show the seeds** (faint lines): they draw on the hill and on every board. The people has its **Show me** chips in a
row above the bar.

### 3.3b The ways on (bottom right)
**How to read**: what to do here, each mark drawn with one sentence (`static/marks.js`), which movements are only
decoration, then the exact rules with their numbers (the server's words). **Everything here**: the chapter's plain
list (rule 5). Then the way to the next chapter: why, and where.

### 3.4 Sheets, rooms, boards
- **Sheet:** 380 px card on the right, under the top right. Title, one sentence, one board, switches (for example
  "Everyone / Rich and poor"), "Pin to my workbench", Close. A click on the sea closes it.
- **Room:** covers everything but the menu, after a zoom from the clicked object; nothing moves under it. Header: "← Back to the
  island", small label, title. Rooms scroll if they are taller than the stage.
- **Board:** every chart is drawn on a wooden board with **one peg standing on the curve**
  (at the shared year, or at the mouse). A second world is a dashed line; seeds are faint lines.

### 3.5 A subject: a way across the chapters (D-022)
Food, Money, Work, School, Love, Children, Happiness, Ageing and death, Genes: nine subjects, each an opening question and a few of
the 17 rules. A subject is **not a chapter and has no sign on the branch**. It is chosen at the top right or on the cover, stays while you move between
chapters, and its name at the top right opens its sheet: the lesson, then what each chapter holds about it, then "All subjects". On the
meadow its huts stay bright and the others fade. Its **lesson** is a room of The rules: one step at a time, never a long page
(APP.md §9.12).

### 3.5b The camera
- **The island is whole** when you arrive. The camera goes to the person you pick (The people) or follow (The years, on the
  whole island only: through a lens, all three islets stay in sight) and stays with them while they walk
  (`look.zoom_person`). A chapter says whom to follow with `view.focus()`; the shell does the rest.
- **You take over at any time:** the wheel zooms where the pointer is (on the person you follow, if there is one), up to
  `look.zoom_max`; dragging moves. A drag is never a click. **Esc**, closing the sheet, or **The whole island** (bottom right,
  shown once you moved it) goes back. Another chapter starts whole again.
- **The thread:** a dotted coral line ties what you picked on the island to its sheet, so you always see what a sheet is about.

### 3.5c A change of chapter
It stays the same island. Between The rules and the chapters of the village, what leaves sinks into the ground from the
square outwards, then what comes rises the same way (1.5 s in all; nothing with reduced motion). The years, The people and The findings
show the same village at the same year, so the homes simply stay; the flags of The findings are planted one by one.

### 3.6 The village and its time (The years, The people, The findings)
- **Streets** (`static/lib/streets.js`): homes stand along ring streets round a square, joined by six straight ones: three rings,
  and one more outside, everything drawn smaller, when the run has more homes than they hold. A household keeps its place
  for its whole life; homes never overlap. The five places stand round the square with a **picture sign** (loaf, book, coin,
  child, crown), with the well, the notice board and the newspaper stand between them; the field is west, the graveyard east, the pier south.
- **Play has two paces**, a switch beside it. **"Live it"**: a year lasts `look.live_seconds`, with its seasons, and every
  event of the followed homes is played: a newborn hops out with a heart, someone who dies rises and fades, someone who changes
  household walks there by the streets, a home bounces when its condition changes, people who join or leave the followed homes
  come and go by the pier. At most `look.words_max` words float at once. **"Fast"**: `look.fast_years` years a second, no event.
  The year bar gives the same events in words, so nothing is lost when motion is reduced.
- **The server finds the events** (`app/panels/lenses.py` `events`), the page only plays them.
- **A lens** pulls the island into three islets in about a second; each home (or person) travels to its class.
- **The findings** pale the village and plant their flags round the square, topic by topic.

## 4. The chapters in detail

Panel ids (T1, B2…) refer to `docs/APP.md` §8.3. Every panel has a home here; "notice board"
means it is reached from the chapter's plain list.

### 0 · The story so far (cover)
The village of the shared year **at night**, the only night in the app. The homes are the followed households, each where it
stands in The years. **A window is lit when everyone in the home ate enough that year**; a dark one means someone went short.
A click on a home walks into it (The people). Lamps and fireflies are decoration. The nine subjects stand under the
island. The wealth fifths, once drawn as houses and pegs, are in "Everything here". Day breaks when you leave.

### 1 · The rules
- **Meadow:** nobody lives here. One hut per notion (17), grouped by topic round the notice board, its **name on a tag**
  and its **roof in the topic's colour**. The topic's name over a group opens its list of rules. No path is drawn until you
  point at a hut (or pick one): then a path in its colour runs to every rule it feeds, a white one comes from every rule that
  feeds it, beads run from cause to effect, and the rest fades. The test tube and the lever rack stand at the edge, named too.
- **The schoolroom (inside a hut) = T2 + T3.** Generated from the notion registry, never
  hand-built per rule:
  - **blackboard:** the equation (KaTeX); each term can be pointed at; a **teacher peg** walks
    under the term, points, and the explanation appears in one plain sentence;
  - **curve board** with its peg, "Pin";
  - **parameters = pegs carrying signs** ("g = 0.085") above normal sliders; the curve comes
    from the model's own function (APP.md principle), asked from the server while the
    slider moves;
  - **doors** at the top: "Fed by" and "Feeds" lead to the neighbouring rules' rooms;
  - **"Put someone from this run on the board"** marks a real person on the curve (**T8**);
  - **"Put the runs on the board"** overlays what runs did on the formula (**T7**);
  - **"Read the full section"** shows the MODEL.md text.
- **Ripple (T5):** after a slider moves, the meadow's paths pulse downstream and the affected
  huts show an up or down sign.
- **Test tube (T6):** one house at the edge of the meadow where a single household lives a
  few years at fixed prices.
- **Lever rack (T9):** at the meadow's edge, one lever per knob of the screen; its room ranks
  the knobs by how far each moves the headline numbers (APP.md §9.11).

### 2 · A new world
- **Seen from above:** the camera moves up from your island until it is one of many, and comes back down on it when you leave.
- **The sea of worlds = R1.** One islet per world, one house per run (seed). The current world
  has a flag. Islets of one experiment line up along the parameter that changes, so the sea
  is also the **Atlas (B9)**. The telescope on the shore opens its room: the line of one number
  along the knob (or a map over two knobs), each world a click away.
- **Launching = building (R3).** The empty plot opens the launch form (a plain form, with the
  estimate of time and disk). Each new run is a house whose walls rise with the real progress
  (year / years), with scaffolding and pegs carrying logs; the roof goes on when it is done.
  Builders with nothing to do fish from the shore.
- **The experiment room (M20):** ask one "what if?", guess one number, run pairs of twin worlds, read one sentence (APP.md §9.13).
  Reached from a lesson, a subject's sheet, or the empty plot.
- **World sheet = R2, B8:** seeds with progress or headline numbers, "Enter this world"
  (makes it the current world), "Move to trash" (**R4**, plain dialog; the trash is a list).

### 3 · The years
- **Lenses (B10; owner, 2026-12-03; approved mockup `static/design/lenses/`).** A row of chips
  above the stage: **Village** · Money · Happiness · Hunger · Genes (then one chip per trait) ·
  Education · Age · Family · Wage. The rules of each lens are in `docs/ANALYSIS.md` (Lenses).
  - **Village** is the island below, with its places, and its homes are **real households**
    (one in `sample_every`, said in "How to read"), each drawn by its state: the home's condition
    is its wealth against the median (ruin, shack, house, nice house, manor), chimney smoke = it
    ate; a peg's colour is its happiness, it slumps when unhappy, a bread bubble when short of
    food, pale and pulsing when hungry (`DESIGN.md` §5).
  - **Any other lens** splits the world into **three islets joined by two bridges**, sized by the
    class's share of the whole population (radius ∝ √share). Homes (or people, for the person
    lenses) live on the islet of their class and **walk across the bridges** when it changes.
    Each islet has a sign (its name, share, head count; arrivals + and departures − for the
    person lenses); each bridge shows who crossed it since last year, each way (everyone, not
    only the sample). Where the measure is a living condition (money, happiness, hunger, wage)
    the bad islet is dry and bare and the good one lush; the others stay plain.
  - The places and the notice board belong to the Village; in a lens they make way for the islets.
    In the Village the places are landmarks with a picture sign (the richest house included: it no
    longer stands for the richest fifth, since the homes are now real households).
  - Each islet's sign opens the islet's sheet: its share, arrivals and departures, the share that
    stays one more year P_kk and the expected stay 1 / (1 − P_kk) (whole run, and the last
    `lenses.stay_window` years at the shown year).
    The year bar, Play and the year are shared by every lens.
  - **Follow someone:** click a peg (or a home: its eldest) and they get a ring and a flag; a
    dotted trail follows them across islets and years, a grave ends it. Their **story sheet**
    lists their life up to the shown year (households, crossings in this lens, living children,
    first hunger, death; written by the server) and opens their life (Z4) once M8 exists.
- **The village is the data (B1, B6):** houses appear with the population and their sizes
  follow the wealth shares; graves fill the graveyard; pegs take the happiness of their fifth;
  trees follow mean happiness; the year bar gives the headline numbers of that year.
  *In the reserve (owner, M4: decoration, no milestone yet):* paths that wear into the grass,
  graves that bloom when the line lives on, trees that turn with the seasons.
- **Places are shortcuts to series (B2):** the bakery (food price), the richest house
  (Gini of wealth, and the mobility matrix **B5** in its sheet from M10), the graveyard (age at
  death, deaths of hunger), the square (happiness), the school (share of adults with a
  diploma), the market (wage, value of money), the nursery (births). A series that differs
  between people has the "Rich and poor" switch (bottom and top wealth fifth).
- **The notice board** by the square lists **every** series by topic (**B2**), with the
  distribution strips (**B3**) and the splits by class, age and sex (**B4**, generation is its own board in the customs room; the
  "Rich and poor" switch is the first of them).
- **Compare** on the year bar = **B8, B9** on every board.
- **The Gazette (B7):** a newspaper at the square; each decade's front page as the bar passes.

### 4 · The people
- The island shows **a sample of the people alive in the chosen year**: the members of the
  homes of The years' lenses (households whose id is a multiple of `lenses.sample_every`,
  about 130 people of 1,300 in fstable_s42), so a person can be followed across both chapters.
  The year bar says it: "1 in 10 households". A peg shows its year with the lenses' states
  (colour = H, slump when unhappy, bread bubble or pale when hungry, `DESIGN.md` §5).
- **Show me chips = casting (Z7):** the richest, the biggest fall, the longest line, the
  hungry… each lights the matching people and fades the rest. **Search = Z9.**
- **Pick someone up (Z4):** the peg lifts, three bubbles appear (what the yearly
  log holds per person: food = hunger, work = effort, comfort = the need left by the
  household's possessions per member against its aspiration, 1 − s_c, APP.md §9.3; fatigue and security are not logged per person), the family stays bright
  and its houses get a ring. The sheet tells the life in words and shows its board.
- **Lift the island: the family roots (Z1, Z6).** No page change: the island rises and
  shrinks to the top of the stage, a block of earth hangs under it over the sea (its pier is gone, nobody walks), and the roots
  grow down one generation at a time.
  - **Depth is birth year** (a line in the soil every 50 years), so the vertical axis is data.
  - **A root has the colour of that ancestor's family:** a marriage is another colour joining.
  - The last three generations (`people.roots_thick`: parents, grandparents,
    great-grandparents, at most 14) are thick roots with a face. Older ancestors are too many
    to draw one by one (after 300 years a person has about 1,000, up to 1,900): each
    great-great-grandparent (≤ 16) starts **one hair-root bundle** holding everyone behind
    them, thickness ∝ √(people in it); clicking a bundle makes that ancestor the person in
    focus and the roots regrow. Shared ancestors merge. The sheet says "descends from 357 of
    1,000 founders" and the five largest founder shares (ANALYSIS.md).
  - **Children stand on the edge of the island**; big branches collapse to "+n".
  - **Follow a gene:** a chip lights one thread from the person down to the founder it came
    from, with a knot where it mutated.
  - **Move:** click anyone (the roots regrow around them and the year follows), or keys:
    ← father, → mother, ↑ first child, S spouse, Esc puts the island down.
  - The layout (faces and bundles) is computed by the server; a founder can have 3,600
    descendants, so the children on the edge are always the person's own, never a founder's.
- **Family river (Z3)** is a room opened from the roots. **A household's year (Z5)** is the
  inside of a house: click one to walk in (built 2026-12-22, APP.md §9.3). In a run made before, it shows
  the year's income, food and comfort only. **Two fates (Z8):** two people in hand at once. **Breeding bench (Z2):**
  from the roots, pair two people.

### 5 · The findings
- Runs produce their findings themselves (`analysis/digest.py`, APP.md §8.5); the app only
  reads them.
- **Flags** are planted where the strongest findings live (**P5**). Colour *and* word give the
  verdict: supported, refuted, not testable yet. A flag's sheet is an **evidence card**: the
  claim in one sentence, the board, the effect against drift and seed spread, why it was picked.
- **The notice board** lists all findings and the **hypothesis board (P6)**, and opens the
  rooms of **P1–P3** (gene fate, fitness landscape, winners), **P7** and **P8**.
- **The hypothesis board (P6, M7)** is a room: every prediction ever written (MODEL.md C5, A11,
  ANALYSIS.md), grouped by where it was written, one row each: its number, the prediction in
  one sentence, the verdict (colour, mark and word: supported, refuted, undecided, not testable
  yet) and its z. A row opens the evidence card. Nothing is hidden: an untestable prediction says
  what it waits for.
- **The findings list (P5)** is the notice board's list: every card best first, with chips by
  verdict and by topic. Flags stand only for the supported and refuted cards, at the place of
  their topic; the others live in the list and on the board.
- **The pattern search (M21)** is a room: "What emerged around food?", links between two facts of a life that hold in every world
  and that no rule contains (APP.md §9.14). Reached from a lesson, a subject's sheet, or the notice board.

### 6 · The next bet
- **The same island**, with one easel per question along the trail, its name and state on tags; easels rise and sink like the huts.
- **Bet on the trail (G1):** draw your curve on the board before any result is shown; at the
  reveal a peg hikes what the worlds really did, and the sign reads "ready to reveal" when the roofs are on
  (built in M13, `docs/APP.md` §9.6). Until then its worlds are sealed. Later: a saved bet pre-fills the
  empty plot of chapter 2.
- **Adopt a newborn (G2)** starts at the nursery of The years: its room holds eight cradles, then
  their race through life (built in M13, `docs/APP.md` §9.7). **Twin worlds (G3)** is the mirror on this island: one founder's life in two worlds that
  share their dice (built in M14, `docs/APP.md` §9.8).

### My workbench
A plain grid. Pinned boards (still linked to the shared year), its own time bar, and "Draw a
new chart": show *this*, against *that*, for *this group*, compared with *that world or the
theory* (**P4**). This is where side-by-side comparison happens.

## 5. How things are written
- English, sentence case. Chapter names are those of §1; do not rename them.
- **A title is a name, a caption is a question, a legend is an answer.**
- One voice per chapter: math book in The rules ("the risk doubles every ln 2 / g years"),
  reporter in The years, storyteller in The people ("Rosa was born in year 197 into the upper
  middle fifth"), scientist in The findings (claim, number, caveat; never "proves"), plain in
  A new world ("3 runs, about 18 minutes, 350 MB").
- No column names on screen. Numbers carry their unit and their window. Uncertainty is written.
- Buttons are verbs: "Launch 3 runs", "Put the island down", "Pin to my workbench".
- Invented or placeholder data is labelled.

## 6. What must never happen (from the owner's grades and reactions)
- A page that is a picture plus a dashboard. A chapter with nothing to click on the island.
- A control disguised as an object, or data that can only be reached by finding an object.
- Effects that break or shake the whole world; perspective changes that look like an
  aquarium with a floor (the lifted island keeps the sea and the same point of view).
- Motion that pulls the eye while reading a sheet or a room.
- A page that does not say which world, seed and year it shows.

## 7. To build this for real
1. **`toy.js` + style guide** (milestone M1; each in its own commit before a page uses it): half-built house
   with scaffolding, sign post, well, notice board, need bubbles, fishing peg, branch and
   hanging signs, the climber, sign-carrying peg, teacher with pointer, earth block, root and
   medallion, hiker on a board. `toy.stage` re-measures its canvas after a zoom.
2. **`base.css` + style guide:** `.sign`, `.sheetbox`, `.inside` (room), `.cap2` (caption),
   `.timecard`, `.door`, `.bb` (blackboard), `.verdict`, `.chips`, the search results list.
3. **Tokens:** a `--gene` colour for the Genes topic (the mockup uses `--ink-muted`).
4. **Scenes are data-driven:** each chapter's objects come from the server (places and their
   series, worlds and runs, people alive in a year, findings with a location hint).
5. `docs/APP.md` keeps the panels, the data contract and the milestones; where it says
   "section", read "chapter" (§1 table), and where it describes a page layout, this file wins.
