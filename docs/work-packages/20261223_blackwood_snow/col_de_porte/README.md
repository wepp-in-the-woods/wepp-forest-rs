# Col de Porte snow storage and hourly release

26 December 2026 · Blackwood S14 · Independent station experiment · Forest tree `4ed576ce` · Thermal trials `8081b598` and `ab50e77d`

[Interactive winters and storms](replay.html) · [Blackwood package](../package.md) · [Two-site observations](../outflow/README.md) · [Blackwood thermal experiment](../conduction/README.md)

**Keep one layer. Check the heat supplied to snow before fitting drainage.**
With the station's rain and snow supplied separately, all four calculations
lost much of the snow before spring. Changing how sunlight was absorbed
had a larger effect on retained snow than moving between the three
continuous heat calculations. Even with measured albedo, outflow rose
too quickly during rain. A better estimate of available heat could change
the ranking of the calculations again.

This is an open alpine meadow in France. The experiment tests mechanisms
under independently observed weather. It supplies no new Blackwood
coefficients. Production, the S12 settings including precipitation ×1.20,
and the earlier Blackwood runs are unchanged. No phase fit, catchment,
soil, streamflow or sediment run is included.

## Storage and release tell different stories

[Storage scores](storage.csv) · [Winter results](seasons.csv) · [Paired intervals](intervals.csv) · [Hourly](hourly.csv) and [daily drainage](daily.csv)

At 297 noon pits the mean observed snow water equivalent (SWE) was
257.25 mm. The table uses hourly station weather and fixed albedo 0.50.
The final column changes only albedo where it was observed on snow.
MAE denotes mean absolute error. The two drainage columns use the same
58,440 snow-covered hours in 16 winters.

| Calculation | Mean at pits, mm | Pit MAE, mm | Counter MAE, mm | Depth MAE, m | 1 m² MAE, mm/h | 5 m² MAE, mm/h | Pit MAE with measured albedo, mm |
|---|---:|---:|---:|---:|---:|---:|---:|
| Gated melt | 93.46 | 164.74 | 87.08 | — | 0.343 | 0.342 | 136.90 |
| Whole pack | 75.88 | 181.97 | 98.61 | 0.218 | 0.354 | 0.351 | 126.18 |
| Surface drainage | 60.11 | 197.47 | 104.85 | 0.243 | 0.356 | 0.353 | 143.34 |
| Full contact | 72.44 | 185.35 | 99.21 | 0.224 | 0.356 | 0.352 | 130.20 |

* **Compensating seasonal errors.** The larger collector averaged
  0.251 mm/h and the whole pack 0.234 mm/h. In December–February
  these were 0.127 and 0.198. In March–May they were 0.446 and 0.280.
  The whole pack was already bare in 18,892 eligible hours (32.3%).
  Over 2,360 complete snow days its MAE was 6.13 mm/day. Even on
  1,287 days with no precipitation the similar means of 4.03 measured
  and 4.10 simulated hid a 6.37 mm/day error.
* **Where the field result differs from Blackwood.** At the four
  [SNOTEL sites](../conduction/README.md) free drainage reduced daily
  SWE MAE by 6.48 mm relative to whole-pack warming. Here it increased
  pit MAE by 15.50 mm (paired 95% interval 9.19–22.18). Full contact
  added 3.38 mm (1.09–6.39). The climates, inputs and sampling differ.
  Gating suppressed enough melt to improve the primary pit score by
  17.23 mm, yet with measured albedo it scored 10.72 mm worse than
  whole-pack warming. This comparison cannot justify the daily gate.
