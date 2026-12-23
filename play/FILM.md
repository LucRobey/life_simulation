# The film: "The boy and the hill"

A documentary of about four minutes, drawn with the app's own kit, from one real run. Nothing in the engine was changed or
scripted: the code only chooses where to point the camera. The film shown is **seed 7, 300 founders, 200 years, `malthus.N_ref = 600`**
(every other parameter at its default).

## Make it again

```
python -m lifesim run --years 200 --n0 300 --seed 7 --set malthus.N_ref=600 --out runs/film_s7        # about 5 minutes
python play/film/make.py --run runs/film_s7 --work /tmp/film --out film.mp4 --small film-small.mp4     # about 15 minutes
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
| 5 | `sound.py` | music and effects synthesized from the same scenes, about -16 LUFS. `DENSITY` is the share of the possible notes that are played: it thins with every loss, fills as he climbs and as the crowd grows; the music stops when Stella dies |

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
| At 17 he is 401st of 410; at 22 only one person owns more; at 39 he is the richest | `yearly`, years 50, 55, 72 (rank among everyone alive) |
| He leaves home with no money, just belongings worth 64 coins | `events`, `gift` in year 51.57: 0.009 coins and goods worth 63.8 |
| He works as hard as a person can | `effort_mean` is 1.00 on average from year 52 to 71 (the highest level) |
| He shares his home with Zelda, a widow; when she dies, everything is his | `events`: `pair` with person 225 at 57.24 (her partner Javier died at 56.98), her death at 72.28. What he owns is counted per person at home: 1,659 (alone, year 56), 996 (with her, 57), 1,004 (71), 1,963 (alone again, 72). **Work took him from 401st to 2nd; the last step, to 1st, is her death** |
| Nineteen times more; about as unhappy as ever; 92 adults in 100 are happier | wealth 104 then 1,963; `H_mean` 0.78 then 0.57 (his lowest is 0.56); year 72 |
| He is tired; alone | effort 1 with discipline 0.82; one person in the home in year 72. The little line of pegs is the 331 adults of that year in 100 steps of `H_mean` |
| Feeling rich = have / (have + used to) | MODEL A4, comfort: (1 + κ) / (2 + κ + a); shown in full, with κ = what he has and a = what he is used to. `K_pc` and `aspiration`: 104 and 107 give 0.50; 1,926 and 1,764 give 0.52 |
| Father at 46, two daughters, each one's share falls by 66 %, happiest in 33 years | births 80.22 and 81.40; wealth 1,299 (year 79) and 446 (year 84); H 0.68 in year 84, last as high in year 51 |
| Bread goes from 0.50 to 1.50 | `daily.p_food`, first and last day |
| 300 ÷ 600 = 0.50, then 901 ÷ 600 = 1.50 | MODEL A10 with p₀ = 1, η = 1, N_ref = 600. Checked: the largest gap between the run's price and yesterday's people ÷ 600 is 0 |
| 29 people starved in the first 100 years, 186 in the next 100 | `events`, deaths with cause `starvation`; one stone each, at its year |
| Of every 1,000 people, 7 starved in ten years, then 23 | deaths ÷ person-years (sum of `daily.pop` ÷ 365): 29 ÷ 42,900 = 0.68 and 186 ÷ 81,965 = 2.27 a year per 1,000. So hunger deaths rose 6.4 times, but the risk 3.4 times: the rest is a larger population |
| The five signs | A3: hunger +0.25 a day, one food unit; A6: the wage grows with effort and skill; A11: both accept; A12: births more likely when joy exceeds cost; A7: a Gompertz slope of 0.085 a year doubles in ln 2 ÷ 0.085 = 8.2 years |
| At 99 he is 698th of 805, then he dies; happier than when he was the richest | death 133.52; year 132: H 0.77 against 0.57 |
| Around forty: he, his daughters, his grandchildren | mean wealth rank at ages 35 to 45 (as `analysis/mobility.py`): 0.97; 0.14 and 0.44; 0.06 to 0.57 |
| 44 of 901 people alive descend from him | `events` births, followed down; year 200 |

## What the film leaves out

- **Who Zelda is.** Zelda Prescott (person 225) is the woman who had taken Piet in as an orphan. Her husband Javier dies in year 56.98; in year 57.24
  the love market makes her and Piet a couple: he is 23, she is 64. The film says that they share a home and that he inherits from her; it does not say
  how they met, nor the age gap. (The market has no upper age limit and no rule about former guardians: the pair is the model's, not ours.)
  His daughters' mother is Vesna Merritt (person 671).
- That more people means dearer bread is the rule we wrote (A10), not a discovery; the film says so. What emerges is how far the hill climbs, who falls on the way, and that nobody intended it.
- One family is not a law: "the fortune was forgotten in one generation" is true of this one.
- Happiness fell for several reasons at once (tiredness, no children, aspiration). The balance shows only the last.

## What is drawn, and what is decoration

Data: every home and every person alive in the yearly picture (babies who died before their first one are not drawn), home condition, births, deaths, moves,
the hill and its stones, the climbers (one peg = 10 people), the crowd inside (one peg = 50 people), the parade (one post = 1 % of people), the graveyard (28 stones = all the deaths of the run).
Decoration: where a home stands, walks to the field, seasons (in the scene of the daughters one slow summer stands for four years), snow, smoke, the slopes at both ends of the hill, trees. Neighbours who would hide the people we follow are faded, and the street empties when Stella dies. Names are invented by `analysis/names.py`.
