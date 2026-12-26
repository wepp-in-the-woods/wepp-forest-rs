# What changes when the snowpack responds to measured radiation?

26 December 2026 · Blackwood S14 · Experimental Forest tree `e00c9bad` · Col de Porte column `b1ca340a` · Whole-pack calculation `8081b598` · French Alps, winters 1993–94 through 2010–11

[Interactive winters and storms](coupled.html) · [Blackwood package](../package.md) · [Earlier radiation audit](../radiation/README.md) · [Station control](../col_de_porte/README.md)

**Measured incoming longwave made the largest individual difference.**
Adding measured solar absorption as well reduced mean absolute error
(MAE) in snow water equivalent (SWE) by 74% from the control. All 18
winters improved. This recovers much of the missing spring snow
without changing rain or snowfall. It also exposes two different
problems. The layer becomes too cold compared with buried sensors,
and storms still deliver water too rapidly.

The solar trials depend on observed snow cover and reflectivity.
This is a diagnostic at one open plot. A Blackwood forecast would
need radiation inputs and a way to predict albedo. Keep the single
layer for the next experiment. Hold adoption, fitting and basin runs.
Production defaults and S12 settings, including Blackwood precipitation
×1.20, remain unchanged. The French station uses its own recorded
precipitation with no scaling.

## Storage and timing

[Storage scores](storage.csv) · [Every survey](surveys.csv) · [Winter scores](seasons.csv) · [Paired differences](paired.csv) · [Density](density.csv)

Each column after mean SWE is an MAE. The mean at 297 manual surveys
was 257.25 mm observed. The counter supplies 2,248 daily values.
Hourly depth includes zeros at the station, 103,605 comparisons.

| Calculation | Mean pit-date SWE, mm | Pit SWE, mm | Counter SWE, mm | Depth, m | First bare noon, days |
|---|---:|---:|---:|---:|---:|
| Control | 75.88 | 181.97 | 98.61 | 0.218 | 41.71 |
| Longwave | 172.87 | 87.89 | 60.27 | 0.111 | 18.12 |
| Solar | 135.45 | 123.16 | 71.28 | 0.132 | 25.71 |
| Both | 245.21 | 46.86 | 31.13 | 0.120 | 7.35 |

* The combined reduction in pit MAE was 135.11 mm (95% interval
  109.68–160.06). Relative to longwave alone it was 41.03 mm
  (27.41–55.15), improving 17 of 18 winters. Effects interact.
  Combined SWE minus the two single changes plus control averaged
  +12.77 mm at the surveys. The amount and temperature of snow
  available for later exchanges change with each treatment.
* Starting at the date of maximum observed noon depth, compare the
  first noon with zero snow in each series. Use the 17 winters with
  dates in all five series. Combined disappearance averaged 5.82 days
  early. In 1994 the combined run still held 7.42 mm at the last
  weather hour on 10 May. It contributes to storage scores only where
  observations exist. This timing measure allows later snowfall.
* On **24 March 2006** the pit held 425 mm. The four runs in table
  order held 25.18, 291.82, 271.90 and 404.32 mm. Observations and
  the combined run reached bare ground on 24 April. The control did
  so on 26 March. In 2007 the combined run was still 24 days early.
  Its largest pit error was on 5 May 1999, with 189.38 mm against 482.
* **Depth can look right for the wrong reason.** On 213 surveys with
  positive pit depth and ice in every run, the combined mean SWE was
  255.55 mm against 261.95, but depth was 0.972 m against 0.866.
  Total SWE divided by total depth gives 263 versus 303 kg/m³. The
  low predicted density helps offset missing mass in the longwave
  run. Its lower hourly depth MAE alone would be misleading.

[Successive pit balances](pits.csv) compare the change between noon
surveys within a winter. Sum forcing and outflow after the first noon
through the second. Across 279 intervals the MAE of SWE change fell
from 43.46 to 24.52 mm. Between 26 January and 2 February 2006 the
control released 51.16 mm and both changes together released zero.
The collectors recorded 4.2 and 3.0 mm and precipitation minus the
surveyed change gives 6.0 mm. On 15–24 March the same calculation
gives **−11.33 mm** although the collectors recorded 15.8 and 51.5 mm.
Model release fell from 145.32 to 47.77 mm. A negative residual warns
against interpreting pit differences as exact drainage. Survey timing,
spatial variability, lateral water, vapor exchange and precipitation
error can all affect the comparison.