* **March 2006.** Open [the winter view](replay.html#explore) at 24 March.
  The pit held 425 mm and the daily instrument read 422. The four
  calculations in table order retained 127.36, 25.18, 0 and 0 mm.
  Turn on the whole-pack overlay to see 265.59 mm with measured albedo.
  This shortfall was already developing in January. The largest primary
  whole-pack pit discrepancy was 638 mm on 28 April 1999, when the
  calculation was bare.

### What the albedo test isolates

[Heat terms](heat.csv) are in mm of melt equivalent per hour. At a
freezing surface the empirical solar term averages 0.426 across hours
with observed snow and both collectors. Measured albedo averaged 0.697
when available and covered 94.0% of incident shortwave energy in that
sample. Using it reduced the solar term to 0.306 and total dry forcing at
0 °C from 0.183 to 0.063. These are **potential** fluxes. Actual heat
exchange depends on snow temperature, ice availability and depletion
within the hour. A negative daily or sample mean can hide daytime melting.

Whole-pack pit MAE fell 55.79 mm (42.48–68.89), improving in 18 of 18
winters. Hourly MAE against the larger collector fell 0.030 mm/h
(0.022–0.040) in aggregate, improving in every paired winter. The fraction
of bare hours fell to 17.6%. Winter and spring means moved to 0.155 and
0.354 mm/h. **This is a sensitivity using observed snow presence and
reflectivity.** It cannot serve as an independent forecast or identify a
transferable fixed albedo. Replacing just wind and dew point by daily
means reduced pit MAE by 7.43 mm (4.10–11.29) and changed hourly MAE by
−0.0015 mm/h (−0.0044 to +0.0002).

Intervals resample complete paired winters with replacement 10,000
times using seed 20261226, pooling absolute errors over the resampled
observations. Endpoints are the 2.5th and 97.5th percentiles. They
describe variation among recorded winters and omit systematic weather,
site and instrument errors.

## Cold periods, storms and recession

[Hourly screens](hourly.csv) · [Event records](events.csv) · [Paired scores by collector](storms.csv) · [Fixed event sets](common.csv)

Dry hours have no precipitation in the 24 hours ending at the timestamp.
Use the [same buried-temperature rules](../outflow/README.md#data-and-clock-contract)
as the field study. Require at least two valid probes more than 1 cm
above ground and more than 10 cm below the snow surface. Exclude
profiles with any included reading above +0.2 °C. Cold means every
reading below −0.2 °C. Near freezing means all within ±0.2 °C.
The descriptive activity screen of 0.4 mm/h never enters the solver.

* In 3,588 dry cold hours, neither collector reached 0.4 mm/h.
  The calculations reached it 245, 323, 385 and 322 times respectively.
  The whole pack averaged 0.123 mm/h against 0.023 and 0.030. With
  observed reflectivity it averaged 0.045 and still reached the screen
  142 times. At noon on 16 February 2008, 0.93 m of snow was observed,
  air was 6.3 °C and incoming sunlight was 581 W/m². Neither collector
  recorded flow. The whole pack was only 0.123 m deep and released
  2.91 mm that hour. The albedo sensitivity released zero.
* With dry, near-freezing probes the larger collector was active in
  1,657 of 8,845 hours. Whole-pack outflow was active in 1,033, only
  61 coincident. During 67 **rainy** cold hours the collector was
  active 21 times, the model 45, with 20 hits. The model can generate
  liquid when cold probes remain, but it does this too often. Local
  probe temperatures cannot determine whole-pack heat content.

### How the starting snow changes the answer

Separate storms by at least 24 consecutive hours without rain. Snow
may fall during these gaps. Require observed snow and both collectors
throughout the preceding 24 hours, the rain episode and the 24 hours
after its last rain. Integrate from first rain through that last day.
The final 24 hours can include fresh melt. They do not isolate transit
time. Each event gets one vote. Split **once** by whether every arm in
every weather treatment had ice immediately before first rain. This
model-dependent subset tests sensitivity to missing snow. It does not
equalize stocks or select an independent validation set.

| Sample | Series | Volume, mm | Peak, mm/h | Final 24 h, mm | First active, h | Center of flow, h |
|---|---|---:|---:|---:|---:|---:|
| All 308 | 5 m² | 23.34 | 1.97 | 8.24 | 8.85 | 19.55 |
| All 308 | Whole pack | 19.81 | 3.05 | 4.30 | 3.43 | 15.12 |
| All 161 with ice | 1 m² | 20.42 | 1.84 | 5.10 | 6.75 | 18.10 |
| All 161 with ice | 5 m² | 21.17 | 1.85 | 5.26 | 7.56 | 19.19 |
| All 161 with ice | Whole pack | 24.86 | 3.29 | 5.69 | 1.58 | 16.09 |
| All 161 with ice | Whole pack with measured albedo | 22.73 | 3.02 | 4.38 | 2.03 | 15.39 |
| Other 147 | 5 m² | 25.71 | 2.10 | 11.50 | 11.33 | 19.95 |
| Other 147 | Whole pack | 14.27 | 2.80 | 2.79 | 7.03 | 14.06 |

Hours are relative to the first rain. For first activity, all series must
be below the screen in the preceding hour and reach it in the event
(97, 64 and 33 storms). Flow-weighted time and first maximum require
positive volume in all series (280, 146 and 134 storms). The separate
pairwise scores use each pair's valid times and exclude prior activity
in the observed series for onset. They retain missed events and false
alarms in separate counts.

**High peaks and early onset persist when there is ice.** The deficit
in the final 24 hours changes sign for the primary whole pack. Peak
timing need not be early. On the 146 flowing storms with ice the mean
first peak was at hour 15.03 versus 12.68 for the larger collector.
On 31 December 2005, 33.32 mm rain and 19.81 mm snow gave 37.53 mm
whole-pack delivery against 31.80 and 37.00 mm collected. The modeled
peak was 5.93 mm/h, one hour before the larger collector's 4.90.
The [storm selector](replay.html#explore) shows the preceding day shaded.

## Observations and clock

[Source URLs and checksums](../outflow/sources.py) · [Winter bounds](coverage.csv) · [Survey intervals](survey_intervals.csv)

Data adapted from Morin, S., Lejeune, Y., Lesaffre, B., Panel, J.-M.,
Poncet, D., David, P. and Sudul, M. (2012), [Col de Porte, PANGAEA](https://doi.pangaea.de/10.1594/PANGAEA.774249),
[CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). Use the
[hourly weather](https://doi.pangaea.de/10.1594/PANGAEA.774240),
[hourly snow](https://doi.pangaea.de/10.1594/PANGAEA.774238),
[settling disks](https://doi.pangaea.de/10.1594/PANGAEA.774221) and
[daily snow](https://doi.pangaea.de/10.1594/PANGAEA.774237).
[Morin et al. (2012), sections 2.2–2.3 and Table 2](https://essd.copernicus.org/articles/4/13/2012/essd-4-13-2012.pdf)
describe weather processing, the interpreted phase split, albedo
screening, survey geometry and sensor limits.

* Use station hour labels without timezone conversion. Match hour-end
  stocks, forcing and discharge on that label. Each of 18 winters
  from 1993–94 to 2010–11 starts bare and runs continuously for every
  available complete calendar day, 103,968 hours total. The first
  available daily depth is zero with no preceding recorded snowfall.
  For 2010–11 that depth is one day after weather starts. No summer
  interpolation or within-winter reinitialization. Daily cloud and
  temperature calculations need 24 hours, so omit 27 trailing hours
  across winters (11.17008 mm rain and zero snow). End observations
  reach zero depth except for 0.024 m in 2011. No extrapolation beyond
  these partial winter records.
* Compare the central pit to noon stocks. Use daily means of 24
  simulated stocks for the integrated counter (2,248 dates in weather
  coverage, 62 outside). The counter is calibrated with manual samples
  and has roughly 10% uncertainty. It provides a complementary record.
  Hourly depth includes observed zeros. Flow comparisons require
  positive measured depth and both collectors, even on modeled bare
  ground. The winter ending 1994 lacks the 5 m² series and 1997 lacks
  the 1 m² series. The explorer also shows raw available readings
  outside the scoring mask.
* Follow the [hourly unit audit](../outflow/README.md#data-and-clock-contract).
  Divide the archived 1 m² and 5 m² values by 24 and 25 respectively
  to recover matching daily totals. A literal 24 on the second field
  would raise volumes by 4.17%. Lateral flow, vapor loss, drift,
  spatial mismatch and timing uncertainty limit physical attribution.
  No change of clock was selected to optimize a score.
* For successive pits, use opening SWE plus precipitation minus measured
  outflow minus closing SWE over (opening noon, closing noon]. Omit
  flux totals if any hour is missing. Of 279 intervals, 258 and 265
  have complete respective collector records. On 15–24 March 2006
  observed storage rose 23 mm with only 11.67 mm precipitation.
  The collectors reported 15.8 and 51.5 mm, leaving residuals of
  −27.13 and −62.83 mm. The modeled whole pack released 145.32 mm.
  This is strong evidence of a discrepancy but does not identify the
  correct release to the nearest millimeter.

## Station forcing and unchanged solvers

[Experiment driver](column.rs) · [Input and balance checks](replay.py) · [Scores](compare.py)

Use the station as an open level plot at 45.30° N. Convert the published
rain and snow from kg/m²/s to hourly mm by multiplying by 3,600. Supply
these amounts directly with no canopy, drift or precipitation adjustment.
This removes Blackwood phase estimation and the basin's precipitation
factor from the site test. The Swiss record has no equivalent rain and
snow pairing in the earlier study.

For specific humidity q in kg/kg and pressure P in Pa, compute vapor
pressure e = Pq/(0.622 + 0.378q). Invert the Forest saturation relation
with u = ln(e/611) and dew point 237.3u/(17.3 − u) in °C. No clipping.
Use hourly air and 10 m wind. Multiply direct plus diffuse W/m² by
0.0036 for MJ/m² per hour. Supply daily total radiation in langleys
and calendar day to Forest SUNMAP for the common cloud fraction.
The dry MELT terms and rain heat follow
[WINTER](../../../../src/continuous/winter.rs). Measured downward
longwave and skin temperature are reserved for a separate diagnostic.

1. **hourly** uses these hourly measurements with the Forest snow
   albedo of 0.50.
2. **reflection** uses the published hourly ratio where observed
   depth is positive and albedo available. Values 0.01–1.00 are
   fractions despite the percent heading. Apply the
   [Forest solar ratio](../../../../src/runfile.rs) (1 − albedo)/0.50.
   Retain 0.50 for missing measurements, including gaps during snowfall.
3. **daily** replaces hourly dew and wind with their respective daily
   arithmetic means. Other variables and the fixed albedo are unchanged.

The [gated control](column.rs) reconstructs the daily-temperature
restriction on the same hourly arrivals. If the midpoint of the daily
air extrema is nonnegative, positive MELT energy can melt up to the
opening ice mass. Add snowfall after melt. This is a mass-only control,
with no heat claim or production deck equivalence.

The other calculations reuse [whole-pack heat](../enthalpy/phase.rs),
[surface conduction and contact](../conduction/flux.rs),
[load settling](../load/creep.rs) and [storage](../storage/store.rs).
Use one persistent ice layer, 100 kg/m³ fresh snow, no retained liquid
between hours and no added routing time. Mix precipitation and its heat
with the pack first. The whole pack warms together. Surface drainage
permits immediate escape of melt over cold ice. Full contact lets
liquid equilibrate again on passage. All three already mix fresh rain
on arrival. They cannot identify preferential rain bypass before mixing.
All delivery includes direct rain when bare.

## Physical and numerical checks

[Winter balances](balance.csv) · [Maximum paired differences](paired.csv) · [Independent checks](checks.py)

Each hour, change in ice equals snow plus refreezing minus melt.
Outflow equals rain plus melt minus refreezing. Total precipitation
was 11,257.01028 mm rain and 11,153.06352 mm snow. Each calculation
ended every simulated winter bare and exported 22,410.0738 mm in
aggregate at distributed precision. That equality follows from the
specified boundaries. It cannot validate seasonality. Primary
whole-pack melt and refreezing totaled 11,207.94 and 54.87 mm.
Full contact produced 12,732.77 and 1,579.71 mm, including 1,528.55 mm
refrozen on passage. Gross melt can count the same water repeatedly.

Use enthalpy in mm melt equivalent relative to ice at 0 °C. For ice I,
temperature T and liquid L, H = (2.1/333.4) I T + L. Check the change
against snowfall sensible heat, incoming rain latent and sensible heat,
integrated atmospheric exchange, excess heat and liquid export.
Integrate whole-pack exchange over cold and melting fractions of the
hour. Surface exchange comes from the existing conduction calculation.
Exclude unused potential heat after depletion. Check the dry terms at
freezing and rain heat separately in double precision. These checks
establish bookkeeping within the empirical laws. They cannot establish
the magnitude of actual net radiation or turbulent exchange.

| Largest absolute residual across cases | Distributed | Standard |
|---|---:|---:|
| Hourly water, mm | 2.28 × 10⁻¹³ | 2.96 × 10⁻⁵ |
| Hourly heat, mm equivalent | 7.51 × 10⁻¹⁵ | 8.23 × 10⁻⁷ |
| Winter water, mm | 1.37 × 10⁻¹² | 4.89 × 10⁻⁴ |
| Winter heat, mm equivalent | 2.81 × 10⁻¹³ | 1.14 × 10⁻⁵ |

The comparison uses distributed (D, f64) and standard (S, f32)
water stocks with f64 thermal calculations. The largest hourly SWE
difference was 0.000539 mm on 8 April 2006 at 10:00 for full contact
with observed albedo, 6.174265 against 6.173726 mm. The paired table
sums hourly values. SWE sums are stock integrals in mm·h. Flux sums
are mm. These precision checks exercise the standalone column only.

## Reproduction

Use the [project Python environment](../../../python.md) from the repository
root. Reuse the four verified French tables from the field study if
available. Its acquisition command also fetches the two Swiss records,
which this replay does not read. All model execution is explicit and
uses scratch binaries.

```sh
set -eu
b=docs/work-packages/20261223_blackwood_snow
p="$b/col_de_porte"
src=$(mktemp -d)
work=$(mktemp -d)
.venv/bin/python -B "$b/outflow/sources.py" "$src"
.venv/bin/python -B "$p/replay.py" "$src" "$work"
.venv/bin/python -B "$p/compare.py" "$work"
.venv/bin/python -B "$p/checks.py" "$src" "$work"
.venv/bin/python -B "$p/render.py" "$work"
rustc --edition 2024 -O --test "$b/conduction/replay_flux.rs" -o "$work/test-d"
rustc --edition 2024 -O --test --cfg standard "$b/conduction/replay_flux.rs" -o "$work/test-s"
"$work/test-d"
"$work/test-s"
uv run --offline --no-project --with playwright python -B "$p/browser.py"
```

Both scratch runs from separate verified downloads reproduced all 13
CSV tables byte for byte. Four solver checks passed in each precision.
Hourly histories stay in scratch. The standalone HTML uses compressed
winter data and requires a browser supporting DecompressionStream.
Chart values and downloads use four decimal places before aggregation.
Use the CSV evidence for full-precision scoring. For a
[Pages preview](../../20261223_pages_viewer/package.md) append the
served report URL to the browser command. It verifies both widths,
all winters, all 308 events, controls, CSV export and served links.

## Operator decision

**Follow-up on 26 December 2026.** The [radiation comparison](../radiation/radiation.html)
completed the fixed-history diagnosis below. The [energy audit](../radiation/README.md)
found too little longwave cooling in dry weather and recommends a
coupled one-layer experiment before changing drainage.

**Original recommendation.** Review an independent heat comparison before changing the snow solver.
On dry hours with observed snow, compare incoming and reflected
shortwave and estimated net longwave using observed downward longwave
and surface temperature. Bound emissivity and screen implausible skin
readings. Compare sunny daytime, night and rain separately. Check
whether the empirical terms produce enough excess energy to explain
losses between pits. Keep nonradiative terms explicit and keep the
single-layer histories and precipitation fixed. Then reassess the
remaining storm timing error with comparable opening SWE. Hold new
thresholds, routing parameters, fitting, adoption and basin runs.
