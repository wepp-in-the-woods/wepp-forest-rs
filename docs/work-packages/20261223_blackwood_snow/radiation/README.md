# Does too little longwave cooling explain early snow loss?

26 December 2026 · Blackwood S14 · Fixed histories from `b1ca340a` · Whole-pack trial `8081b598` · Col de Porte, France, winters 1993–94 through 2010–11

[Interactive radiation and survey balances](radiation.html) · [Snow and discharge from the plot](../col_de_porte/replay.html) · [Blackwood package](../package.md)

**Test longwave cooling next, keeping one layer.** Across 18,207 dry
hours with no sunlight, the empirical calculation lost 19.5 W/m² by
longwave exchange at freezing. The station benchmark lost 55.2 W/m².
The sign was consistent in all 18 winters. A comparison at the reported
surface temperature points the same way. During rain the mean difference
was close to zero. A uniform cooling adjustment would miss this contrast.

This diagnostic follows the existing experimental whole-pack histories.
It neither advances a new snow state nor predicts how much a change in
radiation would retain. The French station constrains a mechanism.
It supplies no new parameters for Blackwood. No production change,
watershed run, precipitation adjustment, phase fitting or drainage fit.

## Where the heat differs

[Weather groups](flux.csv) · [By winter](winters.csv) · [Paired surface temperatures](skin.csv) · [Winter resampling](uncertainty.csv)

All fluxes in W/m². Positive values warm snow. Differences are Forest
minus station. Evaluate both at 0 °C so a different snow temperature
cannot explain the discrepancy. The two right columns give the
longwave difference and its interval from resampling winters. The
primary sample includes every hour with observed positive depth,
including hours after the calculation has exhausted its ice.

| Weather | Hours | Forest net LW | Station net LW | Difference | 95% interval |
|---|---:|---:|---:|---:|---:|
| Observed snow | 66,370 | −10.1 | −36.1 | +26.0 | 24.3 to 27.6 |
| Dry for 24 hours | 35,068 | −12.6 | −49.5 | +37.0 | 34.9 to 39.0 |
| Dry daylight | 13,152 | −2.0 | −43.3 | +41.3 | 39.0 to 43.9 |
| Dry low light | 3,709 | −16.3 | −43.6 | +27.3 | 22.7 to 31.9 |
| Dry night | 18,207 | −19.5 | −55.2 | +35.8 | 33.7 to 37.8 |
| Rain | 4,007 | +10.9 | +11.4 | −0.5 | −2.1 to 1.2 |

Dry means no rain or snow during the 24 hours ending at the labelled
hour. Night has zero incident shortwave. Daylight exceeds the archive's
20 W/m² albedo screen. Dim hours lie between. Rain includes mixed
precipitation. The columns are rounded independently. Each group
resamples its complete contributing winters with replacement 10,000
times using seed 20261226. Pool hours within each draw and take the
2.5th and 97.5th percentiles. This describes winter variability.
Instrument uncertainty is separate.

**Daytime has a second problem.** During the 12,921 dry daylight hours
with measured reflectivity, absorbed solar energy averaged 96.04 W/m².
The calculation with fixed albedo supplied 132.36. With observed albedo
it supplied 98.73. The remaining 2.69 W/m² follows from the Forest
conversion coefficient. Even allowing any albedo in the gaps, the
combined radiative difference across dry daylight was +74.5 to
+79.0 W/m² for the fixed-albedo run, before instrument uncertainty.

**The sign survives the surface temperature check.** Of 18,207 dry
night hours, 3,151 lacked a surface reading and 1,313 reported values
above freezing. On the other 13,743 hours, mean skin temperature was
−8.33 °C. At this same varying temperature the empirical term supplied
+11.74 W/m² versus −24.83 from the station. The difference was
+36.57 W/m² versus +35.89 at freezing on the same timestamps. Including
all available readings gives +35.20. Changing emissivity as described
below gives +36.15. The cold-surface comparison rules out a simple
mismatch of the temperatures used for the two fluxes.

### Why a daily cloud adjustment has limits

Forest estimates one daily cloud fraction from incoming solar radiation
and solar geometry. This estimate reached 1 in 15,803 of 35,068 dry
hours. Their mean longwave difference was +36.89 W/m². It was +37.01
in the other dry hours. At the largest absolute discrepancy, 23 December
2000 at 13:00, the archive gave 6.56 °C air, 216.077 W/m² incoming
longwave, 54.722 W/m² sunlight and 0.060 m snow. The estimated cloud
fraction was 1. The empirical flux was +28.93 W/m² against −99.58
at freezing. The surface temperature was missing. This is a comparison
of an empirical proxy with radiation data and does not identify a
code defect or measure actual cloud cover.

