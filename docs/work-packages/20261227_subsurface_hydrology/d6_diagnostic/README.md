# D6 · Why the field profiles still disagree

27 December 2026 UTC · [Interactive diagnostics](../d6/lateral-flow.html#diagnostics) · [Previous comparison](../d6_coupled/README.md) · [Campaign](../package.md#current-handoff)

[Later boundary experiments and producer repair](../d6_boundary/README.md) address the decisions below. The original results remain tied to their archived builds.

## Decisions for review

| Decision | Recommendation | Evidence that matters |
| --- | --- | --- |
| Keep integrated discharge reconstruction at 1 m and 8/h? | Yes for annual development comparisons. Retain the local analytical fallback and the finer reference. Keep D6 open. | The storm’s largest peak occurs on January 2. A 20.5% difference on January 1 describes the first pulse. The weekly volume and groundwater split remain sensitive. |
| Change infiltration, the storm clock or soil conductivity? | Hold physics and calibration. Check moving saturation and reinfiltration near the toe first. | Matching opening soil liquid leaves most of the January 1 volume difference. Doubling surface resolution barely changes that difference. |
| Trust the groundwater partition on very short profiles? | Require a matched refinement check when that partition matters. Test the divide boundary on a prescribed-input column sequence before considering a general grid change. | Coarse-grid basal drainage exceeds fine-grid drainage in every evaluation year on both Cedar hills. At the last refinement about 78% of the difference comes from the first physical band. |
| Loosen the hourly HBP reader? | Keep it strict. In a separate producer change, quantify the mass split rounding budget and derive the duplicate hourly mass from interval classes when justified. Review the Wave-1 arithmetic check independently. | A single reconstructed summary passes the original reader. Both a zeroed value and a deliberate one-increment error still fail. |

No production or native code was changed. The test hills were selected for known sensitivities. No claim about observed skill, disturbance effects, sediment performance or a universal spacing follows. The operator waived D7 and D8. Paired standard support, equivalent regrouping and long-profile costs remain open.

## Blackwood 101 · two pulses, different causes

The [storm hydrographs](hydrograph.csv) are hourly hillslope surface depths. A peak is the largest hourly depth divided by one hour. On the original 52 surface strips, the 1 m grid gives 13.068 mm on January 1 against 14.794 mm at half spacing. The first peak is 2.375 versus 2.989 mm/h in hour 10. The larger peak comes in hour 5 on January 2 at 3.665 versus 3.620 mm/h. Across January 1–7 the coarser grid gives 42.069 versus 44.494 mm, **5.45% less volume** despite the slightly higher storm maximum.

### Exchange opening liquid before January 1

Both grid histories start in 1980. At midnight after December 31, 1996 the 26 coarse and 52 fine columns had identical material and depth limits and zero soil ice. Replace the six liquid depths in each coarse column by the mean of its two children, or duplicate the parent onto both children. These are equal-area projections within each pair. A separate trial sets the children to their pair mean while preserving every parent total. Leave snow, thermal history, interception, groundwater, surface storage and routing history intact. The scratch driver verifies each prior value exactly, adjusts the stored volume before opening the daily ledger and logs the external stock exchange. The two self-exchanges reproduce every daily quantity exactly.

[Opening and event records](event.csv) distinguish liquid above the wilting reserve from WAT full soil water. The latter includes 58.170 mm of reserve here. The fine profile begins 0.913 mm drier overall but has 0.797 mm **more** liquid between 200 and 400 mm. Its upper 200 mm differs by only 0.000064 mm and its deeper layers have 1.710 mm less. A whole-profile average hides the reversal.

| Opening treatment | 1 m Jan 1 peak | Half Jan 1 peak | 1 m Jan 2 peak | Half Jan 2 peak |
| --- | ---: | ---: | ---: | ---: |
| Original | 2.375 | 2.989 | 3.665 | 3.620 |
| Exchange all liquid | 2.712 | 2.531 | 3.483 | 3.783 |
| Exchange 0–200 mm | 2.375 | 2.989 | 3.665 | 3.620 |
| Exchange 200–400 mm | 2.712 | 2.531 | 3.666 | 3.620 |
| Exchange below 400 mm | 2.375 | 2.989 | 3.483 | 3.783 |

All peaks are mm/h. The first pulse responds to the 200–400 mm layer. Exchanging deeper storage almost reproduces the full intervention for the second peak. These are conditional sensitivity tests. The wetting history that produced these contrasts remains a separate question.

[Attribution](effects.csv) compares two opening profiles on two grids. Average the effect of changing opening liquid across both grids. Average the effect of changing grid across both matched openings. This shares the interaction equally between those two terms. Restore the fine profile’s within-pair variation as the last term. The contributions sum to the observed fine-minus-coarse difference by construction. Grid includes all other unswapped state and feedback.

| Fine minus coarse | Opening liquid | Grid and other state | Within-pair detail | Total |
| --- | ---: | ---: | ---: | ---: |
| Jan 1 surface (mm) | +0.476 | +1.262 | −0.012 | +1.726 |
| Jan 1 peak (mm/h) | +0.402 | +0.220 | −0.009 | +0.613 |
| Week surface (mm) | −0.760 | +3.195 | −0.010 | +2.425 |
| Week peak (mm/h) | −0.170 | +0.131 | −0.006 | −0.045 |

In the original histories the fine grid admits 0.663 mm less local surface intake and returns 1.123 mm more soil water. [Positions 23 and 24](position.csv) account for 1.060 mm of extra return, about 94% of the net difference. Parent positions 1–22 generate none. The [hourly ledger](hours.csv) shows the first substantial intake difference in hour 9, before the hour 10 peak. With coarse opening liquid on both grids, the fine grid still returns 1.150 mm more. Gross return may infiltrate again downstream. It cannot be added directly to surface export. Trace those two bands, the adjoining receivers, surface transit and ponding together in the next process check.

### Refine the same 25.9 m hill at fixed surface resolution

The [three additional histories](spacing.csv) each use 104 surface strips, 8 soil intervals/hour and identical terrain knots. Soil spacings are actual metres. The 26 and 52 column daily depths differ from their 52-strip counterparts by less than 0.0004 mm on January 1.

| Soil spacing | Jan 1 surface (mm) | Jan 1 peak (mm/h) | Week surface (mm) | Week peak (mm/h) |
| --- | ---: | ---: | ---: | ---: |
| 0.996 | 13.069 | 2.377 | 42.070 | 3.665 |
| 0.498 | 14.794 | 2.990 | 44.494 | 3.621 |
| 0.249 | 15.586 | 3.223 | 45.682 | 3.526 |

The weekly volume increments contract from 2.425 to 1.187 mm. The weekly peak differences grow from 0.045 to 0.095 mm/h. Peak hour stays fixed. The small peak difference in the original pair partly reflects cancellation. Treat the finest run as a reference approximation.

## Cedar · where the groundwater increment originates

Use the same soil, slope and forcing records over 1980–2003. Compare 1982–2002. The two hills are only 5 and 5.5 m long. Sum each native column’s basal flux within [five or six fixed bands](cedar_bands.csv) before comparing spacings. Each band corresponds to one original mapped cell, approximately 1 m. Yearly profile means independently reproduce the daily WAT basal totals. Basal leakage feeds groundwater. Only subsequent groundwater discharge belongs in delivery.

| Hill | Soil refinement targets (m) | Basal | Lateral | Groundwater | Total delivery | Divide band share of basal gap |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 381 | 1 → 0.5 | +29.74 | −30.80 | +29.79 | −1.01 | 57% |
| 381 | 0.5 → 0.25 | +19.71 | −20.21 | +19.74 | −0.47 | 68% |
| 381 | 0.25 → 0.125 | +12.14 | −11.68 | +12.14 | −0.31 | 78% |
| 681 | 1 → 0.5 | +5.34 | −7.34 | +5.35 | −1.99 | 35% |
| 681 | 0.5 → 0.25 | +3.17 | −4.70 | +3.17 | −1.53 | 55% |
| 681 | 0.25 → 0.125 | +2.08 | −3.24 | +2.08 | −1.15 | 77% |

[Differences](cedar_changes.csv) are coarse minus fine in mm/year at 16/h. The final pair uses 40 or 48 surface strips instead of 20 or 24. Repeating the quarter grid with doubled strips preserved the reported annual basal and delivery totals at table precision. The [annual record](cedar_years.csv) shows the direction persists in all 21 years, including the earlier equality controls at 8/h. Relative to eighth spacing, 1 m gives about 8.6% and 19.9% more basal drainage on 381 and 681. Similar net delivery masks that shift.

All fixed bands have more mean basal drainage on the coarse grid. The divide has no incoming lateral supply. A shorter first cell can drain laterally faster per unit area and the stencil lacks an upstream neighbor. The crest concentration is consistent with a steep wetness gradient and the boundary calculation. This experiment cannot separate the two. Test a leaky uniform plane with a known zero-inflow solution and with a supplied upstream continuation before designing an edge correction. Do not infer a missing physical pathway from the spacing response.

At eighth spacing Cedar 381 exports surface water on nine days with a maximum of 3.756 mm on December 17, 1999. Cedar 681 has none. The annual liquid input differences are tiny. The maximum daily liquid input difference at the final refinement on 381 is 0.351 mm, so the new runoff days also warrant a forcing and snow timing check.

## Blackwood 61 · two independent precision decisions

1. **Wave-1 producer balance.** The [two bounded replays](../d6_coupled/guard.csv) recorded 355 and 299 calls beyond the original relative-only test. [Rechecking the logged pairs](wave.csv) gives maxima of 93 and 92 smallest binary64 units. The earlier trial’s width-scaled bound is 41,206 units. It covers the cases conservatively. The probes pass at one unit below and at that bound and fail one above, and reject an ordinary-scale mismatch. Review the kg/m to kg operations and retain the relative guard at ordinary magnitudes. Do not tune the bound to the observed maximum.
2. **HBP summary.** Of 6,432 equality and 6,576 discharge event hours, one disagreed beyond reader tolerance, the [second hour of December 21, 1981](precision.csv). The 30 stored nonnegative sediment entries in six ten-minute intervals sum exactly on the subnormal lattice. The independent hourly total exceeds that sum by 81 smallest binary64 units, about 4.0 × 10⁻³²² kg. The water carrier was 73.796 m³. Replacing that duplicate mass alone and rebuilding checksums in scratch passed the original reader. All 731 daily water totals agreed with the pass records. Zero and a one-unit perturbation each failed with HbpE015.

Interval allocation multiplies each class mass by individual water shares. Independent rounding during the split can survive when the relative tolerance underflows. The final record cannot prove which upstream operation lost each unit. For a production fix retain an independent balance check before deriving summaries and test the packet count, class totals, concentration consistency and malformed records. Do not normalize arbitrary mismatches away. Neither experiment validates sediment yield or modifies the historical records.

## Reproduction and checks

Use repository Python, the [archived D6 binary and decks](../d6_coupled/README.md) recorded at a9b1dcc5 and the unchanged D5 hourly reader. [Replay](replay.py) verifies the experimental executable digest. Preserve upper-only thaw, distributed hydrology, partial soils, Cedar Kcb 0.80, Blackwood Kcb 0.95 and S12 precipitation ×1.20. The D6 solver uses 0a429a26 face logic in the 22a06dae scratch tree. No calibration was attempted.

The [13 storm histories](runs.csv), [three spacing histories](fine_runs.csv) and [four Cedar histories](cedar_runs.csv) passed all five daily ledgers. The largest daily residual was below 8.90 × 10⁻¹² m³ and the largest absolute accumulated drift below 2.23 × 10⁻¹⁰ m³. [January 1 native layer checks](balance.csv) covered 74,880 layer-hours with maximum liquid residual 1.67 × 10⁻¹⁶ m and link mismatch 2.85 × 10⁻¹⁴ m³ or less. [Cell traces](cells.csv) pair each parent with its children. Both shortened Blackwood controls reproduced all daily fields of the original 46-year runs through December 29, 1997. Only the final two December dates differed. All reported January windows precede those differences.

Run from the repository root. Use a fresh scratch directory for simulations. To reduce the saved trials, set w to `/workdir/scratch/forest-d6-diagnostic.iQ0mPSZC`, omit replay.py and exchange.py and append `analyze` to spacing.py. The standalone report rebuild uses only the checked-in tables.

```sh
p=docs/work-packages/20261227_subsurface_hydrology
q=$p/d6_diagnostic
py=.venv/bin/python
w=$(mktemp -d /workdir/scratch/forest-d6-diagnostic.XXXXXXXX)
"$py" -B "$q/replay.py" "$w"
"$py" -B "$q/exchange.py" "$w"
"$py" -B "$q/spacing.py" "$w"
"$py" -B "$q/storm.py" "$w"
"$py" -B "$q/partition.py" "$w"
"$py" -B "$q/cedar.py" "$w"
"$py" -B "$q/precision.py" "$w"
"$py" -B "$p/d6/report.py"
```
