# How sensitive is hourly percolation to the 95% switch?

27 December 2026 UTC · [Campaign](../package.md) · [D2 contact tests](../d2/README.md) · [D5 consequence study](../d5_sensitivity/README.md)

**The switch can amplify a change in timestep.** On the six actual hills, the smallest representable change to its comparisons left all checked outputs unchanged. Removing both switches changed mean annual delivery little, but sometimes changed which pathway carried the water. On the Blackwood test plane, removing both switches left nearly all the January flood sensitivity to soil spacing intact.

The operator judged the previously measured [D5 resolution uncertainty](../d5_sensitivity/README.md) acceptable relative to material uncertainty. These runs measure numerical sensitivity and dependence on the inherited rule. They supply no estimate of field uncertainty, sediment consequences or outlet skill. The integrated D4 candidate has a different constitutive law. This study leaves that candidate and the parallel thaw investigation alone.

## Two comparisons in the current Rust routine

The [hourly calculation](../../../../src/continuous/soil.rs#L655) uses the donor ratio (liquid above wilting point + ice) / U, where U is the layer's water limit above the reserve. Below 95% it applies the conductivity multiplier max(0.002, ratio raised to the layer exponent). Either the donor **or the already processed receiver** at 95% can force the multiplier to one. Available water still limits transfer. The hourly basal calculation retains its own conductivity and daily cap. The separate [lateral support test](../../../../src/continuous/soil.rs#L812) examines liquid below at 100%.

The field comparison used the original Rust executable from [D1](../d1/README.md) at `6a39076a` and five scratch builds with only the two comparisons changed. Each ran the same six D2 field hills in distributed and standard modes. The D1 executable uses its ordinary soil transformations and transfer order. The archived directory name `room` refers to the source of the input decks. Only the experimental plane builds below implement Room.

**Roundoff.** In the low and high builds move the donor ratio cutoff and the receiver depth cutoff one representable value down or up in their actual arithmetic. The receiver perturbation applies after multiplication by U. All 24 perturbed histories reproduced their corresponding 12 controls byte for byte in HBP, PASS and WAT. Distributed uses binary64 for these tests and standard uses binary32. This tests immediate rounding of the comparisons. It does not bound the effect of an upstream change in storage that crosses the switch. In the [pinned native two-layer test](../d2/native.csv), one representable increase in the receiver from just below to at 95% increases transfer from 0.00225 to 0.036 mm with the same donor.

**Rule dependence.** Keep just the named switch in `donor` and `receiver`. In `power`, use the power law through saturation, bounded at one, with neither 95% override. Compare each with `stock`, which has both. The following absolute changes use power minus stock in mm/year, with one vote per hill-year. Removing a switch changes the law. These differences measure sensitivity to the law. They cannot bound numerical error.

| Distributed quantity | Blackwood mean absolute | Blackwood largest | Cedar mean absolute | Cedar largest |
|---|---:|---:|---:|---:|
| Surface | 0.0755 | 4.9183 | 0.0025 | 0.1262 |
| Lateral | 0.1016 | 4.8018 | 0.0081 | 0.1935 |
| Groundwater delivery | 0.0015 | 0.0235 | 0 | 0 |
| Total delivery | 0.0586 | 0.4450 | 0.0059 | 0.1935 |
| ET | 0.0329 | 0.3164 | 0 | 0 |

[Summary and percentiles](hills-summary.csv) · [Annual budgets](hills-years.csv) · [Daily extremes](hills-extremes.csv) · [Events](hills-events.csv) · [Hashes and audits](hills-manifest.csv)

Blackwood hills 421, 501 and 581 contribute 132 hill-years. Cedar 341, 421 and 601 contribute 63. Only one of the 195 distributed hill-years changes surface export by more than 1 mm, Blackwood 581 in 1990. Removing both switches raises surface export from 28.885 to 33.803 mm, lowers lateral export by 4.802 mm and raises total delivery by only 0.117 mm. Removing just the receiver switch adds 3.600 mm of surface flow. Removing just the donor switch adds 1.204 mm. These interventions interact. Standard shows the same largest case with a 9.656 mm surface change and 0.117 mm delivery change.

On April 14, 1990 the distributed stock calculation exports no surface water on that hill. Removing only the receiver switch gives 3.580 mm and removing both gives 3.694 mm. April 13 lateral export already differs by 2.478 mm between stock and power. The two runs already close April 13 with different soil ice (0 and 0.295 mm area-weighted in WAT). These are uninterrupted histories with live snow and frost feedback. The comparison includes inherited differences, and cannot assign all the April 14 response to that day's percolation. The four switch combinations give the same 295.640 mm surface export to three decimals on January 1, 1997 on hill 581. For the three originally selected event windows on the six field hills, removing both switches changes distributed total delivery by at most 0.00126 mm. The April 1990 case surfaced in the full-history check.

## Timestep and soil spacing

The [Cedar October 26–27, 1994 prescribed-intake sweep](../../20261226_hourly_snowpack/surface/switch.csv) holds opening stocks and hourly intake fixed on 2 m columns. With both switches the terminal lateral export falls from 6.472560 to 6.044298 mm when the update interval halves from 60 to 30 seconds, a 6.62% drop. With the donor switch alone it rises by 0.002094 mm. With neither it rises by 0.002036 mm. With the receiver switch alone it falls by 0.003501 mm. The abrupt drop at this refinement requires the combination of both switches. The [7.5 second result](../../20261226_hourly_snowpack/surface/switch.csv) with both switches is 6.045662 mm. This is a local clock comparison under prescribed inputs, separate from the full histories.

For an annual spatial check use the older [Room solver](../../20261226_hourly_snowpack/drainage/methods.md) built from Rust `69ba651b` with the D2 patches. It couples both demands, limits vertical transfer by receiving space and routes lateral water by depth. Compare 4, 2 and 1 m columns on the same 80 m planes with 80 physical surface strips. Keep inputs, hourly updates and each geometry common to the four rules. The 1 m soil control already has one surface strip per column with a nominal 2 m target. The [surface study](../../20261226_hourly_snowpack/surface/README.md) verified identical output bytes for that case with a 1 m target.

For each rule take the coarse value minus the fine value. Subtract the power increment from the stock increment to measure how much the switches change the signed spacing effect. Annual averages can hide opposite signs, so the tables include absolute differences and worst years. These older grids and processes differ from the synchronized D5 study. Avoid comparing them as a controlled estimate of D4 improvement.

Mean absolute annual differences for 2 m versus 1 m, in mm/year. The last column takes the absolute value **after** subtracting the two signed grid effects in each year, then averages across years.

| Plane and quantity | Both switches | Power | Change in grid effect |
|---|---:|---:|---:|
| Blackwood delivery | 3.3380 | 3.3496 | 0.0173 |
| Blackwood surface | 0.1173 | 0.1167 | 0.0006 |
| Blackwood lateral | 3.3448 | 3.3581 | 0.0180 |
| Blackwood ET | 3.2571 | 3.2712 | 0.0145 |
| Cedar delivery | 1.7457 | 1.7396 | 0.0740 |
| Cedar surface | 2.2120 | 2.2976 | 0.1893 |
| Cedar lateral | 3.3997 | 3.4269 | 0.1805 |
| Cedar ET | 1.1875 | 1.1890 | 0.0131 |

With both switches the coarser plane delivers 3.210 mm/year less at Blackwood and 1.112 mm/year less at Cedar on average. Removing both leaves those signed differences at −3.223 and −1.112 mm/year. The largest annual changes in the delivery grid effect are 0.097 mm at Blackwood and 0.165 mm at Cedar. At 4 m versus 2 m the mean absolute changes in the delivery grid effect are 0.017 and 0.090 mm/year respectively.

For Blackwood on January 1, 1997, the 2 m minus 1 m surface export difference is +2.719 mm with both switches and +2.714 mm with neither. At Cedar on November 25, 1999 it is −0.041 and −0.061 mm respectively. Removing the 95% switches alone would leave the main spatial discrepancy in the Blackwood flood unresolved.

[Grid increments and interactions](planes-summary.csv) · [Annual budgets](planes-years.csv) · [Events](planes-events.csv) · [Daily extremes at each grid](planes-extremes.csv) · [Hashes and audits](planes-manifest.csv)

## Offline replay

Start in the repository root with [project Python](../../../python.md) and the D1 and D2 archives. Run `bash docs/work-packages/20261227_subsurface_hydrology/d5_rule95/repeat.sh` manually. The [recipe](repeat.sh) creates fresh scratch. The original output root was `/workdir/scratch/forest-rule95.H0k0SO`. The archived source and compiled dependencies are under `/workdir/scratch/forest-subsurface.pMVG3G/stock`. Keep the original toolchain and the [D1 input hashes](../d1/README.md). The [executable hashes](binaries.sha256) describe the original field builds. Build paths can change binary hashes.

- [Actual hills](run.py) use the same D1 invocation as the reference hill 421 in each basin and mode. All four unmodified hill 421 replays match the archived HBP, WAT and PASS bytes. Each changed binary is built privately. The 72 histories use one model worker each. Preserve the separate 95% tests in infiltration, initialization and daily drainage.
- [Planes](planes.py) add twelve histories using the three verified [D2 executables](../d2/binaries.sha256) at 4 and 1 m soil. Reuse all six stock histories and the six D2 alternatives at 2 m. Verify the input deck, sidecars, geometry, executable target and archived HBP references. Both experiments start January 1980 and run through December 2003 at Cedar and December 2025 at Blackwood. Use calendar years 1982–2002 and 1982–2025 for annual statistics. Hold Cedar Kcb 0.80, Blackwood Kcb 0.95, the existing S12 Blackwood precipitation adjustment, active frost and the climate and snow decks fixed.
- [Reduction](reduce.py) matches complete daily calendars and OFE areas, checks the five distributed balance audits, and compares terminal hourly surface volumes from [HBP](../d5_sensitivity/hours.rs) with daily PASS at reporting precision. Flux depths are mm over each hill. ET is area-weighted Ep + Er + Es. Delivery sums terminal surface, lateral and groundwater volumes. Peaks are maximum hourly terminal surface rates in mm/h for distributed runs. Daily extremes and full totals include spin-up. Empty dates indicate no change. Unit identifies the field hill or, in plane tables, the column count.
- [Contrasts](contrasts.py) verifies the original input manifest, the cutoff perturbations and the paired annual comparisons. A pooled percentile describes these particular hill-years. The sites share weather and were selected for diagnostic value. No frequency in nature is implied.
