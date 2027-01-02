# What changes when one hillslope stands in for a map?

[Report](../simplification.html) · [Study](../package.md) · [Design](../design.md#i4-simplify-one-map-in-steps) · [Reader checks](review.md)

On 1 January 2027 we compared 156 synthetic histories under two calculation schedules. We ran WEPP Forest-RS `5c75d64c` for all of 1980, then summed 7–13 January. We used the same weather, soil material and longitudinal curve within a comparison. The model develops its own water history from 1 January in each case. Matching pore capacity does not guarantee matching water content.

## Reconstruct the comparison

The [input manifest](../i0/manifest.json) identifies the frozen pilot inputs. Its model field belongs to the pilot. I4 uses the [adopted model](../adoption/README.md). The [profiles](../i0/profiles.csv) give section geometry, assignment, mineral depth, prepared depth, storage and initial water. Follow the [surface properties and management records](../i0/inputs.json) and the [deck generator](../i0/cases.py) for the full input definitions.

Both hillsides drop 90 m over 300 m and cover 3 ha. The convex slope steepens from 10% to 50% while the six widths shrink from 150 to 50 m in 20 m steps. The concave slope reverses both sequences. In the narrowing case the drop at distance x in metres equals 0.1x + x²/1500. Average the bounding grades to get the mean over a length. Each section represents one overland flow element.

Start with `convex-map-map-F-C4` in the [weekly totals](totals.csv). Replace the middle part of that name as follows.

| Representation | What changes |
| --- | --- |
| `map-map-F` | Two 50 m sections each of rock, severe burn and intact forest. No soil under rock, 600 mm under the burn, 300 mm under forest. |
| `map-distance-F` | Make all widths 100 m. Keep the six lengths. Rock loses 0.4 ha on the narrowing hillside and gains 0.4 ha on the widening hillside. |
| `map-area-F` | Restart from the map. Divide each area by 100 m. On the narrowing hillside the new lengths are 75, 65, 55, 45, 35 and 25 m. Reverse these on the widening hillside. Resample grades and elevations at the new boundaries. |
| `common-BBFF` | Continue from the area-preserving rectangle. Weight mineral depths by mineral area. Use 487.5 mm on the narrowing hillside and 425 mm on the widening hillside. Prepared capacity differs by less than 0.001 m³ from the corresponding map. |
| `common-FFFF` | Replace the middle burn with forest. Rock keeps its sparse cover. |
| `head` | Give outcrop the same canopy and ground cover settings as forest. This artificial control separates interception from rock placement. |
| `spread` | Keep the rock area but distribute it uniformly. Each section now has mineral soil and 46.67% rock on the narrowing hillside or 20% on the widening hillside. |
| `one` | Merge the six sections and retain rock fraction, mineral profile and slope curve. Rock runoff no longer encounters a receiving section. |
| `omit` | Replace the rock fraction with mineral ground. This adds 1.4 ha on the narrowing hillside or 0.6 ha on the widening hillside. |

For each of the first three plans replace the last F with B to burn the lower patch. Compare `common-BBFF` with `common-BBBB` for the fourth pair. Each comparison holds location, depth and upslope management fixed. Switching from burn to forest raises canopy cover from 40% to 90%, ground cover from 30% to 99.9% and saturated surface conductivity from 15 to 60 mm/h. Rill erodibility falls from 0.00014 to 0.00008 s/m. Both surface assignments specify interrill erodibility of 400,000 kg·s/m⁴ and critical stress of 2 Pa. The model adjusts these properties through time. The [section records](sections.csv) give 7 January canopy and ground cover, effective conductivity and critical stress where the model wrote an element record. The first storm hour on the narrowing map used 4 Pa. Mineral soil has slow bottom drainage and allows downhill flow.

C1 and C2 deliver 60 mm over twelve hours and one hour respectively. C3 and C4 repeat these storms after 50 mm over twelve hours daily on 2–5 January and a dry 6 January. C5 keeps the earlier rain and withholds the new storm. C6 uses the same wet start and hourly rain of 5, 10, 20, 50, 10 and 5 mm. New rain starts at 06:00 on 7 January. The analysis checks identical opening stocks within each group of prior histories for every section and schedule.

## Separate geometry from calculation intervals

Connected production cases route surface water every ten minutes and calculate erosion hourly. They exchange water with the soil hourly or every ten minutes under the [production rule](../../../run-files/v1/hillslope.md#distributed-hourly-model). Equal widths trigger the extended rule for ongoing runoff and midnight carry. The `common` experiment uses six exchanges per hour throughout the history. It also routes single sections with the connected solver and disables their separate peak diagnostic. Single-section production can change the erosion interval within an hour. Its comparison with the common schedule mixes these choices.

| Narrowing hillside with intact lower forest | Production delivery, 60 mm (kg) | Common delivery (kg) | Production deposition, 100 mm (kg) | Common deposition (kg) |
| --- | ---: | ---: | ---: | ---: |
| Map | 6,879.419 | 6,879.326 | 1,493.97 | 1,493.97 |
| Keep distances | 5,146.783 | 5,146.751 | 720.26 | 720.26 |
| Keep areas | 7,713.735 | 7,713.732 | 1,939.81 | 1,939.81 |

Across all 156 comparisons the largest delivery change occurred on the narrowing map with a lower burn in C6, from 21,222.86 to 21,210.38 kg. The largest change in total deposition occurred on that same plan in C1, from 37.57 to 36.26 kg. The largest runoff change occurred on the widening single forest section without rock in C6, from 207.29 to 179.57 m³. Among connected cases the largest runoff change was 3.21 m³ on the widening map with a lower burn in C6. The [largest hourly differences](differences.csv) give the day, hour, section and both values for each quantity in every history. Differences use common minus production.

The [hourly records](hourly.csv) cover 00:00–16:00 on 7 January for the two worked storms on the narrowing hillside. The report embeds all 168 hours for every case. The flow at a boundary uses the next section’s surface arrival, including the preceding hour’s return. At the outlet it uses direct runoff including rock plus current soil return. Divide m³ per hour by 3.6 to obtain L/s and then by the supplying width for L/s/m. Peak hour counts from midnight on 7 January with zero as the first hour. Blanks indicate an absent boundary, no peak or no comparable hydraulic result. The [individual erosion calculations](solves.csv) give within-hour times, end depth, shear, critical stress and end capacity for each recorded station solve.

The [distance profiles](profiles.csv) cover both worked storms on both slopes. The report also includes the remaining storms. At each solve difference the moving mass at the 101 stations. Sum positive changes as pickup and the magnitudes of negative changes as settling. Divide each by section length divided by 100 for kg/m, then by local width for kg/m². These net changes can conceal simultaneous erosion and deposition inside an interval. Use total settled mass for the capture comparison.

## Verification and replay

The [daily water records](daily.csv) include opening and closing surface, transit and soil stores. The [checks](balances.csv) cover annual ledger errors, the first hour’s soil transfer from section three, receiving-hour surface transfers, lateral links and daily sediment closure. The largest absolute ledger and surface-link discrepancies were 5.01 × 10⁻¹² m³ or less and 2.28 × 10⁻¹³ m³ or less respectively. Lateral links and all five [sediment class transfers](classes.csv) matched exactly. Maximum daily sediment imbalance was 1.10 × 10⁻¹¹ kg or less. All cases passed nonnegative stock and mass checks.

For the independent weekly section checks include opening storage on the input side and closing storage on the output side. Compare water volumes with 10⁻⁷ m³ absolute or 10⁻⁶ relative tolerance to accommodate single-precision water updates. A dry control infiltrated 4.48546 m³ of opening surface storage with a 1.34 × 10⁻⁷ m³ discrepancy. The largest section discrepancy across the suite was below 0.000055 m³. Use 10⁻⁸ kg absolute and 10⁻⁹ relative tolerances for sediment. Check the station sums, hourly links, daily outlet mass by class and 366 daily outlet records.

The instrumented builds came from `23185447` with identical model and Cargo inputs to `5c75d64c`. The [observer](../i0/observe.py), [station trace](../i1/trace.py) and [fixed interval patch](fixed.py) have SHA-256 prefixes `dfe642a9e5ca`, `bed34d37691a` and `4a5d83f01ce2`. The 156 production traces matched all ten ordinary files per case from the adoption replay. The [timings](timing.csv) record one model thread per process. The ordinary runs summed to 52.58 wall seconds and 48.89 CPU seconds with peak resident memory of 19,168 KiB. These sums exclude build time and count concurrent jobs separately. Diagnostic logging dominates the trace timings.

From the repository root use the [project environment](../../../python.md), cached Cargo dependencies and a fresh scratch path. The [replay](replay.sh) regenerates the full pilot reference set, runs the two I4 schedules, compares nine scientific tables byte for byte and rebuilds the report. Time and memory vary by machine. Use matching Python and zlib versions for compressed HTML byte comparisons.

```sh
bash docs/work-packages/20270101_synthetic_hillslopes/i4/replay.sh "$(mktemp -d)/i4"
```

[Case selection](run.py) · [Shared checks](../diagnostics.py) · [Analysis](analyze.py) · [Report generator](render.py)
