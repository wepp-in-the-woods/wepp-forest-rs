# N2 · Radiation from supplied weather

26 December 2026 · [Package](../package.md) · [Interactive comparison](../reflectivity/radiation.html#history) · [Separate albedo experiment](../reflectivity/README.md)

**Carry the hourly Dilley–Unsworth estimate with daily dew point into
opt-in verification.** Keep 0.50 as the fixed albedo reference. The new
longwave calculation reduced survey SWE error in all 18 Col de Porte
winters. It underestimates incoming radiation during precipitation at
both stations. The Swiss site also challenges the albedo assumption.

Forest radiation `1d99fd99`, column `435a325b`, archived Col de Porte
comparison `07c65f88`. The new code runs only in tests and manual
harnesses. No CLI, production dispatch, calibration or watershed changes.

## Does it reproduce the flux?

[Hourly errors by weather](radiation.csv) · [Individual years](years.csv) · [Solar absorption](absorption.csv)

Mean absolute errors and signed biases in W/m² for hours with observed
positive snow depth and available longwave. Bias is estimate minus record.
The empirical comparison expresses Forest net longwave as equivalent
incoming flux at a freezing surface, adding σK⁴ with K = 273.15 K.

| Forcing | Col de Porte MAE | Bias | Weissfluhjoch MAE | Bias |
|---|---:|---:|---:|---:|
| Empirical with smoothed daily air | 30.98 | +27.24 | 30.64 | +14.81 |
| Estimated, daily dew point | 20.82 | +1.76 | 26.81 | −7.95 |
| Estimated, RH extrema | 20.99 | +1.90 | 27.05 | −7.84 |
| Estimated, station hourly air and dew | 19.89 | +0.87 | 26.49 | −7.73 |
| Reconstructed incoming sunlight | 45.34 | +0.30 | 76.00 | +0.34 |

The daily dew point estimate improved on the empirical comparison
in 18 of 18 French and 17 of 18 Swiss years with snow records.
Swiss 2013 regressed from 29.98 to 30.23 W/m². On 66,370 French
and 142,207 Swiss snow hours, averaging masks a weather dependence.

| Hourly longwave bias | Col de Porte | Weissfluhjoch |
|---|---:|---:|
| Dry night | +9.48 | +3.17 |
| Dry daylight | +10.71 | +5.20 |
| Precipitation | −16.49 | −38.50 |
| Rain including mixed | −17.71 | Phase unavailable |
| December–February | +3.88 | −8.81 |
| March–May | −1.02 | −15.25 |

Dry requires 24 hours without precipitation ending at the sample.
Night requires zero incoming sunlight, daylight above 20 W/m². Wet
hours have positive precipitation. Keep dim hours in the overall sample.
An inferred daily cloud fraction cannot identify when a storm arrives.
Aggregation also hides shortwave timing errors despite matching daily
energy. The Swiss automatic depth sometimes remains near 2 cm in summer.
Treat positive depth as a screen with uncertainty. See the
[depth sensitivity](../reflectivity/README.md#transfer).

## What survives coupling?

[All ten histories in both precisions](pack.csv) · [Winter results](winters.csv) · [Paired changes](intervals.csv) · [Balances](balances.csv)

Every run advances the same single layer through 103,968 Col de Porte
hours, using archived hourly rain and snow, fresh density 100 kg/m³,
creep multiplier 1, immediate drainage, no cover and **fixed albedo 0.50**.
Start bare at the archived start of each winter. Use all 297 noon pits,
103,605 hourly depths including zero, and 58,440 hours with measured
snow and both collectors. MAE compares each value with the matching
observation. D uses distributed precision, S uses standard precision.
These are isolated columns without routing or soil feedback.

| D treatment | SWE MAE mm | SWE bias mm | Depth MAE m | 5 m² drainage MAE mm/h |
|---|---:|---:|---:|---:|
| Hourly station weather and both recorded fluxes | 82.11 | −77.84 | 0.106 | 0.316 |
| Estimate only incoming longwave | 76.31 | −70.04 | 0.110 | 0.317 |
| Redistribute only sunlight | 76.54 | −71.44 | 0.102 | 0.312 |
| Estimate both fluxes with hourly weather | 67.69 | −59.37 | 0.104 | 0.314 |
| Daily weather, recorded longwave | 67.42 | −56.23 | 0.106 | 0.311 |
| Daily weather, empirical net longwave | 169.88 | −169.13 | 0.197 | 0.345 |
| Daily weather, estimated with daily dew point | 63.33 | −46.26 | 0.115 | 0.315 |
| Daily weather, estimated with RH extrema | 63.90 | −47.30 | 0.115 | 0.315 |
| Hourly station air, otherwise daily, daily dew point | 59.46 | −40.43 | 0.115 | 0.312 |
| Hourly station air, otherwise daily, RH extrema | 59.87 | −41.33 | 0.115 | 0.312 |

The last six rows use the same redistributed sunlight. The empirical
row switches only the longwave law, including its temperature derivative.
It differs from [N1](../n1/README.md) which used hourly meteorology
and Forest's empirical shortwave conversion. N1's 46.86 mm combined
benchmark used measured albedo where available and observed snow cover.

* Daily dew point reduced pit MAE by 106.55 mm relative to empirical
  longwave. The paired 95% winter bootstrap interval for the reduction
  was 83.30–127.64 mm. Against measured longwave under the same daily
  weather, the reduction was 4.09 mm with an interval of −7.30 to
  +16.34 mm. The smaller error cannot establish better forcing.
  Resample 18 paired winters 10,000 times with seed 20261226, pooling
  pit errors by count. This excludes instrument bias and site transfer.
* Mean survey SWE was 211.0 versus 257.2 mm observed. The largest miss
  was 43.26 versus 638 mm on 28 April 1999 at noon. Hourly depth bias
  was **+2.8 cm** despite the mass deficit. On observed sunlit snow
  with reflectivity available, fixed albedo added 32.35 W/m² of
  absorption at Col de Porte. Redistributing sunlight reduced this by
  8.58 W/m² on that sample. Incoming longwave added 6.22 W/m².
  Low wet-hour longwave can also offset excess absorption.
* Winter drainage MAE fell from 0.204 to 0.154 mm/h. Spring changed
  little, 0.585 to 0.584. Across the same [308 rain episodes](../../20261223_blackwood_snow/coupled/events.csv)
  the mean hourly peak was 2.78 versus 1.97 mm/h observed. Mean total
  was 19.62 versus 23.34 mm and the final 24 hours supplied 5.17
  versus 8.24 mm. Early delivery remains a concern. See the
  [support and uncertainty](../../20261223_blackwood_snow/coupled/README.md#observations-and-uncertainty).
* D daily dew point received 11,257.010 mm rain and 11,153.064 mm snow,
  melted 11,655.344 mm, refroze 502.280 mm and delivered 22,410.074 mm.
  Every treatment finished each winter bare. D and S pit MAEs differed
  by at most 0.000045 mm. Maximum absolute closure residuals follow
  in mm water and mm melt equivalent. Use [N1 accounting](../n1/README.md#heat-accounting)
  for signed atmospheric and rain heat, exported excess and stored cold.

| Precision | Hour water / heat | Event water / heat | Winter water / heat |
|---|---|---|---|
| D | 1.89e−13 / 1.11e−14 | 9.59e−13 / 3.33e−14 | 3.41e−12 / 6.24e−13 |
| S | 2.99e−5 / 1.30e−6 | 2.38e−4 / 2.42e−6 | 8.87e−4 / 1.52e−5 |

## Forcing contract for N3

[Estimator](../../../../src/continuous/snow_radiation.rs) adapted from
[openWEPP 9a640496](https://github.com/rogerlew/openWEPP/blob/9a640496cc37feec3a2f3ca8e6b50f9ef5c566cb/crates/openwepp-meteorology/src/surface_energy.rs#L306-L357).
See [Flerchinger et al. (2009)](https://agupubs.onlinelibrary.wiley.com/doi/full/10.1029/2008WR007394)
for a multi-site comparison of clear-sky and cloud algorithms.

1. Use SUNMAP daily horizontal extraterrestrial energy as the denominator
   of the supplied horizontal solar fraction r. Cloudiness is
   `clamp((0.80 − r) / 0.65, 0, 1)` all day and night. Distribute
   SUNMAP terrain-adjusted daily energy across normalized RADCUR weights
   for hours 1–24, even on days with little temperature range. The
   estimator returns no result for unusable potential or weights,
   or invalid slope energy. N3 must surface unsupported geometry with
   day and location, including polar night. No measured fallback.
2. For air temperature T in kelvin use the column's 273.15 K conversion
   and σ. Get water vapor pressure e in kPa from the existing liquid
   saturation curve at dew point limited to air temperature. Dilley
   clear flux is `59.38 + 113.7 (T / 273.16)^6 + 96.96 √(4650 e / (25 T))`.
   Mix toward σT⁴ with weight 0.84 times cloudiness. Use the Forest
   uncovered fraction directly as sky view. Covered area receives no
   sunlight and emits at air temperature. This simplifies the donor's
   canopy law. Neither forest cover nor slope timing has field validation
   here. The column applies albedo once and subtracts outgoing longwave.
3. Text and daily Parquet use the selected air reconstruction. Honor
   embedded hourly air in v3. Use daily scalar dew point for longwave,
   the existing wind term and rain heat, retaining the original dew
   point in the latter two. Use daily wind speed. Cloudiness affects
   radiation alone. Keep phase on the [existing receiving-hour contract](../../../run-files/v1/README.md#hourly-humidity-for-precipitation-phase)
   with scalar text dew point or v2/v3 RH or VPD pairs for H–P.
   No phase changes in these replays. H4 for longwave was diagnostic.
   VPD reconstruction for heat was outside this comparison. Keep ET
   and frost forcing unchanged.

## Data and reproduction

Use the [N1 archive recipe](../n1/README.md#reproduce) through the
coupled checks to set `src` and `archive`. The local SHA-256 of
`observed.parquet` was `ac85131ad33fd1f44449d1e3697a2b132f95eef8d5238199cdddd32dc26a53ab`.
Raw inputs pass the [pinned digest checks](../../20261223_blackwood_snow/outflow/sources.py).

* Col de Porte, 45.30° N, 10 November 1993 to 11 June 2011, uses the
  archived station timestamps, phase and collector conversions.
  Data adapted from [Morin et al. (2012)](https://doi.pangaea.de/10.1594/PANGAEA.774249),
  [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/).
* [WSL Institute for Snow and Avalanche Research SLF (2017), Weissfluhjoch](https://doi.org/10.16904/1.7),
  [ODbL](https://opendatacommons.org/licenses/odbl/1-0/) and
  [DbCL](https://opendatacommons.org/licenses/dbcl/1-0/), 46.82962° N,
  2,540 m, 2 September 1996 to 10 July 2017, UTC+1. Sum precipitation
  and average fluxes over the half hour and following full hour.
  Use whole-hour air, wind, RH and depth. Limit RH to saturation and
  exclude nonpositive RH. Require complete input days, leaving 181,512
  hours, one without longwave. Group August–July by ending year.
  Treat processed fluxes as archive references with possible infilling.
  No archived hourly phase split supports a matched pack replay there.

Construct daily surrogates from station extrema of air and RH, mean
wind and dew point, total sunlight and precipitation. Any precipitation
marks a wet day. Preserve local dates and gaps. Use the actual smoothed
air routines and flat, open sites. The comparison tests information
loss in aggregation. It cannot establish basin weather accuracy.
The [weather driver](weather.rs) and [analysis](weather.py) verify
daily solar energy, air extrema and the independent emissivity form.
The [column harness](replay_pack.py) checks identical histories after
removing all fields except the supplied forcing and calendar.

```sh
n=docs/work-packages/20261226_hourly_snowpack
work=$(mktemp -d)
.venv/bin/python -B "$n/n2/weather.py" "$src" "$archive" "$work"
.venv/bin/python -B "$n/n2/replay_pack.py" "$work"
for f in radiation years absorption pack winters intervals balances
do
    cmp "$work/$f.csv" "$n/n2/$f.csv"
done
```

Both local archive copies reproduced all seven tables exactly in about
14 s each. Keep this manual. The two focused radiation tests took
0.19 s including Cargo and guard the clear and overcast bounds, cover
and slope energy. Formatting passed. The locked workspace suite passed
706 tests with 5 ignored in 51 s. The locked release build passed.
