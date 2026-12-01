# F-004 — The love market: which partner preferences evolve?

**Date:** 2026-12-01 · **Model:** v1.3 (love market, MODEL.md A11; Malthusian limit A10) ·
**Runs:** `runs/love_s42`, `runs/love_s7`, `runs/love_s11` — 1000 founders, 600 years (~20 generations).

## Predictions (written before the runs — MODEL.md A11)
At the start every preference gene is centred on 0: nobody cares about anything on average.
1. **β_age becomes strongly negative** (attraction to younger partners): a man paired for life
   with a woman past 42 has no more children. Births depend only on the woman's age, so selection
   should be detected mainly through men (Price z-scores by sex); women's mean moves too because
   the gene is shared (correlated response).
2. **Couples become similar in age** (age correlation rises; share of couples formed with a woman
   past 42 falls from its random-mating level), even if β_gap stays near 0.
3. **θ (pickiness) settles at an intermediate value.**
4. **β_wealth and β_wage stay weak** (parents' money barely helps children in this world), so the
   wealth correlation within couples stays low.
5. β_happy and β_similar drift (|z| < 3).
6. Early generations lose fertility, then recover as β_age evolves.

## Result — preferences do evolve, but not all as predicted
Reproduce: `python analysis/love.py runs/love_s42 runs/love_s7 runs/love_s11`

![love](img/F-004-love.png)

**Selection on the preference genes** (19 generations × 3 seeds; Stouffer combined Z = Σz/√n;
|Z| > 3 = real selection; drift alone moves a mean by ≈ 0.11 over the run):

| gene | change of the mean (3 seeds) | Z all | Z men | Z women | verdict |
|---|---|---|---|---|---|
| β_age (− = prefers younger) | −0.51, −0.40, −0.35 | **−9.8** | −9.8 | −3.8 | **selected, as predicted** (mainly through men ✓) |
| β_wealth | −0.35, −0.21, −0.13 | **−4.5** | −3.5 | −3.1 | **selected *against*** — not predicted |
| β_happy | −0.10, −0.32, −0.19 | **−4.2** | −4.9 | −0.9 | **selected against** — not predicted |
| θ pickiness | −0.12, −0.16, −0.14 | **−3.6** | −2.8 | −2.2 | less picky favoured (no plateau yet) |
| β_gap | −0.05, −0.03, −0.20 | −3.4 | −2.9 | −1.8 | weak: small age gaps favoured |
| β_wage | +0.04, +0.19, −0.09 | +1.4 | | | neutral ✓ |
| β_similar | +0.02, +0.11, +0.06 | +0.3 | | | neutral ✓ |

### What the predictions got right
1. **β_age is selected toward younger partners** — the strongest signal in the genome (Z ≈ −10), and
   through men far more than women, exactly as reasoned: only the woman's age limits births, so a man
   who picks a younger partner gains descendants; women's preference follows because the gene is shared.
5. β_wage and β_similar drift.
4. No wealth-assortative mating: the correlation of partners' wealth fell from +0.2 (founders) to ≈ 0.

### What they got wrong, and why (the interesting part)
- **Couples did not become similar in age** (prediction 2 ✗). The share of couples formed with a
  woman past 42 *rose* from 20 % (founders) to ~33 % and stayed there; the mean age gap went from
  12 to ~19 years. Reason: **the composition of the single pool**. Young singles pair quickly and
  leave the market; widows and widowers stay. At any moment the singles are old (mean age 42, 28 %
  aged 60+), so a young searcher mostly *meets* old people. A preference of −0.5 (half a unit of
  "chemistry") is not yet enough to refuse them. Evolution is pushing (Z ≈ −10) but 20 generations
  of selection are slow against this stock-and-flow effect of a search market.
- **Preferring wealth is selected against** (prediction 4 said neutral). Among singles of fertile
  age (18–45), money correlates with age (+0.27): people leave home with nothing and save over the
  years, so the richer single is the older one. Wanting a rich partner means, in practice, wanting
  an older one — fewer fertile years. Evolution "reads" wealth as a signal of age.
- **Preferring happiness is selected against**: among all singles, happiness rises with age (+0.48 —
  retirees without children or fatigue are the happiest), so a taste for happy partners attracts
  people toward the elderly. Within 18–45 the correlation is ~0, which is why selection acts through
  men meeting old singles.
- **Pickiness decreases**: being picky delays pairing and costs fertile years; in this world the
  benefit of waiting (a younger partner later) does not compensate.

### What it teaches
A preference is never selected "for itself" but for **what the perceived feature predicts about
descendants in this particular world**. Here wealth and happiness are proxies for age, so they are
penalised. In a world where parents' money helps children (step 3: altruism, gifts, bequests), the
prediction is that β_wealth could turn positive — the A/B test planned in D-009 is now sharper:
wealth must become more valuable than the age it signals.