For a given day, changing only that day's cloud fraction shifts every
longwave prediction equally. Subtract each day's mean error. Even with
unconstrained daily offsets, the remaining hourly root mean square
error is **18.80 W/m²** across observed snow, compared with 38.67
before centering. Separately, 15,632 hours require an equivalent cloud
fraction outside [0, 1] to match exactly. The residual after selecting
the nearest feasible flux independently each hour is 4.62 W/m² RMS.
These are algebraic lower bounds for matching this record. No weather
parameters were estimated. The two bounds need not be added. The data
cannot distinguish daily averaging, site shading, missing humidity
dependence and compensating turbulent exchange from each other.

## Does the difference have the right magnitude?

[Energy by weather group](energy.csv) · [Every pit pair](intervals.csv) · [Counts by reference](counts.csv) · [Interactive intervals](radiation.html#pits)

Use the previous experiment's distributed-precision **whole-pack**
trajectory. Integrate only while it actually exchanges heat with ice.
Evaluate incoming radiation from the archive and outgoing longwave at
the modeled temperature throughout this time. This makes the comparison
conditional on a common snow state. Integrated energies below are mm
melt equivalent. One mm corresponds to 333.4 kJ/m².

For each pair of consecutive pits, infer local water loss as opening
SWE plus precipitation minus closing SWE. Subtract this from modeled
release. The result is the increase in the signed SWE deficit over the
interval. It removes the opening error algebraically, while earlier
state still affects exchange. Use the same open-left, closed-right
noon intervals as the [preceding audit](../col_de_porte/README.md).
Require positive observed depth and modeled ice at every boundary for
the continuous subset. Of 279 intervals, 147 qualify in the primary
run. Counts below use only intervals where the calculation released
more water than the chosen reference.

| Reference | Complete | Excess release | Longwave alone ≥ excess | Lower radiation estimate ≥ excess | Upper estimate < excess | Lower after ±10% stress ≥ excess |
|---|---:|---:|---:|---:|---:|---:|
| Pit water balance | 147 | 125 | 82 | 94 | 18 | 16 |
| Pit balance, nonnegative loss | 92 | 70 | 48 | 57 | 6 | 8 |
| 5 m² collector | 141 | 112 | 74 | 99 | 8 | 20 |
| 1 m² collector | 135 | 106 | 64 | 84 | 15 | 18 |

The median increase in deficit for the 125 intervals was 31.39 mm.
Median longwave excess was 42.84 mm and the median lower total was
60.92 mm. In 55 of 147 intervals the pits gained more than the recorded
precipitation. That physical inconsistency motivates the second row.
The collectors avoid subtracting pit stocks but have their own spatial
and timing errors. Lateral flow, wind redistribution, vapor exchange,
sampling error and changing footprint can all affect the comparison.
Intervals can share a pit. Treat the counts as descriptive.

**Matched measured-albedo history.** On the same 147 intervals the
deficit grew in 105. The corresponding longwave difference was large
enough in 78, the lower total in 74, and the lower total under the
instrument stress in 10. The atmospheric discrepancy remains after
accounting for snow reflectivity. Comparisons of all 212 continuous
intervals from this second history use a different set of dates.

* **26 January–2 February 2006.** The pits changed from 245 to 246 mm
  with 7 mm snow and no rain. The two collectors measured 4.2 and
  3.0 mm. The whole pack released 51.16 mm. Its deficit increased
  45.16 mm, compared with a longwave difference of 48.84 and combined
  range of 71.83–79.32. With measured albedo the deficit still
  increased 19.73 mm and the longwave difference was 48.82.
* **15–24 March 2006.** The deficit grew 156.65 mm, exceeding even
  the 103.98 mm upper total under nominal measurements. The inferred
  loss was −11.33 mm. Collectors reported 15.8 and 51.5 mm versus
  145.32 simulated. The excess relative to the two collectors falls
  on opposite sides of the nominal radiation range.
* **Dry releases with cold probes.** Hold fixed the [323 primary
  hours](../col_de_porte/README.md#cold-periods-storms-and-recession)
  when modeled outflow reached 0.4 mm/h despite cold buried probes
  and neither collector reached that screen. Integrated modeled melt
  was 415.84 mm. The solar gap was 217.13–217.26 and the nominal
  longwave gap 172.53 mm. Under measured albedo the calculation
  released 84.53 mm in these same hours. This is a sample selected
  for a modeled error, unsuitable for extrapolating a seasonal effect.

**The snowpack would respond to a change in energy supply.** Cooling changes
the surface temperature and therefore turbulent exchange and emission.
It can first increase cold content, delay melt or refreeze water.
Where the model is already bare the calculation assigns no snow heat.
A coupled replay is necessary to know how much water would survive.

## Comparable snow before rain

[All positive preceding-day measurements](storms.csv) · [All 308 events](../col_de_porte/events.csv)

Use the preceding calendar day's mean SWE against the integrated
cosmic-ray counter. The storm day's reading would include future data.
Only 163 events have a positive prior reading. Within the counter's
approximate 10% uncertainty there are two primary matches and seven
with measured albedo. For the seven, the modeled peak averaged
2.65 mm/h versus 1.96 and 1.66 mm/h for the two collectors. The
flow-weighted time was 10.19 hours from first rain against 13.08 and
15.10 hours respectively. The prior daily mean does not establish the
exact opening stock or thermal state. The pairs overlap across cases
and are too few to infer a liquid travel time. Retain the archived
rain split and keep drainage parameters fixed.

## Radiation and uncertainty calculations

[Analysis](heat.py) · [Independent numerical checks](checks.py) · [Station experiment](../col_de_porte/README.md#station-forcing-and-unchanged-solvers)

**Data.** Adapted from Morin, S., Lejeune, Y., Lesaffre, B., Panel,
J.-M., Poncet, D., David, P. and Sudul, M. (2012), [Col de Porte
weather](https://doi.pangaea.de/10.1594/PANGAEA.774240) and
[snow measurements](https://doi.pangaea.de/10.1594/PANGAEA.774238),
PANGAEA, [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/).
Use the same 103,968 hours and [pinned files](../outflow/sources.py)
as the 18-winter replay. Retain the station clock, interpreted phase,
open level plot, no precipitation multiplier and all earlier states.
The comparison is conditional on the supplied weather. The archive
includes reconstructed radiation during snowfall and gap filling.
[Morin et al. (2012), sections 2.2–2.3](https://essd.copernicus.org/articles/4/13/2012/essd-4-13-2012.pdf)
describe the measurement geometry, approximate 10% radiation uncertainty
and albedo screens.

**Empirical terms.** Use the open-plot version of [Forest MELT](https://github.com/wepp-in-the-woods/wepp-forest/blob/b03b7b644b81e961e775778fec672f6aa5e6e8e7/src/melt.for#L166-L182),
[WINTER](../../../../src/continuous/winter.rs) and [SUNMAP](../../../../src/continuous/solar.rs).
The Forest comments on the [temperature term](https://github.com/wepp-in-the-woods/wepp-forest/blob/b03b7b644b81e961e775778fec672f6aa5e6e8e7/src/melt.for#L248-L262)
motivate interpreting the air and cloud terms together as the longwave
proxy. This is a diagnostic decomposition of an empirical melt
formula. See also the [USACE discussion of radiation exchange](https://www.publications.usace.army.mil/Portals/76/Publications/EngineerManuals/EM_1110-2-1406.pdf#page=40).
With T the surface temperature in °C, A hourly air temperature, N
daily cloud fraction and S incoming sunlight in W/m², the terms are

- Solar = 0.514029452 S (1 − α)/0.5, with α = 0.50 or the observed
  fraction where available. The coefficient is 25.4 × 0.0607 ×
  0.0036 × 333400/3600. The station estimate is (1 − α_observed) S.
- Longwave = 4.410604 (A − T) − 82.331278 (1 − N), in W/m².
  Subtracting T follows the existing [temperature response](../enthalpy/phase.rs)
  in the continuous experiment. Use full precision in calculations.
- Preserve the wind and dew term, including its separate calm branch,
  and sensible heat of rain. Report them separately. Neither is
  measured by the radiation instruments. Basal heat and evaporation
  have no independent closure here.

**Longwave benchmark.** With incoming longwave L, the net over an
opaque surface is ε [L − σ (273.15 + T)⁴]. Include reflection of
the unabsorbed incoming fraction. Use the [NIST Stefan–Boltzmann
constant](https://physics.nist.gov/cuu/pdf/wallet_2022.pdf) σ =
5.670374419 × 10⁻⁸ W m⁻² K⁻⁴. The blackbody emission at freezing is
315.658 W/m² and its local slope is 4.62 W/m²/K, close to the
empirical 4.41. The large dry error occurs even at the same surface
temperature.

* First use T = 0 and ε = 1. This comparison requires no observed
  surface temperature. For the nominal range take the extrema at
  ε = 0.985 and 1. [Dozier and Warren (1982)](https://agupubs.onlinelibrary.wiley.com/doi/10.1029/WR018i005p01424)
  give broadband estimates of 0.985–0.990. Unity matches the archive
  convention. At missing daylight albedos allow absorbed sunlight
  anywhere from zero to S. The end points may vary by hour.
* For the separate skin test use the archive's lower of two infrared
  brightness temperatures, one instantaneous and one integrated. Of
  66,370 hours, 13,493 are missing, 10,159 exceed 0 °C and two isolated
  spikes are flagged at 4 January 1996 10:00 (−55.99 °C) and 16 February
  1996 16:00 (−48.49 °C). The next lowest is −27.20 °C. Retaining
  those two changes bias by less than 0.002 W/m². No cutoff was added
  to the solver. For ε = 0.985, preserve inferred upward flux U =
  σ (273.15 + T_brightness)⁴. Reconstruct kinetic temperature from
  ε σ (273.15 + T)⁴ = U − (1 − ε)L and use net L − U. Exclude
  inferred temperatures above freezing. The two sensors differ in
  time support and field of view, so this is a consistency check.
* Stress the **reference** by moving L, incident solar and reflected
  solar independently by ±10%, allowing the most adverse combinations
  and constraining absorption to the physical range. Keep empirical
  inputs fixed. With this stress the dry-night longwave difference
  spans +9.2 to +61.8 W/m². During rain it spans −33.2 to +32.2.
  The test exaggerates some independent changes because both sides
  share weather observations. It gives no confidence level or hard
  bound on actual instrument error.

**Integration.** For each hour infer the fraction with ice from the
archived mixing and unused heat. The cold solution has the form
T(t) = E + (T₀ − E) exp(−t/τ), with equilibrium temperature E, initial
temperature T₀ and thermal time constant τ from the existing heat
law. Integrate the fourth power in kelvin by expanding the binomial.
For each nonconstant power j of the exponential the integral over
cold duration c is −τ expm1(−jc/τ)/j. The balance of the active time
is at freezing. This recovers the archived atmospheric exchange to
within 10⁻¹¹ mm per hour. An independent 48-point Gauss–Legendre
evaluation differed by at most 4.55 × 10⁻¹³ Wh/m². Check each
interval's modeled delivery against rain plus solar, longwave, wind,
incoming snow and rain sensible heat, minus excess heat and the change
in signed ice sensible heat. The residual was below 10⁻⁹ mm.

## Reproduction

Use the [project Python environment](../../../python.md) at the repository
root. Reuse the preceding verified Parquet histories, or generate them
from the same four French tables. The shared downloader also retrieves
Swiss files. This investigation uses only French data.

```sh
set -eu
b=docs/work-packages/20261223_blackwood_snow
r="$b/radiation"
src=$(mktemp -d)
history=$(mktemp -d)
work=$(mktemp -d)
.venv/bin/python -B "$b/outflow/sources.py" "$src"
.venv/bin/python -B "$b/col_de_porte/replay.py" "$src" "$history"
.venv/bin/python -B "$r/heat.py" "$history" "$work"
.venv/bin/python -B "$r/checks.py" "$src" "$work"
.venv/bin/python -B "$r/render.py" "$work"
uv run --offline --no-project --with playwright python -B "$r/browser.py"
```

The analysis also reads the committed event and survey tables from
the previous study. Two histories from independently verified downloads
gave identical copies of all eight evidence tables. The browser
requires DecompressionStream. It reads embedded interval data rounded
to five decimal places and exports the selected hours. Use the CSV
tables for aggregate scores. Append the served report URL to the
browser command to exercise the [Pages build](../../20261223_pages_viewer/package.md)
under its site prefix.

## Next experiment for review

**Follow-up, 26 December 2026.** The [coupled replay](../coupled/coupled.html)
completed this experiment. Its [findings](../coupled/README.md) include
the interior temperature tradeoff and the fourth-power check. The
original design follows.

Use a four-way comparison on the same hourly station weather. Retain
the whole-pack control, substitute longwave only, substitute measured
absorption only, then substitute both. Use modeled temperature for
outgoing radiation, retain observed skin as an independent check and
keep missing-albedo handling explicit. The observed longwave response
can first be linearized at freezing to retain the analytic hourly
solution. Verify its approximation against the fourth-power law over
the realized temperature range. Score overnight temperature, following
day melt, pit mass changes, both collectors and storm timing. Check
hourly mass and heat again. Hold hydrology, S12, phase, drainage and
precipitation fixed. No production adoption or basin replay is proposed
at this stage.
