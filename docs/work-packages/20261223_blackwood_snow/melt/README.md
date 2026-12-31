# Blackwood hourly melt and release

25 December 2026 · S14 station diagnostic · Water years 2003–2025

[Interactive report](melt.html) · [Blackwood package](../package.md) · [Continuous surface experiment](../surface/README.md)

**Keep the single layer. Test how it warms before changing storage or fitting another threshold.**
Over 673 dry spells the archived pack released 22.31 mm on average, compared
with a measured SWE loss of 11.65 mm. An hourly calculation that lets the
ice cool and warm before it melts lowered the mean release to 17.66 mm.
It reduced the mean absolute error (MAE) in all four station samples.
The remaining winter excess and a new May shortfall matter for adoption.

## Where did the water go?

These are the dry portions of the [previous sequences](../surface/events.csv),
2,567 station-days or 61,608 hours. Each follows one or more days of
gauge precipitation, measured SWE gain and modeled snowfall. Both gauge
and model have zero precipitation over the dry portion. The sample
conditions on snow presence and excludes later days after control
exhaustion. Keep those dates for all comparisons, including bare days in
alternative histories. These estimates cannot represent all melt days.

The primary control is the [load experiment](../load/README.md) at
`7fae5eef` using experimental Forest `f0766a25` and CLIGEN `b63800b`.
Ward Creek #3 (848), Tahoe City Cross (809), Rubicon #2 (724) and Palisades
Tahoe (784) use level, one-OFE plots with continuous 1980–2025 histories.
Keep S12 gridMET precipitation ×1.20, smoothed daily air, H4 humidity,
hourly Harder–Pomeroy (H–P) with zero offset, cover 0.90 and fresh snow
at 100 kg/m³. The pack has one bulk ice temperature, load-dependent
compaction and immediate drainage. Use distributed hydrology for the
estimates and standard for paired verification.

* Mean entering SWE was 462.42 mm, already 9.18 mm below the pillow.
  For the 360 spells starting at or below observed storage the trial
  still improved MAE by 2.09 mm.
* With no rain or snow, opening SWE minus closing SWE equals pack
  release. Release equals melt plus opening liquid minus closing liquid.
  Both liquid stocks are zero for immediate drainage. Ice was available
  through every primary hour. Hence every positive melt amount became
  immediate liquid input to the soil. There is no routing calculation here.
* The [pore storage alternative](../storage/README.md) retained up to 1%
  of pore volume. It melted 22.31 mm and released 22.77 mm on average
  as liquid carried in from previous hours also drained. Simply adding
  that capacity did little to suppress dry loss.
* Legacy RST at −1.5 °C entered with only 205.28 mm on average. The
  same potential yielded 17.32 mm of release because some packs ran out.
  Its smaller loss reflects missing winter stock. Embedded hourly air
  with H–P yielded 20.83 mm. Both comparisons include earlier changes
  in phase and mass. See the [matched controls](controls.csv).

## Which hours dominate?

The [reconstruction](melt_trace.py) evaluates the dry MELT terms at
freezing in double precision. The signed sum is an empirical melt
equivalent, in mm of water per hour. The rain term vanishes. On hours
that actually melted, the contributions averaged over all spells were
+5.61 mm solar, +10.20 mm air, −2.33 mm cloud loss, −4.38 mm forced
wind and dew point, and +13.21 mm sheltered air. These terms share
inputs and cannot identify independent measured heat fluxes.

The archived calculation disables melt when (Tmin + Tmax)/2 is below
0 °C. This suppressed 3,071 positive hours out of 22,896 disabled hours,
or 1.17 mm per spell. During 38,712 enabled hours it kept 23,511 positive
sums and discarded 8.48 mm per spell of negative supply. Of the positive
hours, 15,102 had tracked pre-melt ice below 0 °C. They delivered
9,482.22 of 15,014.76 mm across the sample (63.15%). That temperature
controls settling alone. A cold bulk mean can coexist with surface melt,
so the coincidence is evidence for a test of heat storage.

The largest error occurred at **Ward Creek, 8 January–13 February 2022**.
The pillow gained 10.16 mm in 888 dry hours. The control released
176.13 mm, all with cold tracked ice. The trial released 76.71 mm.
The same start date gave losses of 66.04, 233.11 and 164.85 mm at
Tahoe City Cross for the pillow, archive and trial respectively.
The improvement survives exclusion of water year 2022.

## What changes the answer?

[Spell totals](events.csv) · [Matched errors and intervals](summary.csv) · [Daily balances](days.csv) · [Monthly results](months.csv)

Positive values indicate loss. Observed loss is opening minus closing
SWE. Each spell has equal weight and each row below uses all 673 spells.

| Comparison | Mean loss (mm) | MAE (mm) |
|---|---:|---:|
| SNOTEL | 11.65 | — |
| Archived H–P | 22.31 | 14.23 |
| Remove daily cutoff, keep only positive hours | 23.48 | 15.13 |
| Replace daily melt dew point with H4 hourly dew point | 21.94 | 13.94 |
| Pay opening cold content once, then use all positive hours | 20.57 | 13.04 |
| Sum signed values within each enabled day before melting | 16.61 | 10.26 |
| Single-layer temperature trial | 17.66 | 11.11 |
| Temperature trial with fixed dew contribution | 17.19 | 10.83 |

