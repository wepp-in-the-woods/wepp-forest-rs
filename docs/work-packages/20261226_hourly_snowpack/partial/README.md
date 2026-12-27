# Where should the soil profile end?

27 December 2026 UTC · [Hourly snowpack](../package.md) · [Study design](plan.md) · [Why 200 mm?](../storage/horizons.md) · [Reproduction](#reproduction)

**Use the retained horizon bottom for the next Forest-RS soil design.** A partial cell preserves the surveyed interval without either bottom adjustment. Keep the internal 200 mm boundary for surface treatments. The added depth has a real hydrologic effect. Taking it out barely changes Cedar’s early autumn flood and increases Blackwood delivery during an already overpredicted flood. Hold production adoption.

The strongest response came from a separate assumption about rock. Treating all fragments as inaccessible to water supplied much more rapid flow during a wet November storm but very little during the October storm. It also cost Cedar about 100 mm of annual ET. We lack profile observations to justify that assumption.

## What changed

The [prior audit](../storage/README.md) isolated the Forest extension. Here each column changes one more thing. All treatments use the same frost-enabled hillslopes. Depths and water stores are area means in mm, distributed hydrology.

| Quantity | Active | Listed | Partial | Water | Pores |
| --- | ---: | ---: | ---: | ---: | ---: |
| Cedar depth | 1,800 | 1,605 | 1,590 | 1,590 | 1,590 |
| Cedar upper storage | 1,155 | 1,029 | 1,019 | 1,019 | 589 |
| Cedar field capacity / wilting point | 265 / 103 | 245 / 97 | 244 / 97 | 212 / 83 | 212 / 83 |
| Blackwood depth | 972 | 790 | 712 | 712 | 712 |
| Blackwood upper storage | 572 | 470 | 424 | 424 | 247 |
| Blackwood field capacity / wilting point | 94 / 46 | 85 / 43 | 82 / 41 | 73 / 37 | 73 / 37 |

- **Active** keeps the producer’s rounded bottom and Forest’s extra 200 mm. **Listed** removes only the Forest extension. Both use archived outputs. The separate N5 **archive** has frost disabled at Blackwood and agrees with active at Cedar.
- **Partial** also removes producer rounding. The [deck builder](panel.py) uses the last retained SSURGO bottom from the [crosswalk](../storage/source.csv). It preserves the existing material selection, the 200 mm break and the 1,800 mm cap. At Waca on Blackwood hill 1 the active 1,200 mm becomes 1,000 mm listed and 970 mm partial. The final 170 mm conducts and stores water. The cap explains the difference between the sampled mean survey bottom of 730 mm and the modeled 712 mm.
- **Water** additionally integrates survey field capacity and wilting point as whole-soil volumetric fractions over each cell. This avoids the [mixed-horizon conversion error](../storage/horizons.md#do-the-survey-water-limits-survive-averaging). For Meiss H3, key 84846484, the survey lacks both values. Use the prepared fallback multiplied by its fine-earth volume fraction before mixing. Check the ordering directly, without the historical 83% adjustment or 1% minimum.
- **Pores** additionally scales the storage ceiling and the trapped-air component of the lateral threshold by Forest’s fine-earth volume fraction (CPM). This tests impermeable fragments. Recompute the percolation exponent. Initialization already multiplies porosity by CPM once, so do not apply it again. All three new histories start with the same area-mean total soil water, 441.48 mm at Cedar and 185.04 mm at Blackwood. Keep texture, infiltration functions and other process equations fixed. This tests a storage assumption. Independent [survey volume and near-saturation estimates](../storage/README.md#pore-volume-and-stored-water) disagree.

[Profile and uptake checks](account.csv) use all sampled OFEs. The archived upper limit uses first-day reported porosity, which can subsequently vary with tillage. The scratch observer reports the fixed water balance limit including the wilting reserve. No run inherits or clips another treatment’s stocks.

## Flood response

[Daily event accounts](events.csv) report **delivery to channels** in mm over the sampled hillslopes. Delivery sums surface, lateral and baseflow. Gauge discharge describes the full routed basin. The [earlier outlet comparison](../recharge/README.md#what-separates-the-basins) provides context. No routing was performed here.

| Day | Active | Listed | Partial | Water | Pores |
| --- | ---: | ---: | ---: | ---: | ---: |
| Cedar 27 Oct 1994 | 1.42 | 1.15 | 1.15 | 1.05 | 2.63 |
| Cedar 25 Nov 1999 | 27.95 | 30.04 | 30.13 | 28.57 | 153.31 |
| Blackwood 1 Jan 1997 | 204.19 | 223.17 | 228.62 | 226.63 | 248.97 |

**Cedar, dry opening.** Removing both adjustments reduced opening soil water from 423.04 to 370.93 mm. The partial profile still accepted 140.20 of 142.28 mm of liquid as net soil gain. Even pores stored 137.92 mm. Truncating the bottom reduces the opening stock as well as the capacity. This storm still needs an explanation for rapid runoff.

**Cedar, wet opening.** Water stored 148.50 mm on 25 November. Pores opened with 569.42 mm against a 588.65 mm limit and gained only 17.21 mm. Surface delivery rose from 23.42 to 134.96 mm and lateral delivery from 3.63 to 16.87 mm. Seven-day delivery rose from 80.67 to 282.13 mm. On [hill 1](returns.csv) the 52.81 mm surface response under pores comprised 51.01 mm of storm runoff and 1.81 mm of soil return. The other four runs had no surface export there.

**Blackwood, rain on snow.** Partial increased 1 January delivery by 24.42 mm over active, including 5.45 mm from removing rounding alone. Surface export rose by 49.22 mm and lateral export fell by 24.79 mm. Hill 1 surface export increased from 43.99 to 90.92 mm, with local return rising from 5.52 to 27.97 mm. The terminal OFE’s storm component can include runon. The earlier distributed N5 outlet already reached 69.23 m³/s versus 56.63 observed. Extra delivery is a regression risk.

Standard hydrology gave active-to-partial daily changes of −0.27, +2.70 and +24.11 mm in the same order. With pores, standard delivered 2.45, 163.25 and 241.15 mm. The paired runs support the direction of the changes.

## Where the water went

[Mean water accounts](windows.csv) use 1995–2002 at Cedar and 1982–2025 at Blackwood. Values are mm per indicated period. Deep drainage supplies groundwater and baseflow leaves it. Counting both as basin losses would double count water.

| Basin and treatment | Annual ET | Deep drainage | Annual delivery | Jul–Sep delivery | Oct–Nov soil gain | Oct–Nov delivery |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Cedar active | 928.8 | 559.0 | 3,008.2 | 268.9 | 455.8 | 286.0 |
| Cedar partial | 923.7 | 550.2 | 3,004.8 | 241.0 | 448.2 | 292.7 |
| Cedar water | 923.6 | 551.2 | 3,006.9 | 242.4 | 451.0 | 289.6 |
| Cedar pores | 825.0 | 478.2 | 3,066.7 | 119.9 | 308.1 | 428.0 |
| Blackwood active | 650.5 | 12.0 | 1,082.5 | 63.5 | 74.5 | 77.4 |
| Blackwood partial | 608.8 | 11.1 | 1,123.5 | 49.7 | 73.0 | 82.0 |
| Blackwood water | 608.3 | 11.3 | 1,124.1 | 50.0 | 72.3 | 82.3 |
| Blackwood pores | 528.9 | 10.2 | 1,203.1 | 42.8 | 52.5 | 104.1 |

Depth alone raises Cedar autumn delivery by 6.65 mm and lowers summer delivery by 27.93 mm. At Blackwood the 41.05 mm annual delivery gain tracks a 41.63 mm ET loss. Direct survey retention changes annual ET by less than 0.6 mm in either basin. Pores reduces Jul–Sep plant water use relative to water by 94.30 mm at Cedar and 48.80 mm at Blackwood. A larger autumn response comes at a substantial cost to summer water access.

## Timing and snow checks

In [50 observed windows](../n5/centers.csv) per basin, compare the first maximum of simulated daily delivery within three days either side of each center. Use Cedar validation and Blackwood all-season dates. Against active, partial moved the maximum in 1 Cedar and 3 Blackwood windows under distributed hydrology, 1 and 8 under standard. Pores moved 3 and 13 under distributed, 2 and 16 under standard. These trigger the timing review. Changes can reflect a different storm within the same window.

The [combined contrasts](against-active.csv) include all preceding years. The largest daily distributed partial changes were 42.92 → 68.12 mm on 6 December 1991 at Cedar and 204.19 → 228.62 mm on 1 January 1997 at Blackwood. Full-history delivery increased by 153.39 and 1,939.45 mm. Blackwood’s largest pores change occurred in the first simulation month, 13 January 1980. Keep that initialization sensitivity separate from validation. [Peaks](peaks.csv), [shifted dates versus archive](shifts.csv), [seasonal comparisons](seasons.csv) and [history](history.csv) retain the adjacent contrasts and historical reference.

The [2022 ASO comparison](flights.csv) uses 1,340 matched cells including zeros on the sampled footprint. The distributed partial estimates at the last flight closes were as follows.

| Close | Observed SWE, mm | Partial SWE, mm | Observed depth, m | Partial depth, m |
| --- | ---: | ---: | ---: | ---: |
| 11 March | 432.56 | 260.08 | 1.094 | 0.808 |
| 9 April | 239.80 | 61.21 | 0.476 | 0.169 |
| 14 May | 236.15 | 67.61 | 0.450 | 0.236 |

April mean SWE was identical to active at the reported precision for all three treatments in each mode. The spring storage deficit remains. These cells cover a subset of the basin, so the means differ from the full S13 footprint.

## Physical and numerical checks

- The [scratch patch](profile.patch) integrates the terminal material by intersection. Vertical conductivity uses the thickness-weighted harmonic mean and lateral conductivity the arithmetic mean of conductivity times anisotropy. Each uses its own cell width. The surface cell is split into two equal solver layers. No artificial lower material is required.
- [Nineteen uniform profiles](edges.csv) ran through leap year 1980 in standard mode. The first implementation lost a 1 mm remainder at 1,601 mm because the old horizon traversal advanced within a 1 mm tolerance. Comparing original millimetre endpoints fixed it. At 1,599 / 1,600 / 1,601 mm the bottom layers are 199 / 200 / 1 mm. At 910 mm the last layer is 110 mm. Above 1,800 mm the ceiling still applies. All probes preserved 30 mm/h vertical and 300 mm/h lateral conductivity. The sub-200 mm probes establish geometry only. The field panel had no such shallow profiles.
- The corrected and initial implementations produced byte-identical HBP files across all 450 sampled histories. [Independent layer calculations](account.py) checked depth, conductivity, retention, porosity, initialization and the lateral threshold. All candidate cells satisfy wilting point < field capacity < upper limit. The largest daily excess over that limit was 0.000962 mm and the maximum shortfall below wilting was under 0.000001 mm including ice. The [hill 1 trace](return_flow.py) reproduced the corresponding HBP bytes on all ten histories.
- All distributed surface, soil, link, lateral and hill checks passed. Peak hill and soil residuals were below 2.94 × 10⁻¹⁰ and 3.19 × 10⁻¹¹ m³. The largest OFE-day snow discrepancy was 0.00137 mm. Pass versus reported fast water differed by less than 0.000004 mm per day. The separate land estimate subtracts soil and interception changes, ET, drainage and fast export from liquid supply starting on day two. Its cumulative magnitude stayed below 2.08 mm but daily values reached 15.85 mm. It omits mobile and retained surface water and thaw storage included in the [driver](../../../../src/continuous/driver.rs).
- Forcing files matched byte for byte. Received precipitation totals differed by less than 0.000001 mm. Daily arrivals differed by up to 0.7921 mm at Cedar. Frost can change winter entry and [midnight carry](../rain/README.md). These are coupled histories. No precipitation, snow or calibration choices changed.

## Next decision

**Follow-up.** The [October wetting and lateral transfer investigation](../lateral/README.md) completes the second action below. Its [recommendation](../lateral/README.md#recommendation) is the current handoff.

1. Keep the producer’s surface treatment boundary separate from the surveyed base. Carry the unrounded retained depth explicitly through a versioned Forest-RS producer and reader test. Existing rounded files cannot recover it. Preserve historical V7778 replay. Qualify shallow profiles, restrictive contacts, root limits, thaw and the depth cap before shipping a change.
2. For the October miss, trace the previous day’s storm and the first wetting front from surface entry through lateral activation. Compare where and when the measured response begins. Use the same depth treatment and controls at Blackwood. Both geometry and the impermeable-rock extreme leave almost all the October supply in storage.
3. Seek independent late-summer ET, profile moisture, connected fragment storage and rooting evidence before assigning a pore limit. Retain the [Blackwood protection checks](../qualification.md#shared-melt-physics-and-blackwood-protection) for any routed trial. Hold production changes, calibration and sediment evaluation.

## Reproduction

Use the [project Python environment](../../../python.md), the existing [N5 archive](../n5/methods.md), [conductivity](../conductivity/README.md) and [listed-depth](../storage/README.md#checks-and-reproduction) results, the Blackwood terrain deck and LFS grids. Run from the repository root with scratch outside the checkout. [Build](build.py) extracts Rust 69ba651b using the N5 observer. The scratch-only study-arm file distinguishes the three calculations. The decks are hourly V7778 hillslopes with corrected percolation, frost enabled, H–P at zero offset, smoothed air, single-layer snow, albedo 0.50 and fixed S12 settings including Blackwood precipitation ×1.20.

Replay 44 Cedar hillslopes with 75 OFEs from 1980–2003 and 31 Blackwood hillslopes with 103 OFEs from 1980–2025. Three treatments and two modes give 450 full histories. [Analysis](analyze.py) uses the existing matched dates and areas. The final command compares all eleven tables.

```sh
set -eu
t=docs/work-packages/20261226_hourly_snowpack/partial
sp=docs/work-packages/20261223_blackwood_snow/spatial
archive=/home/workdir/blackwood.snowpack.1000/n5
black=/wc1/runs/gr/graceful-ratification
work=$(mktemp -d /workdir/scratch/forest-remainder.XXXXXX)
py=.venv/bin/python
sha256sum --quiet -c "$sp/aso.sha256"
(cd "$black" && sha256sum --quiet -c -) < "$sp/terrain.sha256"
"$py" -B "$t/build.py" "$work/model"
"$py" -B "$t/panel.py" "$archive" "$work" 42
"$py" -B "$t/edges.py" "$work"
"$py" -B "$t/account.py" "$archive" "$work" "$work"
"$py" -B "$t/return_flow.py" "$archive" "$work" run
"$py" -B "$t/return_flow.py" "$archive" "$work" report
uv run --offline --locked --isolated --group analysis --group geo python -B "$t/analyze.py" "$black" "$work" "$work"
for file in "$t"/*.csv; do cmp "$file" "$work/$(basename "$file")"; done
```
