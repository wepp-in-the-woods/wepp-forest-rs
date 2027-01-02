# Rock, fire and forest

[Open the report](../cover.html) · [Study](../package.md) · [Reader checks](review.md) · [Design](../design.md) · [Inputs](../i0/profiles.csv) · [Manifest](../i0/manifest.json)

We tested whether forest below a burn reduces sediment delivery by preventing local erosion, by collecting sediment from uphill or by both processes. These synthetic runs of WEPP Forest-RS `1872d074` cover 1980. We ran the experiment on 1 January 2027 and compared 7–13 January 1980, including all flow after the storm through midnight at the end of the 13th. Each run starts on 1 January 1980. No case restarts from another landscape’s water stocks.

## Read the comparisons

The [case totals](totals.csv) cover all 348 histories on two schedules. Start with `straight-equal-RBB-C4` and `straight-equal-RBF-C4`. Each letter describes 100 m downhill. R denotes exposed rock, B a high-severity burn and F intact forest. Both hillsides fall 90 m over 300 m. The last 100 m have the same 600 mm sandy loam and slow bottom drainage. Switching to forest changes management and surface properties together. The [source inputs](../i0/inputs.json) give the rill erodibility coefficients, 0.00014 and 0.00008 s/m, and surface conductivities, 15 and 60 mm/h. The model adjusts properties as the history develops. The [sections](sections.csv) give canopy cover, cover in and between rills, effective conductivity and critical stress from the 7 January element record when available. The surface specialization overrides the mineral defaults, including the 2.429 Pa mineral threshold. Both covers specify 2 Pa. The adjusted threshold during the 60 mm hour is 4 Pa.

Soil flow at 200 m differed in the first hour of 1 January. Adjacent water states enter the gradient calculation in `src/continuous/d6.rs`. Compare the first-hour column in [balances](balances.csv), then the midnight stocks in [daily water](daily.csv). Even with matching upstream assignments, the simulations need not supply identical inflow. During the C4 comparison week the lower strips received 748.64724 and 748.64509 m³ over the surface. The difference in incoming sediment was under 0.005 kg. The lower burn added 5,546.76 kg and forest added 91.08 kg. No interval lost load. Over the same week, 431.83 m³ less left the surface with forest and 426.44 m³ more left through the soil. Independent rounding affects the last digit.

The [weather generator](../i0/cases.py) starts each new storm at 06:00. Wet histories include 50 mm over 12 hours daily on 2–5 January and a dry 6 January. Dry histories omit the earlier rain. The six cover sequences are FFF, BBB, RFF, RBB, RBF and FBR. Cross uniform, concave and convex grades with constant, narrowing and widening widths. Four additional controls vary only forest width below a fixed rock area or redistribute outcrop under a common forest canopy. Every profile has six 50 m sections.

### Does the lower-cover effect persist across shapes?

For each of nine shapes subtract delivery with lower forest from delivery with lower burn. Positive values mean forest reduced delivery. The table gives ranges across shapes with the normal schedule. A tie counts as zero.

| History | Rain | Surface reduction (m³) | Sediment reduction (kg) | Shapes with less sediment |
| --- | --- | ---: | ---: | ---: |
| C1 · dry | 60 mm in 12 hours | 0–44.67 | 0 | 0 |
| C2 · dry | 60 mm in 1 hour | 448.95–733.04 | 4,833.35–8,984.77 | 9 |
| C3 · wet | 60 mm in 12 hours | 0–84.98 | 0–2.05 | 1 |
| C4 · wet | 60 mm in 1 hour | 124.28–740.04 | 4,477.37–8,811.33 | 9 |
| C5 · wet | No new rain | 0–21.15 | 0 | 0 |
| C6 · wet | 100 mm in 6 hours | 87.38–527.70 | 3,723.64–8,065.16 | 9 |