Daily netting uses future hours and supplies no causal release timing.
Carrying every negative term forward indefinitely gave an even lower
MAE of 8.30 mm. Reject that interpretation. Converting the accumulated
deficit back to a temperature of the remaining ice put 20 spells below
absolute zero, reaching −1,384 °C at Rubicon. Cold packs need a way
to reduce further cooling. The [sensitivity calculations](analysis.py)
also include zero initial deficit and carrying only enabled hours.

### One temperature with hourly feedback

The [dry trial](energy.py) begins each spell with **modeled** mass and
ice temperature. Subsequent hours use only the trial state and weather.
It replaces the archived temperature update during the spell. It has
no daily switch, station updates, fitted parameters or second layer.

Let S be ice in mm water equivalent (kg/m²), T bulk ice temperature in
°C relative to freezing, and q₀ signed MELT supply at freezing in mm/h.
Use the archived ice heat capacity c = 2.1 kJ/(kg K) and latent heat
L = 333.4 kJ/kg from [USACE HEC-HMS Snow Properties](https://www.hec.usace.army.mil/confluence/hmsdocs/hmstrm/snow-accumulation-and-melt/snow-properties).
Set C = c S / L in mm/K. To estimate a temperature response, replace
air and dew point temperatures in the dry terms by their differences
from T. This gives q(T) = q₀ − K T with K the sum of the corresponding
MELT slopes in mm/(h K). The alternative leaves the dew term fixed.
Both are hypotheses about an empirical equation. The coefficients
have no independent validation as heat transfer measurements.

For constant weather within an hour solve C dT/dt = q₀ − K T while
the pack is cold. With τ = C/K hours the solution is

```text
T(t) = q₀/K + (T₀ − q₀/K) exp(−t/τ)
t_freeze = τ log1p(−K T₀/q₀)                 for q₀ > 0
melt = min(S, q₀ (1 − t_freeze))              if t_freeze ≤ 1 hour
```

Here t_freeze denotes the time to **reach** 0 °C from below. If that
point is reached, the remaining ice stays at 0 °C and melt drains.
Otherwise the cold solution carries into the next hour and release
is zero. No snow means no further heat uptake or melt. Freezing is a
phase boundary. There is no additional empirical activation threshold.

### Strength and limits of the result

The change in loss MAE was −3.12 mm per spell (95% interval −4.38
to −2.10). Of 673 spells, 363 improved, 95 worsened and 215 were
unchanged. Bias fell from +10.66 [+7.86, +13.88] to +6.01 [+3.51,
+8.81] mm. Each of 10,000 [paired draws](../mixing/summarize.py)
resamples 23 whole water years with replacement (seed 20261225),
keeping stations and scenarios together. Percentile intervals measure
sampling variation conditional on these sites and selected spells.
They exclude measurement and model uncertainty.

| Subset | Spells | Change in loss MAE (mm) | 95% interval |
|---|---:|---:|---:|
| Ward Creek #3 | 176 | −3.12 | −4.86 to −1.57 |
| Tahoe City Cross | 137 | −1.55 | −2.87 to −0.60 |
| Rubicon #2 | 167 | −4.32 | −5.71 to −2.96 |
| Palisades Tahoe | 193 | −3.19 | −4.68 to −1.96 |
| Cold accumulation and every gain within gauge precipitation | 85 | −2.51 | −4.64 to −0.81 |
| All hourly SWE pairs flagged V | 129 | −1.17 | −2.01 to −0.25 |
| Excluding water year 2022 | 646 | −2.65 | −3.32 to −1.91 |

The [monthly means](months.csv) weight days equally. January loss
was 0.20 mm/day observed, 3.85 archived and 2.51 in the trial.
April moved from 12.02 to 10.15 against 10.27 observed. In May the
trial moved from 16.09 to 14.10 against 16.59 observed, a bias of
−2.49 mm/day [−5.24, −0.07]. Suppressing release throughout the
season risks compensating for missing accumulation or spring energy.

## Observations and the hourly clock

[NRCS AWDB](https://wcc.sc.egov.usda.gov/awdbRestApi/swagger-ui/index.html)
provided the [hourly extract](hourly.csv.gz) and flags. The [source list](sources.csv)
records the exact requests, sizes and SHA-256 hashes. The extract stores
WTEQ in inches and TOBS in °F. Match local standard time (UTC−08),
including the opening timestamp. Hour 24 ends at the following midnight.
All 2,567 pairs of opening and closing midnights agree with the previously
frozen daily SWE. The 62,281 timestamps include 61,414 SWE and 62,143
air readings. Preserve missing values, edits and original flags.

Only 60,662 hours have both pillow endpoints. Comparing those exact
hours, mean modeled release peaks at 15:00 in both cases (0.645 and
0.529 mm/h). The [observed mean changes](timing.csv) have large jumps
around midnight. At Palisades on 3 March 2017 the pillow dropped
429.26 mm at 01:00 and recovered the same amount at 15:00. Daily
change was zero. The report exposes this example and retains gains.
The 2.54 mm resolution, sensor changes, gauge and pillow footprints,
redistribution and unmeasured vapor exchanges complicate attribution.
No independent pack outflow measurements were available here. Use
midnight-to-midnight storage for scoring. Hourly changes cannot establish
the drainage lag or separate melt, retained water and loss to the air.

Modeled air minus end-of-hour station air averaged +0.70 °C (MAE
2.38 °C), ranging by site from −0.41 at Rubicon to +1.70 at Ward.
A station reading samples a point in time. To check alignment, substitute
both end and start readings while holding dew point, daily gate and
other weather fixed. For the same 649 complete spells, measured loss
was 10.61 mm and the archive gave 20.90 mm. End readings gave 19.24,
start readings 18.95 and replacing the daily midpoint as well as end
readings gave 19.42 mm. The temperature trial gave 16.54 with modeled
air and 14.43 with end readings. The air differences explain part of
the excess. This substitution does not preserve humidity consistency
or test a complete alternative forcing history.

## Verification and reproduction

The [archive audit](audit.csv) covers 32 combinations of four stations,
four controls and two hydrology modes. Reuse one-layer mass and
temperature logs from the load study and only weather from the older
[retention probe](../retention/build.py) at `1d406902`. Compare deck,
climate and ancillary bytes, dates, hourly air, native terms where
active and the daily WAT records. Daily-air RST uses the H–P weather
trace even when RST is bare. [Paired differences](paired.csv) give
the hour and values of the largest discrepancies. Maximum absolute
hourly water residuals across controls were below 8.0 × 10⁻¹³ mm
distributed and 0.000120 mm standard. Reconstructed melt agreed within
3.59 × 10⁻⁷ mm/h.

The [independent check](check.py) tests both sides of the one-hour
warming boundary, bare and exhausted packs, bisects the time to
freezing and integrates heat by 32-point Gauss–Legendre quadrature.
The [observed numerical bounds](checks.csv) were 7.05 × 10⁻¹⁵ mm
equivalent for the heat residual and below 2 × 10⁻¹⁴ mm for release.
The coldest trial hour ended at −17.14 °C. Paired standard and
distributed trial releases differed by less than 0.000051 mm per spell.

Use the [load archive](../load/README.md#offline-reproduction) as
`dir` and the [retention archive](../retention/README.md#checks-and-reproduction)
as `scratch`. Both upstream procedures describe how to rebuild missing
logs. The commands below use the repository Python environment, plain
or Zstandard-compressed logs and the frozen observations. They regenerate
the tables and standalone report in this directory. The [renderer](render.py)
embeds the hourly series to five decimal places. Scores use the original
unrounded calculations. Use a browser supporting gzip DecompressionStream.

```sh
set -e
b=docs/work-packages/20261223_blackwood_snow
h="$b/melt"
root=$(mktemp -d)
out=$(mktemp -d)
ln -s "$(realpath "$dir")" "$root/load"
ln -s "$(realpath "$scratch")" "$root/retention"
sha256sum --quiet -c tests/fixtures/snow.sha256
sha256sum --quiet -c "$b/air/snapshot.sha256"
echo "d9f9669c4afc9149269a8bafc166d98bb80083b2431d435884f716de683c9b5f  $h/hourly.csv.gz" | sha256sum -c -
.venv/bin/python -B "$b/baseline.py"
.venv/bin/python -B "$h/melt_trace.py" "$root" "$out"
.venv/bin/python -B "$h/analysis.py" "$out"
.venv/bin/python -B "$h/check.py" "$out"
.venv/bin/python -B "$h/render.py" "$out"
uv run --no-project --with playwright python -B "$h/browser.py"
```

A repeat reproduced the baseline, all CSVs, the extract and HTML byte for
byte. To audit the extract separately, copy [stations.py](stations.py)
and the neighboring `../surface/events.csv` into the same relative layout
in scratch. Run `.venv/bin/python -B path/to/stations.py "$cache"` with
the 23 raw annual responses named `2003.json` through `2025.json`.
Missing responses are retrieved with curl. Compare hashes before using
a live response because the archive can be revised.

## Recommendation for review

**Follow-up on 26 December.** The [full-history experiment](../enthalpy/README.md)
confirms the dry-spell improvement and identifies excess spring storage.
[Explore individual winters and storms](../enthalpy/enthalpy.html).

Continue with one layer in a **continuous station experiment**. Start
from the same full histories. Carry the temperature calculation through
snowfall, rain and dry spells without reinitializing it at storm end.
Account for the heat carried by incoming snow and rain, any refreezing,
remaining ice and liquid, energy left at exhaustion and water delivered
to soil. Keep immediate drainage as a control. Separate the change in
melt supply from any change in retention. Check the dry sample, wet
events, full winters, spring disappearance, January excess and May
shortfall in both hydrology modes. Seek independent discharge from
the snowpack before fitting release timing. Hold production defaults,
S12 calibration, precipitation and basin runs for operator review.
