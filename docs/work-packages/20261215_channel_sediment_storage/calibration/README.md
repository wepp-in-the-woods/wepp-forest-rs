# Blackwood precipitation and channel exchange

**Completed 15 December 2026.** The Blackwood fit selected 15% more precipitation, one tenth of the original settling exposure and half the erosion allowance available to loose deposits. On the later years it matched five events and reduced excess export between events. The individual exchange coefficients were sensitive to which years were scored. The paired hourly path now retains bed deposits by default. The [first trial](../report.md) tested one parameter combination. Here the water fit sets the forcing for the sediment search. No outlet flow, hillslope mass or sediment event has been rescaled after simulation.

## Water first

Use the corrected Bieger widths, five forest assignments, existing Kcb of 0.65, frost and snow configuration, rain–snow threshold of 0 °C, recession of 0.04 per day and the prior 0.25 restrictive-layer conductivity multiplier. The [base project](../../20261215_blackwood_sources/forest/README.md) supplies 586 hillslopes and 306 channels. The climate experiment multiplies each daily precipitation depth by a common factor on every hill and the watershed. An independent check covers all 587 climate files, including dry days, temperatures, storm duration and dimensionless intensity. CLIGEN monthly station metadata is unchanged. The simulation starts on 1 January 1980 every time. Score 1982–85 and reserve 1 January 1986 through 29 September 1992 for comparison. All histories continue through December 1992.

[Daily KGE](flow.csv) on 1,461 training days selects **1.15** from factors of 1 to 1.30 in increments of 0.05. Hold that choice through all sediment fitting. The 2,464 later days have been used in previous investigations, so this is a temporal comparison on a familiar gauge.

| Case | Training KGE | Later KGE | Later bias | Later NSE | Later correlation |
| --- | ---: | ---: | ---: | ---: | ---: |
| Unscaled | 0.550 | 0.567 | −24.1% | 0.565 | 0.764 |
| +15% | 0.605 | 0.700 | −5.7% | 0.511 | 0.731 |

The [water audit](windows.csv) shows later discharge rising from 116.46 to 144.62 million m³ against 153.41 million m³ observed. The later mean was 0.679 m³/s against 0.721 m³/s measured. Cumulative area-weighted precipitation increased from 7,599.5 to 8,739.4 mm during those dates. Added precipitation is an empirical forcing adjustment. This study cannot diagnose a gauge bias.

The [annual peak comparison](peaks.csv) shows the largest training peak rose from 55.23 to 99.26 m³/s on 25 October 1982. The observed peak for that entire water year was 19.45 m³/s on 29 May 1983. On 25 October the simulated daily mean rose from 7.83 to 14.33 m³/s against 3.51 observed. A second October pulse on 23 October 1989 reached 24.02 m³/s against an observed water-year maximum of 3.54 m³/s. The highest daily mean still falls in June 1982 while the gauge maximum falls in February. In the later interval the 6–11 March 1986 mean rose from 3.148 to just 3.194 m³/s against 8.641 observed. The 27 May–17 June 1991 mean rose from 2.605 to 3.406 m³/s against 2.516 observed. Added precipitation slightly improved the March mean and overpredicted the spring melt. The daily comparison uses volume divided by 86,400 seconds throughout.

![Gauge and model hydrographs in October 1982, February and March 1986, and spring 1991, with synchronized sediment series](hydrographs.png)

## Sediment study design