The C4 rectangle showed zero deposition. Five of nine C4 shapes showed more whole-hill deposition with forest. During C6, forest increased deposition on eight shapes. On the convex narrowing hillside it fell from 1,515.96 to 1,494.11 kg. A decrease in delivery alone cannot establish how much sediment the forest trapped.

Reversing the order to FBR moved the mineral columns. Whole-hill soil water at the start of 7 January fell from 1,258.41 to 1,036.19 m³. The final section already had 11.89 m³ of return in transit and 4.31 m³ of water on its surface. The model sent another 1,044.94 m³ from soil to the surface where the burn met rock during the week. The common-canopy controls keep the same two hectares of mineral soil and one hectare of outcrop. Their surface delivery depends on where the rock sheds water. Under the common calculation schedule neither configuration delivered sediment.

## Check sensitivity to soil exchange timing

The report and explorer use the production schedule unless a table explicitly varies it. Connected sections route surface flow every ten minutes. The production rectangle exchanges water between surface and soil once per hour. Variable widths can trigger six exchanges per hour. The common schedule forces six everywhere. The hourly exchange uses eight internal soil steps. Each ten-minute exchange uses two five-minute steps. Refreshing the space available for infiltration in the upper two layers during the hour changes how much water can enter before the next hour. The test changes internal stepping and the whole prior history as well. It cannot isolate one numerical cause. Both schedules solve erosion hourly.

The [worked hours](hourly.csv) explain the largest sediment difference, on the uniform rectangle with lower forest in C6. From 09:00 to 10:00, switching to ten-minute exchanges reduced surface inflow at 200 m from 651.60 to 590.43 m³. Infiltration over the last hectare rose from 511.11 to 965.18 m³. With 500 m³ reaching the ground there in that hour, the increase in surface storage fell from 209.78 to 112.48 m³. Surface outflow fell from 430.71 to 12.78 m³. Outlet stress fell from 6.30 to 0.77 Pa. In the final section 4,057.01 kg settled, compared with zero under hourly exchange. Weekly forest delivery fell from 4,714.00 to 295.06 kg. Neither history delivered sediment outside that hour. The one-hour example retained its zero deposition despite a large change in runoff. The C6 magnitude needs a separate timing investigation before field interpretation.

The [largest hourly changes](differences.csv) give each case’s largest absolute difference in section surface inflow, pickup, deposition and outgoing load. Change means common minus production. Exact ties use the first hour, then the first section. All four maxima across cases occurred on 7 January under C6.

| Quantity | Landscape | Section and start hour | Production | Common |
| --- | --- | --- | ---: | ---: |
| Inflow (m³) | Uniform rectangle, RFF | 200–250 m at 09:00 | 419.28 | 0 |
| Pickup (kg) | Convex rectangle, RBF | 150–200 m at 10:00 | 303.35 | 68.43 |
| Deposition (kg) | Uniform rectangle, RBF | 250–300 m at 09:00 | 0 | 4,057.01 |
| Load out (kg) | Uniform rectangle, RBF | 250–300 m at 09:00 | 4,714.00 | 295.06 |

The largest weekly surface outflow change occurred on the convex rectangle with RBF under C6, from 451.61 to 16.28 m³. The largest weekly deposition increase was 3,685.46 kg on the uniform RBF rectangle. Treat these as numerical sensitivities. No field observation adjudicates between schedules.

## Follow the records

