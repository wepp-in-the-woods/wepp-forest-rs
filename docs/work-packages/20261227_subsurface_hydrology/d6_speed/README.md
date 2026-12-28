# D6 · Recovering watershed runtime on the original hillslopes

28 December 2026 UTC · [Campaign handoff](../package.md#current-handoff) · [Decision rule](decision.md) · [Methods and builds](methods.md) · [D6 investigation](../d6/lateral-flow.html)

**Keep the compact D6 driver as the performance baseline.** It cut summed elapsed time by 12.4% and maximum process memory by 60.1% while reproducing every checked result on the 75 original hills. The resumable scheduler also beat the original total, but cost 91 seconds more than compact D6 and ran slower than the original on 38 hills. Keep the scheduler available for timing research. The 1 m calculation remains a research reference.

**The outstanding choice is how much of a hillslope one soil column can represent.** On Blackwood 101 that choice moved the January flood peak from 16.76 to 2.47 mm/h. The two grids also changed the surface discretization. Neither has been validated against a measured hillslope hydrograph.

## What restored speed

Blackwood 581 has five source overland flow elements (OFEs) over 298.2 m. Retaining them gives 150 surface strips at a 2 m target. The [U5 study](../u5/README.md#long-profile-cost) turned the same hill into 300 coupled domains and 600 strips. Each extra boundary introduced a stream of timed arrivals that downstream hydraulics and sediment had to process.

In 1980 the unmodified U4 scheduler on the original geometry took 1.46 s in both [pilots](pilots.csv), with 601,564 hydraulic advances and 35.5 MiB peak memory. The earlier refined pilot took 362.65 s, with 483,614,513 advances and 7.64 GiB. This comparison includes a different face treatment and separate timing sessions. It identifies where the work accumulated. The matched experiment below holds geometry and drainage fixed.

For the additional savings on source OFEs, retain just the accepted start, end, duration and outlet depth for each multi-OFE hydraulic step consumed by distributed sediment. Keep full strip records where peak reporting needs them. Cache the constant used in the series expansion. Leave all water calculations and timestamps intact. Reusing a neighboring strip solution after checking its inputs cost more on wet Cedar 741 in both trials, so we dropped that change.

## Matched full histories

The three experimental builds use the archived D6 competing drainage calculation, eight soil intervals per hour, hourly coupling, original winter timing and the same surface-only thaw. Each source OFE keeps its own management. We used the [fixed calibration](../controls.md#development-panel) from January 1980 through 2003 at Cedar and through 2025 at Blackwood. The [methods](methods.md) identify the scratch revisions, excluded pilot and executable hashes.

| Distributed workload | Original D6 | Compact D6 | Compact with U4 scheduler |
| --- | ---: | ---: | ---: |
| 75 hills, summed elapsed s | 2,139.37 | 1,874.76 | 1,965.82 |
| Summed CPU s | 2,131.47 | 1,867.72 | 1,956.92 |
| Highest process RSS, MiB | 237.2 | 94.6 | 95.1 |
| 42 single-OFE hills, summed elapsed s | 291.01 | 275.66 | 292.83 |
| 33 multi-OFE hills, summed elapsed s | 1,848.36 | 1,599.10 | 1,672.99 |
| Cedar 741, elapsed s | 268.94 | 185.57 | 189.21 |
| Blackwood 581, median elapsed s | 63.78 | 59.49 | 62.14 |
| Blackwood 41, median elapsed s | 80.82 | 75.93 | 81.05 |

[Summary](summary.csv) · [Individual runs](histories.csv) · [Eight repeated hills](repeats.csv)

Each elapsed time covers an entire single-worker executable under concurrent load. Panel sums measure aggregate work. Parallel watershed elapsed time also depends on scheduling and channel routing. The two medians include two additional runs apiece. Compact D6 finished sooner on 72 of 75 initial comparisons. The three slower runs differed by at most 0.03 s. All eight repeated hills favored compact D6 on the median. The smallest difference was 0.03 s on Blackwood 441, too close to claim a gain there.

All three arms reproduced the archived distributed candidate byte for byte across 825 files per arm, including sediment outputs. All five water ledgers matched over 906,566 hillslope days per arm. The largest absolute daily hillslope residual was 2.93 × 10⁻¹⁰ m³ and the largest absolute cumulative drift was 4.25 × 10⁻⁸ m³. We verified the archived standard pairs by checksum. We did not retime standard or independently validate sediment physics.

## What the speed comparison leaves open

### Soil and surface geometry

The [five paired profiles](contrasts.csv) each start with one OFE. Compare the source grid with 1 m soil and 0.5 m surface targets under the same coefficient-equality rule. These are changes in **both** computational grids. Annual means cover 1982–2002 at Cedar and 1982–2025 at Blackwood.

| Hillslope and quantity | Source | Refined |
| --- | ---: | ---: |
| Blackwood 101 annual ET, mm | 586.21 | 513.84 |
| Blackwood 101 opening soil stock, January 1, 1997, mm | 491.81 | 385.35 |
| Blackwood 101 surface export that day, mm | 32.73 | 13.24 |
| Blackwood 101 peak that day, mm/h | 16.76 | 2.47 |
| Blackwood 561 annual surface export, mm | 26.88 | 151.51 |
| Blackwood 561 annual lateral export, mm | 1,716.84 | 1,599.34 |
| Blackwood 561 annual total delivery, mm | 1,743.71 | 1,750.86 |
| Cedar 381 July–September ET, mm | 180.96 | 165.24 |
| Cedar 381 annual groundwater delivery, mm | 872.42 | 787.06 |

Blackwood 101 received 221.783 mm of rain and melt on [January 1](floods.csv) on both grids to the precision shown. It entered the day with a 106.45 mm storage difference. On Blackwood 561, surface and lateral changes largely cancel in total delivery. Annual delivery alone would miss an important change in erosion forcing.

### Hydraulic reconstruction

The original integrated correction needs three neighboring columns with matching geometry and rate coefficients. Only 22 of 75 source hills have three or more columns. In the [opening probe](opening.csv), zero of 1,179 layer positions across 178 columns qualified. The largest lateral rate times interval was 0.01295, well below 0.5. Geometry and coefficient matching prevented the correction at opening. We did not count its activation through every subsequent hour.

A [separate paired test](faces.csv) on those 22 hills changed only the [local discharge reconstruction](../d6_coupled/README.md) in the compact U4 build. All 22 histories changed. The largest absolute mean annual delivery change was +7.04 mm on Blackwood 361, with ET down 6.97 mm. The largest hourly peak change occurred on Blackwood 141 on December 21, 2025, from 37.46 to 34.53 mm/h. The largest daily surface change occurred during spin-up on Blackwood 581 on December 19, 1981, from 42.41 to 36.65 mm. Water checks passed. This experiment gives no independent basis for choosing the more accurate face treatment.

## Recommendation for review

The [subsequent comparison](../d6_volumes/README.md) tested the recommendation below. Even two volumes exceeded the budget. Retain the original geometry and report its limitations.

Keep the source surface and sediment domains. Test whether a small number of internal soil volumes can recover the consequential storage and flood behavior on Blackwood 101 and the flow partition on 561. Use Cedar 381 for seasonal ET and Blackwood 581 for cost. Hold surface spacing fixed while varying soil spacing. Keep the same drainage rule in each pair, then assess the face treatment separately. Use representative management where a volume overlaps mapped units. Require the [original D6 time and memory budget](../controls.md#d6-performance-requirement) before expanding the comparison.

Keep U6–U8 and production adoption on hold. This study establishes an efficient experimental driver. The scientific consequences of coarse storage still need a decision.
