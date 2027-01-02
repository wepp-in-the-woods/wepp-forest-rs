# How rock fragments change water storage and sediment delivery

[Revised report](../porosity.html) · [Original studies](../package.md#original-studies) · [Independent review](review.md) · [Run-file migration](../../../run-files/v1/README.md#distributed-hydrology-migration)

On 1 January 2027 local time we replayed the four studies with the distributed D6 drainage solver. Each pair uses the same executable and surface exchange policy. Setting `rock_fragment_porosity = false` gives the earlier storage calculation. Omitting the key gives the corrected distributed default. Both histories begin on 1 January 1980 and run through 31 December. The report sums 7–13 January, including the recession.

## Three values answer two questions

A direct comparison with an old report can mix the storage change with an earlier change in how often the model updates soil water. The [comparison table](comparisons.csv) keeps three results for each case. The archive columns reproduce the original production schedules. The legacy and corrected columns use the integrated model. Subtract legacy from corrected for the effect of changing storage with the current adaptive rule. The two runs can trigger different exchange hours. Subtract the archive instead for the change a reader sees across revisions.

| Study | Original version | Pairs | Worked case |
| --- | --- | ---: | --- |
| [Width and grade](../geometry.html) | 1872d074 | 144 | Dry start, burned rectangle and narrowing hillside, 60 mm in one hour |
| [Soil depth](../soil.html) | 1872d074 | 220 | Wet start, forest with uniform or varying depth, 60 mm in twelve hours |
| [Rock, fire and forest](../cover.html) | 1872d074 | 348 | Wet start, exposed rock above a burn and forest, 60 and 100 mm storms |
| [Simplification](../simplification.html) | 5c75d64c | 156 | Wet start, narrowing map and two rectangles, followed by soil and cover changes |

Those 868 entries share controls. The report counts each of the 700 distinct histories once. The pilot also includes 68 additional controls and weather combinations. We ran all 768 under both storage rules. The [weekly totals](totals.csv) identify the contributing studies. A blank study field marks a pilot-only case. The [section results](sections.csv) show water and sediment by distance. The [hourly table](hourly.csv) covers all 168 hours for the 30 worked histories. The weekly peak is the largest hourly mean, in litres per second. Hour indices in the totals count from midnight on 7 January. A blank internal transfer denotes a single section. In the raw section tables the divide has a zero incoming boundary condition.

## From mass to pore volume

The [frozen inputs](../i0/inputs.json) specify 70.76% fragments by dry mass in a sandy loam. Let r = 0.7076. Fine earth has bulk density 1,600 kg/m³ and the model uses 2,650 kg/m³ for rock. The fine-earth volume fraction equals (1 − r) × 2650 divided by [r × 1600 + (1 − r) × 2650], about 0.4063. Multiply the original storage capacity by this fraction. A 600 mm profile spanning three hectares goes from 6,925 to 2,814 m³. Where one hectare consists of exposed rock, only two hectares supply soil storage.

The calculation scales the storage limit, the cap on field capacity, the near-saturation check and the lateral air-entry term. It keeps the existing adjustments to initial saturation, wilting point and Green–Ampt infiltration. Water content can diverge during the warm-up because drainage changes. The [section inputs](../i0/profiles.csv) retain the original capacity. The [analysis](analyze.py) independently checks the corrected capacity against the density conversion and verifies the same initial water mass before the first update.

The [weather and layout generator](../i0/cases.py) uses C1 and C2 for a dry start and 60 mm over twelve hours or one hour. C3 and C4 repeat these storms after 50 mm daily on 2–5 January. C5 omits the new storm after wetting. C6 adds 100 mm over six hours after wetting. All storms begin at 06:00 on 7 January. In the file names, R means exposed rock, B severe burn and F intact forest. The [original design](../design.md) defines the map and equal-area controls.

## Checks and records

The two release builds with and without observers produced identical sets of ten ordinary output files for all 1,536 runs. With earlier storage all 768 histories matched all ten files from the [adopted exchange build](../adoption/README.md). The [annual table](annual.csv) reports both full-year totals and the largest absolute daily difference with date, Julian day and both values. The [balance table](balances.csv) contains the signed maximum daily error from each of the five water ledgers over 366 days. All passed their computed bounds. The largest absolute error was below 5.01 × 10⁻¹² m³.

The first fourteen days of hourly records cover the initial state, both earlier rain histories and the full reporting week. We checked nonnegative water stocks, direct water plus prior-hour return at each receiving surface, lateral flow, and all five sediment classes across section boundaries. The largest daily sediment discrepancy during those checks was below 1.10 × 10⁻¹¹ kg. All 366 daily outlet class vectors sum to the delivered mass within 10⁻⁸ kg absolute or 10⁻⁹ relative tolerance. The daily outlet water file rounds through single precision. We used the pilot tolerance of 10⁻⁷ m³ absolute or 10⁻⁶ relative for that comparison. Gain and loss report net changes between calculation stations. They can conceal simultaneous pickup and settling.

## Integrated build

Merge `b9e97ca5` combines distributed branch `fa012691` and the [HSB prototype](../../20270101_hsb_pressure_gradient/package.md) at `aaa3a2a6`. D6 stays the default. Both solvers use adaptive exchange on connected hillslopes. Equal-width hillslopes can extend exchanges through the recession and across midnight. The [reader contract](../../../run-files/v1/hillslope.md#storage-and-drainage-choices) describes explicit choices. The follow-up `9910a200` advertises capabilities and tests the reader, both exchange schedules, invalid settings, inherited environment and equivalent controls. The workspace passed 792 tests with six ignored. The rebuilt release reproduced all ten outputs on every synthetic run.

We ran the rectangular Blackwood decks from the [exchange adoption](../adoption/README.md) for 1980–2025 with one model thread each on an Intel Xeon E5-2697 v2. The two hills ran on separate pinned cores in parent, integrated, integrated, parent order. Each repeated run reproduced the full output. With the earlier storage override the integrated executable reproduced all ten parent files on each hill. The table gives the mean of two timings and maximum resident memory. The [individual runs](benchmark.csv) and [largest daily differences](changes.csv) include full-precision values. Other jobs ran on the host during the test. The timing spread limits conclusions about small speed differences.

| Hill | Build | Wall (s) | CPU (s) | Peak (MiB) | Surface outflow (m³) | Delivery (kg) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 350 | Prior D6 | 15.37 | 15.22 | 72.4 | 948,670 | 62,539 |
| 350 | Integrated D6 | 15.16 | 14.95 | 72.8 | 1,188,600 | 134,821 |
| 548 | Prior D6 | 10.04 | 10.02 | 68.9 | 1,781,944 | 39,837 |
| 548 | Integrated D6 | 11.12 | 10.28 | 68.1 | 2,126,864 | 78,959 |

We also checked the opt-in HSB solver with corrected storage on Cedar Creek hill 1 for 1980–2003 and mapped Blackwood G2 hill 548 for 1980–2025. All five ledgers passed. Cedar uses the standard pass, so the [benchmark reader](benchmark.py) multiplies each daily surface volume by the sum of class concentrations. Blackwood uses the recharge pass. These two integration checks provide no ranking of the solvers. We left watershed routing and HSB calibration outside this study.

## Reproduction

Use the [project Python environment](../../../python.md) and cached Cargo dependencies. Run from the repository root. The second argument sets parallel processes. Each model call uses one thread.

```sh
bash docs/work-packages/20270101_synthetic_hillslopes/porosity/replay.sh "$(mktemp -d)/paired" 6
```

The [replay](replay.sh) extracts the merge revision. The [launcher](run.py) checks [pilot input hashes](../i0/manifest.json) before adding the single legacy override. The [water observer](../i0/observe.py) and [sediment observer](observe.py) modify only the scratch build. The [comparison join](comparisons.py) reads the four archived production tables. The [renderer](render.py) embeds the results, plots and CSV exports. The script compares the six scientific CSVs and the HTML with the checked-in files. The real-deck release timings require the separately staged Cedar and Blackwood histories.