## Night cooling and the next day

[Temperature samples](temperature.csv) · [Dawn states](dawns.csv) · [Following 24 hours](following.csv)

At 4,680 dry nighttime hours from 16 winters, both instruments had
usable readings and every calculation retained ice. The surface
averaged −9.49 °C and the buried probes −0.83 °C. The control,
longwave, solar and combined layer temperatures averaged −3.75,
−4.73, −3.77 and −5.88 °C. Surface MAE fell from 5.86 to 4.11 °C.
**Interior MAE increased from 3.12 to 5.05 °C.** A single temperature
cannot represent this gradient. Neither the surface nor the probe
average directly measures bulk heat content.

Night has zero sunlight. Dry means no precipitation for the 24 hours
ending at the current label. Apply the [surface screen](../radiation/heat.py)
at or below freezing, excluding the two previously flagged extremes.
Use the arithmetic mean of probes more than 1 cm above ground with
more than 10 cm snow overhead, at least one in each half of the
pack and none above 0.2 °C. The joint comparison holds timestamps
fixed. Separate scores also show how many hours each run retained ice.

Use the first hour above 20 W/m² incoming sunlight each day with
the dry history and another 24 hours including that hour free of
precipitation, with measured snow and both collectors throughout.
Of 972 windows, 601 began with ice in all runs. Mean energy needed
to warm the ice to freezing rose from 3.39 to 10.39 mm of melt
equivalent. Mean melt over the following 24 hours fell from 6.59
to 1.26 mm. The larger collector averaged 1.45 mm. The model releases
all melt during these dry windows. Collected water can include earlier
melt. The windows can overlap and begin with different masses of ice.
Agreement here alone cannot validate the modeled cooling rate.

## Drainage and storms

[Hourly and daily scores](flow.csv) · [Event histories](events.csv) · [Storm scores](storms.csv)

Require positive observed depth and both collectors, retaining
modeled zeros. Over 58,440 hours the combined run reduced MAE
from 0.351 to 0.258 mm/h at the 5 m² collector and from 0.354 to
0.253 at 1 m². Improvements held in 16 and 15 of 16 paired winters
respectively. On 2,360 complete snow days the larger collector's MAE
fell from 6.13 to 2.84 mm/day. Hours ending bare fell from 18,892
to 1,810.

| Mean rate, mm/h | 5 m² | Control | Both |
|---|---:|---:|---:|
| December–February | 0.127 | 0.198 | 0.102 |
| March–May | 0.446 | 0.280 | 0.421 |
| All observed snow hours with both collectors | 0.251 | 0.234 | 0.225 |

The improved spring and hourly scores coexist with a larger overall
volume shortfall on this sample. Over 3,588 dry hours with at least
two eligible probes all below −0.2 °C, the larger collector never
reached 0.4 mm/h. The four calculations reached it 323, 52, 129 and
1 times. Small flows still matter. The larger collector accumulated
107.2 mm in these hours and the combined run only 1.28. These screens
are for reporting only.

| Event mean | Events | 5 m² | Control | Both |
|---|---:|---:|---:|---:|
| Total, mm | 308 | 23.34 | 19.81 | 21.93 |
| Final 24 hours, mm | 308 | 8.24 | 4.30 | 5.29 |
| Peak, mm/h | 308 | 1.97 | 3.05 | 2.99 |
| First active, h | 93 | 8.40 | 2.95 | 3.90 |
| Flow-weighted time, h | 260 | 20.10 | 15.46 | 16.58 |
| First peak, h | 260 | 15.47 | 14.53 | 15.45 |

Separate rain episodes by 24 hours without rain. Require continuous
observation support from 24 hours before first rain through 24 hours
after last rain. Score from first rain at hour zero, including the
last 24 hours. Snow can fall during the gaps. First activity requires
all four runs and both collectors below 0.4 mm/h one hour before onset
and reaching it during the event. Time of first maximum and center
of flow require positive volume in all six series. These timing subsets
differ from the earlier study because the calculations in the comparison
changed. Mean peak time agrees closely but individual timing MAE remains
6.05 hours. The 1 m² collector gives a mean peak of 2.12 mm/h.

Of 163 events with positive prior-day counter SWE, the four prior-day
mean predictions were within 10% in 2, 19, 8 and 56 events. On those
56 dates selected for the combined case, its mean peak was still 2.11
against 1.55 mm/h. Flow-weighted time was 19.52 against 21.69 hours
on the 45 events with common positive flow. This selection favors the
combined run and cannot equalize the starting temperature or mass.
Later melt can contribute to the last day. The peak and tail errors
warrant a separate look at liquid transit before fitting a delay.

