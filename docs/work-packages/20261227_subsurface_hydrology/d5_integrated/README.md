# D5 integrated lateral transport

27 December 2026 UTC · [Package](../package.md) · [Plan](plan.md) · [Derivation](derivation.md) · [Methods and records](methods.md)

**Keep the integrated correction for numerical evaluation and retain the D4 cascade as the fallback. Hold D6–D8.** The correction passed the recharge and competition tests and reduced the sensitivity of December lateral export to soil spacing. The most informative result came from restricting where the correction was applied. Almost all the improvement survived when reconstruction was confined to stencils already above field capacity. The largest contribution came from the deeper layers that regulate downward drainage.

Timing, internal redistribution and January return remain sensitive. These tests use a prescribed input derived from the 1 m Blackwood history on the 80 m plane. They cannot establish coupled flood export or preservation of Cedar’s response. No full histories were run in this study.

![December lateral export, January soil return, selective reconstruction and pulse timing](comparison.png)

## What changed

The [previous reconstructions](../d5_spatial/numerics.md) could suppress flow from water arriving later in an interval. Here the three signed opening stocks see identical local recharge in three hypothetical D4 integrations. Each pays its own deficit before it can drain. Limit the spatial slope of the **integrated lateral depths**, then solve the competing vertical and lateral losses together with the adjusted face rate. Only this accepted pair debits the cell. The receiving volume is identical to the donor debit. The [kernel](integral.rs) keeps the existing conductivity ceilings and throughflow allowance.

| Inexpensive check | Cascade | Integrated trial |
| --- | ---: | ---: |
| Original recharge and dry ramps | 0/72 failed | 0/72 failed |
| Rising and falling ramps with six vertical laws | 0/2,520 failed | 0/2,520 failed after bounding |
| Pulse centroid at 0.5 m, 8/h | 80.500 h | 80.684 h |
| Pulse variance at 0.5 m, 8/h | 40.500 h² | 6.226 h² |
| Pulse fraction exported before 80 h | 0.479 | 0.406 |
| Smooth translation L1 error at 0.5 m, 120/h | 4.157 | 0.231 |
| Sharp front L1 error at 0.5 m, 120/h | 2.990 | 0.873 |

The initial integrated ratio failed 12 stiff cases. Rapid vertical drainage could leave less contrast between neighboring stocks than the lateral correction consumed. A bound derived from the maximum analytical decay rate eliminated these inversions. It introduces no fitted parameter. [Failure rows](failures.csv) · [Original ramps](activation.csv) · [Competition tests](competition.csv) · [Spatial and clock sweep](transport.csv)

The exact pulse centroid is 80.5 h and variance 1/12 h². The trial loses less shape but still spreads the pulse substantially. At 0.5 m the centroid shifts by −0.261 h between 8 and 120 intervals/h. At 120/h, 2, 1, 0.5, 0.25 and 0.125 m yield 80.194, 80.329, 80.423, 80.484 and 80.520 h. That trend supports refinement. Eight intervals/h fails the 0.1 h timing screen at 0.5 m. The cascade remains preferable for this centroid alone.

## Matched Blackwood replay

Use December 16, 1996 opening liquid and prescribed intake, thermal changes, evaporation and potential demand from the same 1 m history. Evaluate root uptake on the evolving local stocks. All runs below have eight soil intervals per hour. Values are mm over the plane. The January 1 column is excess soil water returned under prescribed intake. It is not a prediction of surface export.

| Soil spacing | Dec 16–31 lateral, cascade | Dec 16–31 lateral, integrated | Integrated Dec 31 liquid | Integrated January 1 return |
| ---: | ---: | ---: | ---: | ---: |
| 2 m | 110.6334 | 112.2771 | 393.4190 | 0.7557 |
| 1 m | 111.4816 | 112.3589 | 393.3386 | 1.2256 |
| 0.5 m | 111.9157 | 112.3501 | 393.3494 | 1.3345 |
| 0.25 m | 112.1401 | 112.3490 | 393.3517 | 1.3422 |
| 0.125 m | 112.2532 | 112.3511 | 393.3506 | 1.3423 |

[All matched runs](matched.csv). These are grid differences, with no independent truth for the plane. In particular the last December lateral increment grows in magnitude from 0.0011 to 0.0021 mm at 8/h. At 120/h it contracts from 0.0022 to 0.0003 mm. The result also depends on the matching date. Matching on December 1 gives a 1 to 0.5 m lateral change of +0.0553 mm for the integrated method versus +0.8841 for the cascade. Starting December 29 gives +0.00005 versus +0.0669 mm through month end.

| December 16–31 isolation | Cascade change | Integrated change |
| --- | ---: | ---: |
| Lateral recession alone | +0.000008 | <0.000001 |
| Prescribed intake, vertical off | +0.00304 | +0.00025 |
| Restore vertical competition | +0.43740 | +0.00154 |
| Add prescribed ET and root draws | +0.43416 | −0.00881 |
| Recompute root uptake at fixed potential | +0.43416 | −0.00881 |

The 1 to 0.5 m total hides some compensating changes. Downward flow across 400 mm changes by −0.530 mm in the cascade and −0.114 mm in the integrated trial. The latter still exceeds 0.1 mm. Net lateral export from the 20–40 m band changes by −0.129 mm as a contribution to the full plane. On January 1 the integrated return changes by +0.109 mm. That difference persists at 120/h (+0.121 mm). The prescribed 128.147 mm storm intake cannot respond to the changed soil state. No inference about the sign of a coupled runoff change follows.

## Which faces matter?

Run the same December 16 replay with the integrated correction restricted to selected cells. Each row is an independent intervention. The terms interact, so adding rows would double count. [Selective runs](partition.csv) · [Activity by layer](counts.csv)

| Faces permitted to change | December lateral at 1 m | At 0.5 m | Change, mm |
| --- | ---: | ---: | ---: |
| None | 111.48156 | 111.91572 | +0.43416 |
| Donor activates during this interval | 111.48156 | 111.91572 | +0.43416 |
| All except activating donors | 112.35893 | 112.35012 | −0.00881 |
| All three openings above threshold | 112.35946 | 112.35012 | −0.00935 |
| Top 200 mm only | 111.53163 | 111.94057 | +0.40894 |
| 200–400 mm only | 111.57346 | 111.96064 | +0.38718 |
| Below 400 mm only | 112.23428 | 112.29752 | +0.06324 |
| All layers | 112.35893 | 112.35012 | −0.00881 |

Exact activation is essential for admissibility. The evidence points to spatial transport through already mobile water and the resulting receiver space as the larger influence on **this** December sensitivity. Deep-only reconstruction brings the 1 m flux across 400 mm from 95.905 to 94.915 mm, close to 94.912 mm with all layers corrected. This is consistent with the [earlier depth substitutions](../d5_spatial/README.md).

## Decision for review

At 0.5 m and eight intervals/h the matched December 16–January 1 kernel took 0.54 s versus 0.32 s for the cascade. At 120/h it took 7.80 versus 4.42 s. Neither includes the cost of rescheduling a coupled driver to obtain synchronized opening stocks. The measured convergence improvement justifies keeping the numerical candidate. The clock dependence and remaining component differences do not justify selecting a grid, replacing the fallback, or reopening D6.

The operator decision is whether to pursue a synchronized D5 integration. If authorized later, resolve how to carry within-interval arrivals and compare the cost of the finer clock against the cascade before any full matrix. Both coupled planes, equivalent management groupings and crossed opening histories would still require qualification. No physical model or production setting changed.
