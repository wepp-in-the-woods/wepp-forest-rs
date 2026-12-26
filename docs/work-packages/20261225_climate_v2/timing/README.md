# Wet-day temperature timing

25 December 2026 · Forest `8aa8888d` · Diagnostic revision 1 · Operator review

[Interactive report](timing.html) · [Scores](scores.csv) · [Paired intervals](paired.csv) ·
[Range study](../localized/README.md) · [Climate v2 package](../package.md)

## Findings

Hourly information improved air temperature more consistently than rain
and snow classification. Keep smoothed ERA5-Land as a benchmark for historical
storms. Retain Daylight and the smoothed weather pair as daily-input controls.
The latter recovers the range and reduces midnight discontinuities while
giving essentially the same pooled accuracy as Daylight.

| Profile | Air MAE °C | Correct of 3,969 | First crossing MAE h | Crossings scored | Midnight change °C |
|---|---:|---:|---:|---:|---:|
| Forest HRTMP | 2.314 | 2,955 | 5.49 | 574 | 2.04 |
| Daylight | 1.567 | 3,111 | 5.36 | 405 | 0.90 |
| Local ±3 h | 1.655 | 3,087 | 5.98 | 666 | 0.90 |
| Open edges | 1.653 | 3,081 | 6.28 | 666 | 1.34 |
| Weather pair | 1.659 | 3,102 | 5.83 | 666 | 0.93 |
| Smooth local | 1.602 | 3,101 | 6.06 | 666 | 0.50 |
| Smooth pair | 1.600 | 3,110 | 5.94 | 666 | 0.48 |
| Historical analogue | 1.774 | 3,140 | 5.99 | 666 | 2.02 |
| ERA5-Land times | 1.519 | 3,128 | 4.84 | 666 | 1.14 |
| ERA5-Land shape | 1.294 | 3,175 | 4.42 | 666 | 1.38 |
| Smooth ERA5-Land | 1.260 | 3,186 | 4.36 | 666 | 0.77 |
| Known times, hindsight | 1.317 | 3,180 | 3.82 | 666 | 1.06 |
| Observed air with H4 | 0 | 3,509 | 0 | 666 | 0.51 |

Relative to Daylight, smoothed ERA5-Land gained 75 correct rain reports
and zero net snow hits. Accuracy rose 1.89 percentage points (paired
95% interval 0.36–3.42). Excluding Burlington as an exploratory influence
check, the gain fell to 0.38 points (−1.31 to 2.05). Temperature MAE
still fell by 0.26 °C (0.15–0.38) outside Burlington. At Tahoe it fell
from 1.55 to 1.19 °C. Tahoe gained 27 rain hits and lost one snow hit.
Its mean low timing error actually grew from 5.57 to 5.79 h. Better
temperatures between extrema can help even when the low is misplaced.

Do not infer snowfall volume or melt from categorical observations.
The smoothed reanalysis improved freezing degree-hour MAE versus Daylight
(3.34 to 2.54 °C·h), while thawing error rose from 12.32 to 12.36 °C·h.
Next, vary observed versus generated precipitation timing separately from
air reconstruction, preserving daily input amounts. Keep production, phase
offsets and Blackwood calibration on hold.

## Methods

[Study code](study.py) · [Hourly source](reanalysis.py) ·
[Selected cells and hashes](era5.txt) · [Shared scoring](../localized/render.py)

Use the [solar experiment](../solar/README.md) controls with the same
2,559 wet days, complete neighbors, station extrema, H4 eligibility,
observed precipitation bins and zero-offset Harder–Pomeroy. All methods
use daily RH endpoints derived from station VPD and temperature extrema.
Air MAE uses 4,748 wet hours with observed air from −3 through +5 °C.
Phase needs a clear report and classifies snow at fraction ≥ 0.5.
Scores use full precision. Chart temperatures use 0.001 °C and fractions
use 0.0001, preserving the side of 0.5. A plotted hour denotes the local
standard bin starting at that hour. Day exports include all methods.

### Daily weather and timing

For each target airport, train on the other five airports in 2015 through
30 December 2020. Use complete positive-range wet days and their adjacent
daily limits. Test in 2021–2025. Excluding 31 December keeps the next-day
predictor inside the training years. The timing candidates reuse the
earlier test years. Results are exploratory. The reanalysis receives
contemporaneous hourly information and can indirectly reflect measurements
through its atmospheric forcing. Known times and observed air use hindsight.