## Experimental contract

[Runner](run.rs) · [Weather and replay](simulate.py) · [Scoring](measure.py) · [Checks](checks.py)

Use the archived whole-pack history first. Every one of the 14
control fields matched the previous run at every one of 103,968
hours. All four runs start bare each winter and progress continuously
through every complete day on the [original station clock](../col_de_porte/README.md#observations-and-clock).
No summer bridging, resets at events or observed stock substitutions.
Hold air, dew point, wind, reported rain and snow, rain heat, initial
fresh snow density (100 kg/m³), creep law and release rules fixed.
The radiation changes feed back into temperature, settling and phase
change. The paired S and D modes exercise standard and distributed
water precision in this isolated column. Neither routes a watershed.

The [control](../col_de_porte/column.rs) uses the empirical Forest
radiation terms. With incoming sunlight S, daily cloud fraction N,
air temperature A and modeled layer temperature T in °C, fluxes
positive into snow in W/m² are approximately

    shortwave = 0.514029452 S
    longwave  = 4.410604 (A − T) − 82.331278 (1 − N)

Retain the original single-precision weather arithmetic. Add the
following differences to the intercept and adjust the longwave slope
where applicable. The original wind response remains active.

* **Solar** replaces shortwave by (1 − albedo) S where measured
  depth is positive and albedo available. These 21,561 hours cover
  94.01% of incident solar energy over observed snow. Use the control
  term elsewhere, including modeled snow after observations reach
  bare ground. The previous reflection sensitivity changed only
  albedo. This one also replaces the empirical conversion factor.
* **Longwave** uses measured incoming longwave L and unit emissivity.
  For outgoing flux linearize around K = 273.15 K. Net flux becomes
  L − σK⁴ − 4σK³T, with σ = 5.670374419 × 10⁻⁸ W m⁻² K⁻⁴.
  Outgoing emission responds to the simulated layer. The measured
  surface temperature is reserved for evaluation.
* **Both** applies the two substitutions together. No tuning or
  measured melt input. At subfreezing temperatures the
  [phase calculation](../enthalpy/phase.rs) integrates the linear
  energy law C dT/dt = q − kT analytically. Here C is ice mass times
  2.1/333.4 in melt-equivalent units per kelvin, q is atmospheric
  input at freezing and k is the loss per degree. The exponential
  solution gives time to freezing. At 0 °C, freeze available liquid
  before cooling further or melt ice before discarding excess heat.
  Rain on bare ground passes through. No liquid carries into the
  next hour. No fitted temperature or discharge gate enters the model.

## Conservation and numerical checks

[Winter balances](balance.csv) · [Exchange by weather](energy.csv) · [Precision and convergence](numerics.csv)

Check each hour in mm water and mm melt equivalent. Change in ice
equals snowfall plus refreezing minus melt. Liquid delivered equals
rain plus melt minus refreezing. Independently recover ice from
cumulative precipitation less delivery. Signed sensible energy change
equals fresh snow sensible heat plus rain latent and sensible inputs
plus accepted atmospheric exchange less exported liquid latent heat
and excess mixing heat. Unused atmospheric potential is already
excluded. Integrate sunlight, longwave and wind over actual ice
exposure, including partial hours. The components recover the exchange
to within 10⁻¹¹ mm hourly.

* Of 22,410.074 mm supplied across the 18 records, the combined run
  released 22,402.650 mm and ended with 7.424 mm summed terminal SWE.
  It melted 11,454.868 mm and refroze 309.228 mm. The control released
  all 22,410.074 mm. The timing change dominates. Although the solar
  treatment reduced absorption at fixed weather on average, the
  combined snowpack remained exposed for 65,892 hours against 46,069.
  Its integrated solar gain increased. The empirical wind term also
  changed from −1,312 to +4,931 mm as temperature and exposure changed.
  That compensation lacks independent turbulent flux validation.
* Across the four main runs maximum hourly water and heat residuals
  were below 1.61 × 10⁻¹³ and 1.12 × 10⁻¹⁴ mm in D, below 2.98 × 10⁻⁵
  and 9.70 × 10⁻⁷ mm in S. Maximum absolute winter water residual in
  S was 0.001108 mm. The largest D versus S stock difference occurred
  on 7 May 1999 at 11:00 in the combined run, 115.865185 versus
  115.866438 mm. Neither mode changed any ice presence decision.
* Integrating the fourth power on the combined linear trajectory gives
  0.80 W/m² mean excess heating from the tangent over exposed hours.
  The 569 mm integrated equivalent cannot be added directly to melt.
  To check feedback, replay the two longwave histories using chords
  of σ(K + T)⁴ at 0.25 and 0.0625 K increments along the temperature
  response. Solve each chord analytically and preserve phase crossings.
  The largest coarse-to-fine SWE difference was 0.0031 mm. This is
  a convergence check. The fine solution still uses interpolation.
* Linear to fine pit MAE changed from 87.89 to 87.20 mm for longwave
  and 46.86 to 46.92 for both. Maximum stock differences were 6.56
  and 2.38 mm respectively. In the combined case on 18 April 2010
  at 13:00 the linear run released 1.02 mm and the fine run 2.33.
  Despite such hourly differences, mean storm peak moved only from
  2.987 to 2.985 mm/h. The remaining peak bias is much larger.

## Observations and uncertainty

Data adapted from Morin et al. (2012), [Col de Porte, PANGAEA](https://doi.pangaea.de/10.1594/PANGAEA.774249),
under [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/).
See the [instrument and processing paper](https://essd.copernicus.org/articles/4/13/2012/essd-4-13-2012.pdf),
[source hashes](../outflow/sources.py) and [collector unit check](../outflow/README.md#data-and-clock-contract).
Retain the archive's interpreted rain and snowfall, use central pits
at noon, compare counter observations to 24-hour mean stocks and
divide the hourly 1 and 5 m² collector fields by 24 and 25 respectively
to match daily totals. The counter depends on survey calibration
and has roughly 10% uncertainty. The 10% selection above illustrates
sensitivity to prior snow. It does not establish equivalent snowpacks.

Resample paired winters with replacement 10,000 times using seed
20261226. Pool absolute errors and support within each resample and
report the 2.5th and 97.5th percentiles of the change. This measures
variation across winters. It excludes site transfer, shared errors in
weather and radiation, and measurement biases. The earlier
[flux sensitivity](../radiation/README.md) tested measurement uncertainty
on fixed histories. Those bounds do not propagate through this replay.

## Next experiment for review

**Subsequent decision, 26 December 2026.** Defer the following proposal.
First [implement the single layer](../../20261226_hourly_snowpack/package.md)
and assess the frozen candidate across [more stations and multiple watersheds](../../20261226_hourly_snowpack/qualification.md).

Keep one persistent ice layer. Under the same combined radiation
inputs, test the [existing conductive surface calculation](../conduction/README.md)
against the whole-pack calculation. Compare the surface temperature
to the observed skin and the layer to the probes on the same hours.
Check that a warmer interior preserves the pit and spring gains
without restoring false cold-day releases. Keep the drainage rule
fixed. Follow with a separate diagnosis of storm onset and recession
at similar starting SWE. Hold density and travel-time fitting until
those checks distinguish excess heat from premature water delivery.

## Reproduction

From the repository root use the [project environment](../../../python.md).
Reuse the verified source directory and existing station history when
available. The first two Python commands rebuild those inputs from
scratch. Only the French record enters this study.

```sh
b=docs/work-packages/20261223_blackwood_snow
c="$b/coupled"
src=$(mktemp -d)
history=$(mktemp -d)
work=$(mktemp -d)
.venv/bin/python -B "$b/outflow/sources.py" "$src"
.venv/bin/python -B "$b/col_de_porte/replay.py" "$src" "$history"
.venv/bin/python -B "$c/simulate.py" "$history" "$work"
.venv/bin/python -B "$c/measure.py" "$src" "$work"
.venv/bin/python -B "$c/checks.py" "$src" "$work"
.venv/bin/python -B "$c/render.py" "$work"
uv run --offline --no-project --with playwright python -B "$c/browser.py"
```

Two independent verified copies of the inputs produced identical
copies of all 15 CSV tables. The runner compiles the station definitions
and experiment entry point in scratch. The report embeds hourly
values rounded to four decimal places. Daily graphs use noon stocks
and 24-hour water totals. Scores use the original precision. The
browser needs DecompressionStream. Pass a served report URL after
the browser script to repeat the offline checks under the
[Pages prefix](../../20261223_pages_viewer/package.md).
