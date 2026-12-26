# Does warm rain make Cedar absorb too much water?

26 December 2026 · [Hourly snowpack](../package.md) · [Screen design](plan.md) · [Earlier soil trace](../recharge/README.md) · [Reproduction](#reproduction)

**The warm rain term explains little of the missing autumn flood on the sampled hillslopes.** Removing it reduced effective conductivity by 43% on 27 October 1994. Daily delivery rose by 0.052 mm, the largest absolute difference in 24 years. Water still entered the profile and moved below the surface. Retain the existing rule while checking the soil storage assumptions. Enabling frost at Blackwood affected storm delivery enough to require a separate routed check before adoption.

## Comparison

Use the [N5 Both case](../n5/methods.md) at Rust `69ba651b` throughout. Keep hourly Harder–Pomeroy at zero offset, the single-layer hourly pack, albedo 0.50, smoothed temperature, corrected percolation and each basin’s calibration including Blackwood precipitation ×1.20. Replay every twentieth hillslope starting with ID 1, including all its overland flow elements (OFEs). Use distributed (D) as primary and standard (S) for paired verification.

| Basin | Complete history | Hills | OFEs | Sample area | Basin share |
| --- | --- | ---: | ---: | ---: | ---: |
| Cedar | 1980–2003 | 44 of 864 | 75 | 0.823 km² | 4.27% |
| Blackwood | 1980–2025 | 31 of 601 | 103 | 1.221 km² | 4.59% |

Reuse 150 archived hill histories across the two modes and run 512 additional histories in scratch. Every row below uses the same hills within a basin. The systematic sample can miss important terrain or soil classes. **Delivery** is the daily sum of surface, lateral and baseflow export divided by sampled area in mm. Channels, flood routing and gauge scores are outside this comparison. The [earlier full-basin trace](../recharge/README.md) used legacy snow and different spatial support.

| Case in tables | Change | Direct comparison |
| --- | --- | --- |
| `archive` | N5 Both as archived. Cedar KSFlag 1, Blackwood 0. | Protection reference |
| `active` | KSFlag 1 with the Cedar frost parameters. Identical to archive at Cedar. | Archive |
| `no_rain` | Pass zero only for the warm precipitation argument of the thawed conductivity expression. Weather and rain supply stay intact. | Active |
| `raw` | Use the harmonic mean of the upper two cell conductivities before sealing, cover, rain and crop adjustments. | Active |
| `source` | Under the bypass, replace only the first horizon K with the project soil file’s value before land cover mapping. Keep all prepared thicknesses. | Raw |

The [scratch builds](build.py) retain the [frozen branch and wet-layer limit](../../../../src/continuous/frost.rs). Switching on KSFlag changes both thermal behavior and conductivity. Only comparisons within the frost-enabled cases isolate the thawed terms. Changing the first horizon input also changes vertical redistribution and the preceding moisture history. It does not reconstruct an undisturbed soil. Among sampled OFEs the unweighted median K goes from 100 to 32.4 mm/h at Cedar and from 60 to 108 mm/h at Blackwood when substituting the source value. See [paired input values and source hashes](inputs.csv).

## Cedar

The distributed panel received 142.28 mm of liquid on 27 October 1994 and 179.33 mm on 25 November 1999. K is the area mean effective storm conductivity in mm/h. Storage is the daily soil water gain in mm. The [event data](events.csv) also give opening states, water fluxes and seven-day changes.

| Treatment | Oct K | Oct storage | Oct delivery | Nov K | Nov storage | Nov delivery |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Active | 316.3 | 139.91 | 1.418 | 361.5 | 149.27 | 27.945 |
| Remove rain term | 180.4 | 139.86 | 1.470 | 168.9 | 149.27 | 27.947 |
| Bypass adjustment | 99.7 | 139.87 | 1.456 | 94.5 | 149.27 | 27.950 |
| Substitute source K | 51.0 | 138.07 | 3.279 | 51.0 | 148.36 | 28.832 |

**The surface usually admitted the water even at lower K.** On [hill 1](hill1.csv) the mapped 100 mm/h extends to 200 mm. The source file specifies 32.4 mm/h to 330 mm. October peak intensity reached 98.85 mm/h. Under the first three cases effective K was 268.95, 181.00 and 100.00 mm/h respectively. All 117.14 mm of local net supply entered in each case, with zero direct excess or soil return. The upper 200 mm initially had only 58.51 mm of room. During the day 131.20 mm crossed its bottom downward and 12.82 mm came back up. The 1.0–1.6 m interval gained 67.85 mm in October and 76.62 mm in November. Gross transfers can count the same water repeatedly. Under source K, October direct excess was only 0.014 mm and the deep interval gained 59.52 mm. Comparing peak intensity to K alone misses suction, duration and redistribution.

The median hill change from removing the rain term was zero on each day. Hill 281 gained 15.66 mm of October delivery locally but its 400 m² contributed just 0.008 mm to the panel change. Across 8,766 days the largest absolute changes under rain removal and full bypass were 0.052 and 0.038 mm in D and 0.049 and 0.028 mm in S. Neither treatment moved the D peak in any of the 50 validation windows. Seven-day changes under the bypass ranged from −0.013 to +0.033 mm.

**Changing the input K redistributes export.** Across the eight October–November seasons of 1995–2002, mean total delivery was 286.005 mm active, 286.006 without the rain term, 286.008 under bypass and 287.366 with source K. Compared with bypass, the source substitution added 16.76 mm of surface flow and removed 15.66 mm of lateral flow. Five of 50 peak dates moved and seven-day changes ranged from −8.18 to +9.52 mm. A larger response on a selected day gives little evidence that this substitution resolves the autumn volume deficit.

## Blackwood

Distributed delivery in mm over the sampled area. The first two days were selected for high liquid supply in the overlap period. The final date was identified **after** examining all daily differences between active and archive.

| Day | Archive | Active | Remove rain term | Bypass adjustment | Substitute source K |
| --- | ---: | ---: | ---: | ---: | ---: |
| 17 Nov 1996 | 2.923 | 5.095 | 5.227 | 5.170 | 5.087 |
| 1 Jan 1997 | 204.905 | 204.195 | 204.176 | 204.193 | 208.609 |
| 13 Oct 2009 | 34.315 | 28.244 | 29.402 | 34.306 | 28.679 |

The active case cuts 6.07 mm on 13 October 2009. Bypassing the adjustment restores 6.06 mm on that day but leaves a +2.25 mm change from archive on 17 November 1996. Enabling frost raises peak area-mean ice from zero to 7.01 mm. In the 50 all-season windows, one maximum moves from 21 to 22 December 2025 under active. The bypass has zero shifts relative to archive, yet seven-day differences still span −2.55 to +4.34 mm. Four dates move under source K. A daily change in hillslope export cannot establish the direction of error at the outlet.

The [2022 ASO comparison](flights.csv) samples both 50 m grids at 1,340 matched 30 m terrain cell centers. The cells share grid values and modeled OFEs. This limits the number of independent observations. These are the final daily closes of two-day surveys. The CSV includes the preceding closes, absolute errors and both modes.

| Survey end | Observed SWE, mm | D archive SWE, mm | Observed depth, m | D archive depth, m |
| --- | ---: | ---: | ---: | ---: |
| 11 Mar | 432.56 | 260.08 | 1.094 | 0.808 |
| 9 Apr | 239.80 | 61.21 | 0.476 | 0.169 |
| 14 May | 236.15 | 67.61 | 0.450 | 0.236 |

All D cases agree to the displayed precision. Relative to archive, active changes mean SWE by −0.00011 mm in March and zero in April and May at the recorded precision. The full daily sample shows a maximum absolute SWE change of 1.18 mm on 8 February 2012. Flight timing matters more here. The archived April mean falls from 77.96 mm on 7 April to 61.21 mm two days later. The spring deficit remains substantial across those closes. One spring over a small subset cannot establish Blackwood non-regression.

## Physical and numerical checks

- [Histories](history.csv) include all days, with the initial soil and interception changes unavailable on day one. The largest absolute total precipitation difference between paired cases was below 0.00000005 mm. The largest OFE-day remainder in precipitation less liquid supply and change in SWE was 0.00137 mm. The maximum daily difference between fast export in the pass and reported surface plus lateral water was 0.00000536 mm.
- All distributed surface, soil, link, lateral and whole-hill checks passed their runtime bounds. Maximum daily hill and soil residuals were 2.97 × 10⁻¹⁰ and 4.07 × 10⁻¹¹ m³. The separate reported land remainder subtracts changes in soil and interception, ET, deep drainage and fast export from liquid input. Its cumulative magnitude was at most 2.01 mm. This diagnostic lacks a complete inventory of mobile water and ice. Deep loss leaves the soil and baseflow is a separate groundwater export. An energy balance was outside this screen.
- The [hourly trace](focus.py) reproduced the corresponding HBP bytes in all eight hill 1 histories. The [layer calculation](../recharge/trace.py) checks the inferred lower flux against reported drainage. Water depths in the trace are mm, rates mm/h and areas m². Layer changes refer to the traced hourly steps before subsequent uptake.
- [Seasonal sums averaged over years](seasons.csv) use the full N5 calendar periods. [Window statistics](peaks.csv) and [shifted dates](shifts.csv) use the original [observed centers](../n5/centers.csv). Find the first maximum of sampled delivery within ±3 days of each center. Each pool has its own ranking and may overlap another. Columns with `archive` compare with N5 Both. Other changes use the named `reference`. These dates describe simulated hillslope response within observed windows.

## Next decision

The [depth replay and SSURGO audit](../storage/README.md) tested the
bottom increment with the surface break intact. Check whole-soil
retention and accessible pore volume next.

Check the [rock and density assumptions](../recharge/README.md#storage-in-deep-rocky-soil) against independent profile evidence and separately assess the inherited 200 mm extension. Reconcile fine-earth and whole-soil density, fragment volume, accessible pore space, rooting depth and seasonal moisture before changing storage. Test summer depletion, autumn refill, ET and recession together over full histories. The sampled response supports no new calibration parameter, snow process or change to the percolation correction.

For the future frost-enabled WEPPpy preset, establish what cover effects the prepared K already represents. Keep one physical rule for both basins. Require full routed and station checks under the [Blackwood safeguards](../qualification.md#shared-melt-physics-and-blackwood-protection) before adoption. This screen leaves WEPPpy, production physics, calibration and sediment evaluation untouched.

## Reproduction

Start at the repository root with the [project Python environment](../../../python.md), the offline [N5 archive and observer](../n5/methods.md), both source soil directories and the LFS flight grids. The scripts verify N5 run directory hashes, archived pass hashes and common dates and areas. Keep the new work directory separate. The final comparison checks the soil hashes as well as the numerical tables. The last arguments to the run and extraction commands are worker counts.

```sh
set -eu
n=docs/work-packages/20261226_hourly_snowpack
t=$n/conductivity
archive=/home/workdir/blackwood.snowpack.1000/n5
work=$(mktemp -d /workdir/transfer.XXXXXXXX)
py=$PWD/.venv/bin/python
black=/wc1/runs/gr/graceful-ratification
cedar=/wc1/runs/wa/warming-championship
sp=docs/work-packages/20261223_blackwood_snow/spatial
sha256sum --quiet -c "$sp/aso.sha256"
(cd "$black" && sha256sum --quiet -c -) < "$sp/terrain.sha256"
"$py" -B "$t/build.py" "$work/no_rain" no_rain
"$py" -B "$t/build.py" "$work/raw" raw
"$py" -B "$t/run.py" "$archive" "$work" "$cedar/soils" "$black/soils" 42
"$py" -B "$t/extract.py" "$archive" "$work" 10
"$py" -B "$t/summary.py" "$work" "$work"
uv run --offline --locked --isolated --group analysis --group geo python -B "$t/flights.py" "$black" "$work" "$work"
"$py" -B "$n/recharge/observe.py" "$work/profile"
"$py" -B "$t/focus.py" "$archive" "$work" "$work/profile" "$work"
for f in "$t"/*.csv; do cmp "$f" "$work/${f##*/}"; done
```
