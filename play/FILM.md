# The film: "The boy and the hill"

A documentary of about four minutes, drawn with the app's own kit, from one real run. Nothing in the engine was changed or
scripted: the code only chooses where to point the camera. The film shown is **seed 7, 300 founders, 200 years, `malthus.N_ref = 600`**
(every other parameter at its default).

## Make it again

```
python -m lifesim run --years 200 --n0 300 --seed 7 --set malthus.N_ref=600 --out runs/film_s7        # about 5 minutes
python play/film/make.py --run runs/film_s7 --work /tmp/film --out film.mp4                            # about 7 minutes
```

Needs NumPy, pyarrow, PyYAML, ffmpeg, node and Playwright's Chromium. Another run gives another film, if somebody in it lived such a story
(`story.py` says so when nobody did). `--who <id>` follows somebody else, `--only stills --stills 4` gives a picture every
4 seconds, `--serve` plays it live in a browser.

| Step | File | What it does |
|---|---|---|
| 1 | `world.py` | reads the logs: who lives where each year, home conditions, prices, deaths |
| 2 | `story.py` | chooses the life to follow and computes every fact said about it (`story.json`) |
| 3 | `script.py` | the scenes and captions, timed for reading (about 17 characters a second) (`script.json`) |
| 4 | `film.js` | `film.render(t)`: the frame of second t, always the same; `shoot.mjs` steps it and saves JPEGs |
| 5 | `sound.py` | music and effects synthesized from the same scenes, about -16 LUFS |

## How the life is chosen

Among everyone who lost a parent or a brother or sister before 18, was later the richest person of the island, had a child after that, and died:

    score = best rank + (1 - lowest rank before 20) + 0.5 losses + 0.5 (1 - last rank) + 0.02 min(50, living descendants)

A rank is the share of people poorer than you that year (0 to 1). Losses count double when hunger was the cause. The shape rewards a deep start, a high
top and a return: a circle is a better story than a line. **This is a deliberately extreme life, not a typical one.**

## Where each claim comes from

Wealth = money + possessions per member of the home (`money_pc + K_pc`). A yearly picture is taken at the end of a year. Months are the day of the event in a 365-day year.

| The film says | Source |
|---|---|
| Piet is born in year 33; his mother dies in February 44, his father in May, his sister Stella (6) in December | `events`: birth 33.57; deaths 44.14, 44.36 (starvation), 44.93 (starvation); persons 497, 353, 356, 534 |
| His father earns 1.44 a day, bread for three costs 1.95 | not in the logs: `story.budget` replays the same seed and reads the home 14 days after the mother's death. With a care load of 0.6 (two children under 13, A12) no effort is sustainable, so he gets the wage of zero effort. Savings end in year 44.31 |
| The children go to different homes; the woman who took Stella in dies in November | `events`: two `orphan_moved` with different homes; death of person 186 at 44.89 |
| Bread bubbles over their heads | each person's hunger, day by day, from the same replay |
| At 17 he is 401st of 410; at 22 only one person owns more; at 39 nobody does | `yearly`, years 50, 55, 72 (rank among everyone alive) |
| He leaves home without a coin | `events`, `gift`: 0.009 coins (and goods worth 64) |
| He works as hard as a person can | `effort_mean` is 1.00 on average from year 52 to 71 (the highest level) |
| Nineteen times more; about as unhappy as ever; 92 adults in 100 are happier | wealth 104 then 1,963; `H_mean` 0.78 then 0.57 (his lowest is 0.56); year 72 |
| He is tired, he is alone | effort 1 with discipline 0.82; one person in the home in year 72 |
| Feeling rich = have / (have + used to) | MODEL A4, comfort: (1 + κ) / (2 + κ + a); the film leaves out the 1s, the number shown keeps them. `K_pc` and `aspiration`: 104 and 107 give 0.50; 1,926 and 1,764 give 0.52 |
| Father at 46, two daughters, the fortune shrinks by 66 %, happiest in 33 years | births 80.22 and 81.40; wealth 1,299 (year 79) and 446 (year 84); H 0.68 in year 84, last as high in year 51 |
| Bread goes from 0.50 to 1.50 | `daily.p_food`, first and last day |
| Bread = people ÷ 600 | MODEL A10 with p₀ = 1, η = 1, N_ref = 600. Checked: the largest gap between the run's price and yesterday's people ÷ 600 is 0 |
| 29 people starved in the first 100 years, 186 in the next 100 | `events`, deaths with cause `starvation`; one stone each, at its year. The second century also has more people |
| He dies at 99, 698th of 805, happier than when he was the richest | death 133.52; year 132: H 0.77 against 0.57 |
| Around forty: he, his daughters, his grandchildren | mean wealth rank at ages 35 to 45 (as `analysis/mobility.py`): 0.97; 0.14 and 0.44; 0.06 to 0.57 |
| 44 of 901 people alive descend from him | `events` births, followed down; year 200 |

## What the film leaves out

- **Zelda.** From year 57 to 72 Piet shares his home with Zelda Prescott (person 225), the woman who had taken him in as an orphan, now widowed: he is 23, she is 64.
  The love market formed them as a couple. The film does not mention it, but the dip in "what he owned" is her moving in (the same wealth
  for two), and the jump at 39 is her death. His daughters' mother is Vesna Merritt (person 671).
- That more people means dearer bread is the rule we wrote (A10), not a discovery. What emerges is how far the hill climbs, who falls on the way, and that nobody intended it.
- One family is not a law: "the fortune was forgotten in one generation" is true of this one.
- Happiness fell for several reasons at once (tiredness, no children, aspiration). The balance shows only the last.

## What is drawn, and what is decoration

Data: every home and every person alive in the yearly picture (babies who died before their first one are not drawn), home condition, births, deaths, moves,
the hill and its stones, the climbers (one peg = 10 people), the crowd inside (one peg = 50 people), the parade (one post = 1 % of people), the graveyard (28 stones = all the deaths of the run).
Decoration: where a home stands, walks to the field, seasons, snow, smoke, the slopes at both ends of the hill, trees. Names are invented by `analysis/names.py`.
