# Findings

What the simulation taught us. One file per question or experiment:
**prediction (written before looking) → what happened → why (the math) → what's next.**
How we built things is in `Work History/`; this folder is about what we discovered.

| # | File | Question | Status |
|---|---|---|---|
| F-001 | [F-001-first-runs-v1.md](F-001-first-runs-v1.md) | What does the v1 world look like, and how does scarcity Φ change it? | first results |
| F-002 | [F-002-genome-baseline.md](F-002-genome-baseline.md) | With a Mendelian genome, is anything selected in the v1 world? (control experiment) | done: no — pure drift, as predicted |
| F-003 | [F-003-malthus.md](F-003-malthus.md) | Does a food price rising with population regulate it? Positive vs preventive check | done: famine yes, equilibrium no (one-sided regulation + age-mismatched couples); preventive check stabilises |
| F-004 | [F-004-love-market.md](F-004-love-market.md) | Which partner preferences evolve in a two-sided love market? | done: attraction to youth selected (Z ≈ −10, via men); wealth and happiness preferences selected *against* (they signal age); couples not age-similar yet (old single pool) |
| F-005 | [F-005-family-altruism.md](F-005-family-altruism.md) | Births as a decision and altruism (A/B): does wealth start to matter in love? | done: desire selected up (Z ≈ +13), Malthusian trap via famine; altruism selected *against* (Hamilton's rule); no homogamy yet |
| F-006 | [F-006-education.md](F-006-education.md) | Education bought by parents: does wealth finally matter for descendants? | done: rich children educated 2.4× more, wasted talent ≈ 50 %; α neutral with school only; still no persistence or homogamy (wealth earns nothing) |
| F-007 | [F-007-stable-founders.md](F-007-stable-founders.md) | Does a stable founding population remove the baby boom and its echoes? | done: birth-rate variability ÷4, echo gone, no founding famine |
| F-008 | [F-008-birth-gap.md](F-008-birth-gap.md) | What do 270 days between births change? | done: −4.5 % births over 100 years; no difference seen in years 100–300; age similarity of couples (A11.2) to check on more seeds |
| F-009 | [F-009-which-knobs-matter.md](F-009-which-knobs-matter.md) | Which of 27 knobs move the headline numbers, at half and double their default? | done: 13 move the population (Φ first), 12 the Gini, 11 happiness; for λ₂ the screen cannot tell (it sees only shifts above 81 % of the default; λ₂ has a floor of 2.04/√pairs) |
| F-010 | [F-010-character-and-work.md](F-010-character-and-work.md) | Which characters end happy, rich, with descendants? Does work make people happy, and for whom? | done: discipline first in all three, ambition +wealth −happiness, engagement happy but not selected; 91 % of work is for money, work lowers happiness directly in 97.6 % of worker-years; who works more is happier, yet each person is less happy in the years they work more |
| F-011 | [F-011-catching-up.md](F-011-catching-up.md) | Can a poor, able, hard-working child catch up with a rich, coasting one? How often, how fast? | done: yes, even odds at 19 or 20; at 30 wealthier in 55 % of the pairs, better paid in 76 %; the rich child's lead ends on leaving home (students keep it until 22); as a group poor children stay behind, through inherited character |

`bets.yaml` (written by the app, never by hand): the Betting Book, guesses locked before their result.