Measure Euclidean distance in units of training standard deviation across
daily midpoint, range, day length, gridMET clearness, RH endpoints as
fractions, log(1 + measured precipitation in mm) and the previous and
following lows and highs relative to today's midpoint. Sum available
positive hourly amounts. Trace and absent amounts contribute zero.
Use the [solar study's date alignment and limitations](../solar/README.md#temperature-design).

* **Analogue** rescales the closest training day's 24 temperatures linearly
  to the target bounds. This preserves a single historical sequence.
* **Weather pair** takes the nearest k days, with k the rounded square root
  of training size, an untuned smoothing choice. Among low and high pairs
  occurring together in that neighborhood, minimize summed absolute hour
  distance to each donor's closest tied low and high. Break ties by donor
  proximity then earlier hours. Apply the original ±3 h cosine correction
  at the selected pair. Either order and endpoints are eligible.
* **Open edges** selects the first Daylight extrema across all 24 bins.
  **Known times** chooses the observed occurrence nearest each original
  interior anchor. Both use the taper, truncated at the other anchor or
  boundary. A boundary anchor gets its full residual.
* **Smooth local** and **Smooth pair** use Daylight as the reference
  trajectory with the original interior or learned pair of anchors.
  Daylight already uses yesterday, today and tomorrow. To avoid inconsistent
  estimates for overlapping three-day windows, solve once per contiguous
  run of eligible wet days. Isolated dates have no midnight penalty.
  This is a retrospective wet-day test. Dry-day joins remain untested.

### Historical benchmark and constrained fit

Use modified [Copernicus ERA5-Land hourly 2 m temperature](https://doi.org/10.24381/cds.e2161bac)
via [Open-Meteo](https://open-meteo.com/en/docs/historical-weather-api)
([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). Use the nearest
cell, no elevation adjustment, UTC data and fixed airport offsets. Match
local bin h to the instant ending that hour. Of 61,416 observations,
61,413 were in the last half of the bin. Use the first grid low and high
hours with the Daylight taper for the times-only comparison. For the
shape comparison rescale the entire grid day to station bounds. Raw grid
bias and daily range are therefore outside this test. No donor was flat.

For all three smooth variants, fix the selected anchor values and constrain
each hour to its own daily interval. Given reference temperatures b, minimize

```text
½ Σ (Tᵢ − bᵢ)² + ½ Σ (Tᵢ₊₁ − Tᵢ)²
```

Use equal weights as an untuned baseline on hourly samples. The second
sum links neighboring hours including 1,210 consecutive wet-day joins.
The reanalysis variant uses the rescaled grid curve and its own anchors.
Projected gradient steps of 1/5 converge because the path difference
operator gives Hessian eigenvalues in [1, 5]. Stop when the maximum update
is below 10⁻¹² °C, failing after 200 steps. Verify daily bounds to 10⁻¹² °C.

### Reading timing and uncertainty

Use the first predicted extreme against the nearest same-day occurrence
among tied observations, without wrapping midnight. A second tied value
may precede a forced anchor. The table scores the resulting curve.
Order requires all observed lows before all highs or vice versa, leaving
2,376 days including 1,082 with highs first. On 725 days at least one
extreme occurred exclusively at 00 or 23. First crossing compares the
first change of the ≤ 0 °C indicator in either direction on days when
both curves cross. It does not require the same direction or count
multiple crossings. Interpret alongside omissions and freezing hours.

[Paired differences](paired.csv) are candidate minus control. Reuse the
[month bootstrap](../solar/paired.py) with 10,000 draws, resampling whole
year-month blocks across airports together. Intervals condition on fitted
models and available stations. They omit training, instrument and grid
uncertainty. No multiple-comparison correction was applied.

## Reproduction

Run the airport step of the [solar recipe](../solar/README.md#reproduction)
from the root through `temperature.py` using its `tmp` and `run_study`.
Verify the airport input and temperature files against that study.
The timing script caches the six hourly JSON responses in scratch.
The last six log lines list station, requested lat/lon, returned lat/lon
and SHA-256 of hourly °C as little-endian float64 from 1 January 2021
through 1 January 2026 inclusive, UTC. Review any source revisions first.

```sh
set -e
p=docs/work-packages/20261225_climate_v2
run_study "$p/timing/study.py" "$tmp" > "$tmp/timing.log"
head -18 "$tmp/timing.log" | tail -12 | diff - "$p/solar/air_inputs.txt"
tail -6 "$tmp/timing.log" | diff - "$p/timing/era5.txt"
run_study "$p/timing/render_report.py" "$tmp"
git diff --exit-code -- "$p/timing/scores.csv" "$p/timing/paired.csv" "$p/timing/timing.html"
```

Four controls are checked against archived scores for each station and the
pooled sample. The report uses the original study's chart code and styles.

A cached replay reproduced both CSVs and the embedded payload byte for
byte. The earlier report's embedded observations, predictions and scores
matched revision 2 byte for byte. Both reports passed local Chrome checks
at 345, 390 and 1,376 px across standalone offline and Pages views, including
hour navigation, series selection, station filters and CSV downloads.
