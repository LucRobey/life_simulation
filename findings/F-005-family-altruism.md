# F-005 — Children as a decision and altruism: does wealth start to matter in love?

**Date:** 2026-12-01 · **Model:** v1.5 (MODEL.md A12 births decided, care fatigue; A13 altruism;
D-013 indexed pension) · **Runs:** world B (altruism on) `runs/altB_s{42,7,11}`, world A (altruism
off) `runs/altA_s{42,7,11}` — 1000 founders, 600 years each.

## Predictions (written before the runs — MODEL.md A12, A13)
Step 3a (both worlds):
1. The population settles to an equilibrium (births now respond to the food price).
2. Births are spaced: fewer intervals < 2 years than if births were random with the same rate.
3. δ (desire for children) is selected upward (Z > 3).
4. In couples the lower earner takes more of the care (corr(care share, wage advantage) < 0).
   (Caveat found while testing: the care split weighs skill investment too, so a young low-skill
   partner may keep working; the sign is not guaranteed.)
5. Parents are not less happy than the childless.

Step 3b (A vs B):
6. α is selected upward in B (Z > 3); in A it drifts (it does nothing there).
7. β_wealth is no longer selected against in B (Z ≥ −1) while it stays negative in A.
8. Wealth persistence parent → child is higher in B.
9. The wealth correlation within couples rises above ≈ 0 in B (the beginning of homogamy).

## Result — desire evolves, altruism does not; wealth still does not matter in love
Reproduce: `python analysis/family.py --A runs/altA_s42 runs/altA_s7 runs/altA_s11 --B runs/altB_s42 runs/altB_s7 runs/altB_s11`

![family](img/F-005-family.png)

**Selection** (Stouffer Z over ~20 generations × 3 seeds; |Z| > 3 = real):

| gene | world A (altruism off) | world B (altruism on) |
|---|---|---|
| δ desire for children | **+13.4** (means +0.77, +0.49, +0.52) | **+12.9** (+0.30, +0.28, +0.47) |
| α altruism | −0.3 (drift: it does nothing in A ✓) | **−3.5** (−0.55, −0.04, −0.17) |
| β_age | −16.1 | −18.3 |
| β_wealth | −12.3 | −10.9 |
| β_wage | +7.0 | +5.5 |
| β_happy | −10.6 | −11.3 |
| θ pickiness | −6.1 | −4.4 |

**World statistics** (last 200 years; one value per seed):

| | A | B |
|---|---|---|
| population (s.d.) | 1589 (16), 1517 (46), 1577 (34) | 1596 (15), 1578 (48), 1603 (15) |
| food price | 1.52–1.59 | 1.58–1.60 |
| starvation, % of deaths (after year 100) | 20–22 % | 22–28 % |
| famine victims who are children (after year 300) | 53 % | 67 % |
| parent–child wealth rank correlation | 0.05–0.06 | 0.02–0.04 |
| birth intervals < 2 years (random would give) | 25–27 % (25 %) | 27–30 % (26–27 %) |
| corr(care share, wage advantage) in couples | −0.11 to −0.27 | −0.13 to −0.22 |
| happiness 30–64: parents / childless | 0.71 / 0.57 | 0.71 / 0.57 |

### Predictions checked
1. **Equilibrium ✓ — but a grim one.** The population is very stable (s.d. 15–48 around ~1590), yet
   20–28 % of deaths are starvation, mostly children. See "the Malthusian trap" below.
2. **Birth spacing ✗.** Short intervals are as frequent as with random births.
3. **δ selected upward ✓✓** (Z ≈ +13 in both worlds): wanting children pays.
4. **The lower earner cares more ✓** (correlation −0.1 to −0.3), despite the skill-investment caveat.
5. **Parents happier than the childless ✓** (0.71 vs 0.57): the family need outweighs fatigue.
6. **α selected upward in B ✗ — it is selected *against* (Z −3.5).**
7. **β_wealth no longer penalised in B ✗** (Z −10.9 vs −12.3 in A). Gifts did not break the link
   between age and wealth among singles (correlation +0.53 in both worlds).
8. **More wealth persistence in B ✗** (0.02–0.04 vs 0.05–0.06).
9. **Homogamy in B ✗**: couples' wealth correlation ends near +0.05–0.1 in both worlds.

### Two lessons
**The Malthusian trap emerges from selection.** Desire for children is selected upward in every
run: in a world where success is relative, the lines that want more children out-reproduce the
others, so fertility keeps rising until hunger stops it. Restraint (fewer births when food is dear,
A12) still operates for each couple, but evolution erodes it. The equilibrium is set by famine —
the positive check — not by prudence. This is the classic argument that, without group selection,
a population ends up at the edge of subsistence.

**Altruism toward children loses — Hamilton's rule.** A parent shares half of their genes with a
child. Giving the child something is favoured only if the benefit to the child's descendants is
more than twice the cost to the parent's own (r·B > C with r = ½). Here the gifts are mostly
possessions (comfort), which barely change a child's survival or fertility, while the parent who
gives becomes poorer (higher λ → fewer later births) and, in famines, a low-α parent eats first and
survives to reproduce again. B/C is below 2, so α declines — and children are the main famine
victims in world B. Parental investment can only evolve if it really buys descendants.

### What it means for the owner's hypothesis (homogamy "for the children's sake")
The mechanism is right but the world lacks the channel: parents' wealth must **change children's
reproductive success**, not just their comfort. In this world money buys food and furniture; it does
not buy skills, health or a better partner. The natural next experiment is **education bought by
parents** (Part B §10): tuition → skill → wage → children's resources and attractiveness. Prediction
for that world: α and β_wealth selected upward, homogamy and dynasties appearing.

