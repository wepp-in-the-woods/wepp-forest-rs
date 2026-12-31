# Blackwood GW7a sequential calibration

28 December 2026 · [One-way aquifer](../../20261228_groundwater/gw7a/README.md) · [Sediment study](../package.md)

Use the original 601 HBP 3.0 passes and the private GW7a executable. Route 315 reaches from empty stocks for all of 1980–92. Fit the same 3,925 days with observed water and suspended load from 1 January 1982 through 29 September 1992. Use the original hill inputs, channel geometry, soil boundary and 36 storm windows, with no holdout. The operator specified a one-way deep aquifer. Any water entering it stays there. Hold channel sediment at the original R3 settings during water selection.

## Water

Retain the [previous arithmetic mean of daily NSE and KGE](../outlet/plan.md). Report total bias, measured summer low weeks, seasonal contrast, flood volumes and peak timing separately. Use the identical eleven gauge-selected weeks from the [recession analysis](../recession/README.md). Also identify the best matched low-week trial by mean absolute error. That contrast must not change the sediment driver.

Reuse the GW7a control cases. Start with all ordinary shallow drainage returning locally. The previous 50 mm case with full return nearly balanced volume but ran too low in dry weeks. Cross 25, 50, 100 and 200 mm with 30, 60 and 120 days. These double the previously tested ranges to cover storage approaching one season of recharge and recession from late spring into September. Allocate additional volume by direct contributing hill area as before. Test shorter turnover or smaller storage if the maximum is on the lower edge. Test deep losses near the best region and refine before freezing the highest scoring verified history. No sediment-based selection. These are effective volumes and turnover times, without local measurements of aquifer geometry.

## Sediment

Use the [unchanged three-term absolute log error](../calibration/plan.md). Give equal weight to the mean error over the 36 event masses, error in their aggregate mass and error in all other days together. Start with the previous uniform channel settings, compare stress, erodibility and settling response on the frozen water record, then refine around useful results. Keep the hill sources fixed and check class, bed, network and water budgets. Inspect the two 1986 floods separately and retain the ordinary-day and full-load errors, including unsuccessful trials. No extrapolation to an untested optimum or adoption.

## Refinement decisions

The first water maximum was 100 mm, 30 days, full local return. Test 75 and 125 mm at 30 days and 15 and 45 days at 100 mm, plus 75 mm at 45 days. At 100 mm and 30 days test 98% and 95% return. With the full-return water volume already close, these fractions allow small losses and bracket the total-volume target. Check 60 mm at 60 days near the strongest matched low weeks. Hold the choice on daily fit.

The 23 audited water histories select 100 mm, 30 days and full return. Freeze this deck in [selected.txt](results/selected.txt). Screen twelve channel alternatives against its original R3 result. Use the historical K ×1–2, critical stress 10–65 Pa, effective settling area factor 0.03–1, suppression exponent 0–8 and onset at the critical stress or at 19 Pa. These span previous diagnostic conditions. Use identical settings across the network. The [exact vectors](sediment.py) give K multiplier, critical stress in Pa, settling factor, onset stress in Pa and exponent in that order.

The first twelve sediment alternatives put C35mixed first (1.2473) and K2settle close behind (1.2502). The former moved 3,933 t during storms and 5,060 t between them. Refine at critical stresses 25 and 42 Pa, factors 0.05 and 0.20, exponent 2, delayed onset at 50 Pa and K ×1.5, each relative to C35mixed. Check 0.06 between the two constant-area alternatives 0.03 and 0.10 at 19 Pa. Keep K within the initial 1–2 range. Stop after the eight contrasts to assess the change in source, inventory and delivery. Preserve every result.