- [Section budgets](sections.csv) use the receiving section’s arrival hour for surface crossings. Direct water includes outcrop runoff and crosses immediately. Internal soil return enters the next section over the following hour, including across midnight. The outlet counts return in its hour of formation. The weekly return sum includes internal transfers. Never add that sum to outlet discharge. Divide hourly m³ by 3.6 for L/s, then by sending width for L/s per meter. Peak hour counts from midnight on 7 January, starting at zero. A blank means no peak. The daily files retain soil, surface and in-transit stocks separately. Net evapotranspiration removes the interception already deducted from rainfall.
- [Hourly budgets](hourly.csv) use the local start hour on the named January day. The selected-pair download extends these records to all production cases. Blank hydraulic entries mean no corresponding erosion solve or no direct outflow. The model can skip a solve with zero sediment flux. End stress uses the last local slope, hydraulic radius and the ratio of soil friction to total friction. We checked it against the traced operands. Capacity gives the modeled transport rate integrated over the hour and section width. It describes local transport conditions. A settling calculation can export a load above local capacity.
- [Profiles](profiles.csv) sum pickup and deposition over the week in each 0.5 m interval. Subtract incoming from outgoing moving mass for each adjacent pair of 101 stations per section each hour. Sum positive and negative parts separately before combining time or distance. Divide by interval length for kg/m and again by local width for kg/m². The explorer exports half-meter and ten-meter values for the chosen hour and week. Within-interval compensation and sediment provenance remain unresolved.
- [Class transfers](classes.csv) retain all five class masses in model order on active section-days. Omitted section-days have no incoming mass, pickup, deposition or outgoing mass. The checks use every individual hour, including zeros. Sediment crosses boundaries in the same hour. The model carries no separate sediment stock between these hourly solves.

## Verification and replay

All 348 production traces reproduced the ten ordinary files in the [pilot hashes](../i0/hashes.csv). We reused 108 matching all-forest and all-burn histories per schedule from the [geometry experiment](../i1/README.md) and ran the other 240 per schedule under the same build. The [shared reader](../diagnostics.py) now includes runoff from rock and limits station parsing to the fourteen days with hourly records. Reanalysis left the previous two reports’ input data unchanged.

Each full-year run passed five internal balance checks against the model’s scale-dependent bounds. The largest reported absolute water discrepancy was below 2.82 × 10⁻¹² m³. For 1–14 January the surface and soil link checks gave maximum errors of 2.28 × 10⁻¹³ m³ or less and zero respectively. The maximum class transfer error was zero. The largest daily imbalance in sediment was below 9.10 × 10⁻¹² kg. We checked nonnegative stocks, nonnegative class loads and finite station values. The station, class and daily mass checks use 10⁻⁸ kg absolute and 10⁻⁹ relative tolerances. The link checks use 10⁻⁸ in the corresponding units against zero. Daily water outflow and weekly section budgets use 10⁻⁷ m³ absolute and 10⁻⁶ relative tolerances to allow for single-precision infiltration. The largest absolute weekly surface or soil residual was below 3.45 × 10⁻⁵ m³. See [balances](balances.csv) and the section residual columns.

From the repository root use the [project Python environment](../../../python.md), cached Cargo dependencies, GNU time and a new scratch directory. Allow space for the release build and tens of gigabytes of traces.

```sh
bash docs/work-packages/20270101_synthetic_hillslopes/i3/replay.sh "$(mktemp -d)/cover"
```

The [replay](replay.sh) extracts `1872d0741c40138299178bd1e1627f0c7bbb04ce`, applies the [pilot observer](../i0/observe.py) (SHA-256 prefix `dfe642a9e5ca`) and [trace and schedule changes](../i1/trace.py) (`bed34d37691a`) to that scratch tree, then uses [the case list](run.py), [analysis](analyze.py) and [renderer](render.py). The common build also omits the optional five-minute peak report. The replay compares every scientific CSV and the complete standalone HTML byte for byte. Timing varies by machine.

The [resource log](timing.csv) includes tracing. We used eight concurrent processes with one model worker each on two Xeon E5-2697 v2 processors. Production runs summed to 2,730.33 s elapsed and 2,696.90 s CPU with maximum resident memory of 19,392 KiB per process. Common runs summed to 2,702.05 s elapsed and 2,679.18 s CPU with a maximum of 19,168 KiB. Sums of individual elapsed times include overlap. These diagnostic timings do not measure production throughput.
