# F-006 — Education bought by parents: does wealth finally matter for descendants?

**Date:** 2026-12-02 · **Model:** v1.6 (MODEL.md A14 education, on top of A12–A13) · **Runs:**
world E (education + altruism) `runs/edu_s{42,7,11}`; world E* (education, altruism channels off)
`runs/eduX_s{42,7,11}`; control: F-005 world B (altruism, no education) `runs/altB_s{42,7,11}`.
1000 founders, 600 years each.

## Predictions (written before the runs — MODEL.md A14)
1. Children of richer households (lower λ) are educated more; some intelligent children of poor
   households are not ("wasted talent").
2. Wealth persistence parent → child rises above F-005 (rank correlation 0.02–0.06).
3. α is no longer selected against (Z > −1), possibly upward — in E and also in E* (where the only
   thing α does is pay for school).
4. β_wage and/or β_wealth rise compared with F-005.
5. Couples' wealth correlation rises above F-005's ≈ 0.05 (homogamy).
6. Mincer-like return: each level raises wages by ≈ 15–20 %.

## Result — education separates rich and poor children, but still no dynasties
Reproduce: `python analysis/education.py runs/edu_s42 runs/edu_s7 runs/edu_s11 runs/eduX_s42 runs/eduX_s7 runs/eduX_s11`
and `python analysis/family.py --A runs/altB_s42 runs/altB_s7 runs/altB_s11 --B runs/edu_s42 runs/edu_s7 runs/edu_s11`

![education](img/F-006-education.png)

**Who gets educated** (children aged 14 after year 100, ~11 000 per run; ranges over the 6 runs):

| parents' wealth quintile | Q1 (poorest) | Q2 | Q3 | Q4 | Q5 (richest) |
|---|---|---|---|---|---|
| secondary | 45–49 % | 53–58 % | 56–59 % | 57–60 % | 57–61 % |
| higher | 7–9 % | 10–13 % | 12–15 % | 14–17 % | 17–21 % |

Among the most intelligent quarter of children: 45–50 % of the poorest fifth start secondary school,
against 57–62 % of the richest fifth. Diploma premium: +15–16 % (secondary), +29–31 % (higher).

**Selection** (Stouffer Z, 3 seeds each) and outcomes:

| | control (F-005 B: altruism, no school) | E* (school only) | E (school + altruism) |
|---|---|---|---|
| α altruism | −3.5 | **+0.5** | **−5.2** |
| β_wealth | −10.9 | −11.3 | **−4.4** (one seed ends positive) |
| β_wage | +5.5 | +8.6 | **+9.1** |
| δ desire | +12.9 | +13.6 | +11.9 |
| parent–child wealth rank correlation | 0.02–0.04 | 0.05–0.07 | 0.03–0.04 |
| couples' wealth correlation (formed after year 400) | 0.04–0.07 | −0.01–0.03 | 0.02–0.06 |
| couples' education correlation | — | 0.02–0.03 | 0.01–0.05 |
| starvation, % of deaths | 22–28 % | 19–22 % | 23–26 % |

### Predictions checked
1. **Richer children are educated more ✓** — 2.4× more often in higher education; about half of the
   most intelligent poor children never start secondary school ("wasted talent"). Nothing in the
   rules says "the rich educate their children": it comes from tuition costing a poor household its
   high λ.
2. **More wealth persistence ✗** (0.03–0.07, barely above the control).
3. **α no longer selected against: ✓ in E\*** (Z +0.5: paying for school is neutral for the parents'
   genes), **✗ in E** (Z −5.2): the losses come from the other channels (gifts of goods, feeding
   children last), not from education.
4. **Partners' resources pay off more: partly ✓** — β_wage is selected more strongly in both school
   worlds, and β_wealth is much less penalised in E (one seed turns positive), but not in E*.
5. **Homogamy ✗** — couples are not correlated in wealth or education (≈ 0.03).
6. **Mincer return ✓** — ≈ +15 % per level.

### Why still no dynasties: wealth does not reproduce itself
In this world a diploma raises a wage by 15–30 %, but income is mostly earned by effort and skill,
which converge for everybody (A6), and **wealth earns nothing**: savings have no interest, possessions
produce no income. A rich family's advantage is spent within a generation; there is no asset whose
income outlives its owner. Real dynasties rest on capital that yields a return — land, firms, rent
(r > g). With a Malthusian food price (A10), **land** is the natural candidate: if land were owned,
inherited and earned the rising food rent, wealth would compound, inheritance would matter, and a
rich partner would mean rich grandchildren. That is the next channel to test.