The five settling factors span 0.0001–1 in decades. They cover the transition from weak settling to the original full exposure, informed by the [capacity-only control](../report.md#what-the-controls-isolate). Cross each factor with 10%, 50% and 100% remobilization shares at the original K of 10⁻⁶ and critical shear of 19 Pa. The [equations](../package.md#run-and-calibrate) apply the exposure factor only to settling. For each accepted 600 s interval a fraction of the excess-shear allowance is available to mobilize stored material. Fresh erosion can use the unspent balance. Both sources can settle downstream or in the same reach. Channel soil and channel routing files receive matching K and shear on every reach. Combined outlet discharge includes runoff, lateral flow and baseflow.

In a second grid, cross settling factors 0.01, 0.1 and 1 with 10% and 100% shares at three K and shear combinations. Reduce K to 5 × 10⁻⁸ and 2.5 × 10⁻⁷ at 19 Pa, or increase shear to 50 Pa at K = 10⁻⁶. Also test K = 10⁻⁷ at 10 Pa and K = 4 × 10⁻⁶ at 75 Pa with settling 0.1 and both end shares. This gives 37 storage runs at +15%, plus four unscaled controls, including a replay of the training selection. The K, shear and exposure values are sensitivity ranges, without assumed prior probabilities.

Use the [established gauge events](../../20261214_sediment_calibration/10336660.csv) at USGS 10336660. The 19 training and 17 later event windows are fixed. A hit means total export within ±50% of measured suspended load. The model reports total export including coarse material. For each period take the mean of three errors, each an absolute natural log of the simulated to observed ratio.

1. Median error over observed event masses.
2. Error in total export on all scored days.
3. Error in total export outside observed events.

The third term covers every outside day because both storm false alarms and persistent spring export matter here. It differs from the [earlier no-surface-runoff metric](../../20261215_blackwood_calibration/package.md). Rank storage runs at the selected precipitation by training score alone. Count unmatched simulated windows separately using the gauge's 95th percentile threshold with one day of padding and merging. This threshold and the event definitions are inherited from the full gauge record. The count does not enter selection.

## Why the settings interact

Increasing precipitation 15% raised full-history hillslope sediment from **4,668 to 7,395 t**, about 58%. At full settling and full remobilization priority, hillslope delivery rose from 34.1% to 36.0%. Later export outside gauge events rose from 529 to 792 t against 831 measured. All 17 event loads remained below half of observed. This result changes substantially with the exchange coefficients.

| Training, +15% precipitation and 19 Pa | Remobilization share | During events (t) | Outside (t) |
| --- | ---: | ---: | ---: |
| Gauge | — | 6,583 | 579 |
| Settling 1 | 100% | 1,143 | 832 |
| Settling 1 | 10% | 1,926 | 2,622 |
| Settling 0.1 | 100% | 3,350 | 3,239 |
| Settling 0.1 | 10% | 3,672 | 4,223 |
| Settling 0.01 | 100% | 5,490 | 7,371 |
| Settling 0.01 | 10% | 5,501 | 7,483 |

At full exposure, reducing the remobilization share from 100% to 10% raised fresh erosion over 13 years from 1,847 to 23,625 t. Gross remobilization dropped from 24,403 to 2,625 t. Final bed inventory rose from 5,373 to 21,325 t. Large coarse deposits can repeatedly use up the available shear allowance. Limiting their share allows more fresh, fine material into transport. A small deposit can be exhausted under either setting, so at weak settling the outlet is much less sensitive to the share. There are no bed surveys here to validate the inventory or erosion history.

At 0.01 settling and 100% share, the 3–6 March 1991 prediction reached 107.5 t against 103.8 measured. The 27 May–17 June 1991 window then exported 483.9 t against 57.0 observed. Hillslopes supplied 56.6 t that spring and 427.0 t of the export had a channel origin. The channel contribution is the reason to test lower K and higher critical shear alongside exchange.

## Joint result

The training selection has **settling_factor = 0.1** and **remobilization_share = 0.5**. Keep K at 10⁻⁶ and critical shear at 19 Pa for this fit. The original exposure of 1 and share of 1 remain the general defaults. [Blackwood input](channel_sediment.txt) supplies the two fitted values. All automatic runs in this comparison use hourly HBP 2.1, zero initial loose material and erodible 99.1 channels.

![Streamflow, joint settling and remobilization sensitivity, unmatched discharge of sediment, and event ratios](calibration.png)

| Treatment | Fit hits | Later hits | Later events (t) | Later outside (t) | Later unmatched | Later score |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Gauge | — | — | 6,654.5 | 831.2 | — | — |
| Historical daily, unscaled | 7/19 | 8/17 | 1,370.6 | 5,250.4 | 8 | 0.893 |
| Historical daily, +15% | 4/19 | 8/17 | 1,608.3 | 6,972.2 | 12 | 0.973 |
| Unit coefficients, unscaled | 2/19 | 0/17 | 270.6 | 529.0 | 8 | 1.883 |
| Unit coefficients, +15% | 4/19 | 0/17 | 353.9 | 791.9 | 9 | 1.593 |
| Joint coefficients, unscaled | 3/19 | 2/17 | 819.8 | 2,553.4 | 8 | 1.147 |
| Joint coefficients, +15% | 3/19 | 5/17 | 1,002.6 | 3,596.2 | 8 | 1.145 |
| Event-only fit, +15% | 4/19 | 9/17 | 1,773.0 | 7,793.1 | 11 | 1.021 |

Holding the fitted exchange coefficients fixed, the precipitation increase raised full-history hillslope delivery to the channel network from 4,668 to 7,395 t (+58%). Later event hits rose from two to five. Export outside the later observed windows increased by 1,043 t, more than five times the 183 t gain within those windows. Fitting only the typical event selected a settling factor of 0.01 at the same 50% share, K and shear. Its nine hits came with 7,793 t outside events, over nine times the observed mass.

Changing channel resistance also affected both sets of days. At +15% precipitation, settling 0.1 and 100% share, quartering K reduced later outside export from 3,156 to 1,137 t and lost all five hits. Raising critical shear alone from 19 to 50 Pa lost the same five hits and left 2,071 t outside events. Combining four times the original K with 75 Pa recovered six hits but raised outside export to 4,382 t.

The [scores](scores.csv) rank the joint selection first among storage models in training at 1.079. The daily reference under the same forcing scored 1.362 in training. Later the ranking reversed. Compared with daily under +15%, the selected storage run halved outside export and reduced unmatched windows from 12 to eight. It lost three hits. The [individual event loads](events.csv) show 12 underpredictions, five hits and no overpredictions. The February and March 1986 floods together exported 450.5 t against 5,227.8 t measured. The other 15 events exported 552.1 t against 1,426.8 t measured. On 3–6 March 1991 it exported 54.4 t against 103.8 t measured, barely inside the band.

The [source totals](sources.csv) distinguish original source from release history. Of 3,596 t outside later observed events, 2,864 t originated in channels and 732 t on hillslopes. The eight unmatched windows contain 1,029 t of export against 99 t measured. Five are hillslope-dominated. The three channel-dominated windows account for 709 t of export. Treating all eight as the same type of error obscures the distinction between brief autumn storms and prolonged spring export.

The [full-period balance](balances.csv) in tonnes is 7,394.78 from hillslopes + 13,763.61 fresh erosion = 13,964.01 outlet export + 7,194.39 final stock, subject to rounding. Gross deposition was 19,680.52 t and gross remobilization was 12,486.12 t. Of the outlet load, 3,085.38 t had previously been deposited. **70.77% of hillslope supply reached the outlet**. The [annual class balances](annual.csv) show 5,040.80 t of sand and 2,148.16 t of large aggregates in the final stock. Geometry still has no feedback from deposition. The largest daily export change relative to the +15% daily comparator occurred on 25 October 1982, from 875,368.13 to 728,422.96 kg.

The [three previously flagged reaches](reaches.csv) provide a scale check on that inventory. Using the [same density and mapped dimensions](../report.md#where-storage-accumulates), reach 600 changes from 2.33 m equivalent thickness to 0.53 m. Reaches 605 and 674 end with 0.31 and 0.45 m respectively. These comparisons include both the precipitation and exchange changes. They provide no field validation.

## Parameter stability

The [leave-one-year-out check](stability.csv) kept each complete physical history and omitted a year only from scoring. Omitting 1982 picked a 100% release share at 0.1 settling. Omitting 1984 picked a 10% share at 0.1 settling. Omitting either 1983 or 1985 picked a 10% share at full settling. None changed K or shear and none recovered the full-period winner. The gauge alone provides a weak constraint on release priority. Omit year 0 in the table means all training dates were scored.

The training total for the joint fit is 7,012 t against 7,162 measured. This small aggregate error conceals a deficit of 3,149 t during events and an excess of 2,999 t outside events. This cancellation helps explain why the full-period objective selects a case with only three training hits. The [sensitivity table](stability.csv) also gives rankings for individual terms and for omitting the all-days term.

## Next calibration step

Keep the bed active. Test a precipitation adjustment that separates cold-season snowfall from warm rain using the existing phase partition. Score the annual peaks and the two autumn pulses alongside daily KGE before fitting sediment again. An increase that improves the seasonal volume but worsens the water-year peak error can force the sediment fit to absorb a hydrologic error. Use the observed storm dates and outside-day mass separately in the sediment objective. The 1986 flood deficits and 1991 melt excess have opposite signs.

## Reproduction

Use Rust fa2d8a371cdccb4abfd1366c36e5608a3b18e50b plus this work package. No native Forest edits or new Forest comparison are included. The [initial study](../package.md) describes the pinned openWEPP source and physical checks. Start with the forest-assignment Blackwood project from the [armoring study](../../20261215_channel_armoring/package.md). The project directory must have runs, output and the original daily routed directory.

```sh
bash docs/work-packages/20261215_channel_sediment_storage/calibration/run.sh "$STUDY/black" "$NEW_WORK"
```

The current replay translates the archived positional controls into TOML in scratch. Each trial records both exchange coefficients and its three requested CSVs in [the watershed run file](../../../run-files/v1/watershed.md). Use a fresh directory. The original study used the older controls.

[run.sh](run.sh) builds a release executable. [precip.py](precip.py) regenerates passes, [flow.py](flow.py) selects precipitation and [grid.py](grid.py) stages channel overrides in scratch. [evaluate.py](evaluate.py) checks daily water, peak, class carryover, provenance, original hillslope loads and mass closure. [check.py](check.py) compares individual climate records and independently integrates all five outlet classes over 683,856 intervals for the selection. [replay.py](replay.py) repeats that selection with six workers and three more reported reaches. [sources.py](sources.py) aggregates event origins. [stability.py](stability.py) reranks the training cases. [plot.py](plot.py) generates the two figures. The CSV files record 12 significant digits. The checks read full-precision model files.

The first 18 storage cases used the explicit hourly timing option during development. The remaining runs and selected replay used automatic detection. The unscaled unit-coefficient case reproduced all files from the initial storage trial byte for byte. Interrupted runs were isolated and restarted from 1980. The workspace suite passed 453 tests with three external-fixture tests ignored.

The automatic replay matched all common outlet and network rows byte for byte. All 41 storage runs maintained the daily volume and peak of their forcing-matched controls. The largest absolute daily network flux residual across the sweep was 1.16e-09 kg. Stock continuity and balances by class and origin were checked separately. [Balances](balances.csv) include full-period totals and the date and both masses of each largest daily change. Case names give precipitation percent, settling factor, remobilization share, K multiplier relative to 10⁻⁶, and critical shear in Pa, in that order.
