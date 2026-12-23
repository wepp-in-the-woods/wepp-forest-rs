# Do station-fitted snow settings transfer to Blackwood Creek?

23 December 2026 · [Interactive watershed report](watershed.html) · [Methods and checks](methods.md) · [Station calibration](../calibration/fit.html) · [Work package](../package.md)

**Keep the S12 control for now.** Both station fits improve their own
daily SWE objective. Both leave too little spring snow in Blackwood and
worsen the daily hydrograph relative to S12. Fitted Harder–Pomeroy
recovers much of the flood response lost at zero offset. It gets closer
on the January 1997 flood, but overpredicts February 1986 and still misses
January 2017 and April 2018. The smaller aggregate flood bias conceals
those errors.

The operator authorized full histories at the two [frozen settings](../calibration/optima.csv).
No further fitting or precipitation change entered the runs. All 601 hills,
2,335 OFEs and 315 channels ran from 1980 through 2025. The distributed
results below are primary. Standard repeated both selections.

## Station fit and discharge

[Station scores](transfer.csv) · [Flow scores and daily extremes](scores.csv) · [Annual and seasonal values](years.csv) · [Seasonal means](means.csv)

| Run | Station SWE score | Daily flow NSE | KGE | RMSE (m³/s) | Volume bias | Monthly NSE | April–July half-volume error |
|---|---:|---:|---:|---:|---:|---:|---:|
| S12 distributed RST −1.5 °C | 0.485 | 0.620 | 0.770 | 1.133 | −2.42% | 0.765 | +0.5 d |
| Fitted distributed RST −1.909 °C | 0.532 | 0.559 | 0.748 | 1.219 | −1.88% | 0.720 | −2.4 d |
| Distributed H–P zero offset | −1.849 | −0.276 | 0.441 | 2.075 | −0.29% | −0.255 | +18.0 d |
| Fitted distributed H–P +3.257 °C | 0.501 | 0.531 | 0.752 | 1.258 | −1.82% | 0.667 | −5.4 d |
| Fitted standard RST | 0.532 | 0.558 | 0.748 | 1.221 | −1.86% | 0.720 | −2.6 d |
| Fitted standard H–P | 0.501 | 0.530 | 0.752 | 1.260 | −1.81% | 0.665 | −5.5 d |
| Historical wepp_260430 | 0.525 | 0.546 | 0.768 | 1.238 | −2.21% | 0.752 | −1.7 d |

The station score averages daily NSE and KGE at four SNOTEL sites
over 43 complete water years. Gauge scores cover 1982–2025. RST beats
H–P on daily NSE and RMSE. H–P has slightly better daily KGE. Removing
gauge estimates and Fortran warning dates gives daily NSE of 0.641 for
S12, 0.589 for fitted RST and 0.562 for fitted H–P. Fitted RST lowers
annual sums of squared daily errors relative to S12 in 10 of 44 years,
H–P in nine. The result extends beyond a few flood days.

**Winter excess offsets spring deficits.** The gauge averaged 206.51 mm
in January–March, versus 287.96 in S12, 338.50 in fitted RST and 361.58
in fitted H–P. April–July volumes were 877.70, 673.68, 622.35 and
595.67 mm respectively. Fitted annual volumes are within 2% of the
gauge because these seasonal errors partly cancel. Mean April 1 opening
SWE fell from 636.41 to 553.34 and 516.30 mm. Both fits also reduce
spring lateral export. The [seasonal water budget](water.csv) separates
storage change, ET, surface runoff, lateral delivery and baseflow.

## Observed snow

[Shared survey cells and alternate closes](grids.csv) · [Phase totals](phase.csv) · [Daily inputs and release](daily.csv)

| 2022 flight end | ASO SWE | S12 SWE | Fitted RST SWE | Fitted H–P SWE | ASO depth | Fitted RST depth | Fitted H–P depth |
|---|---:|---:|---:|---:|---:|---:|---:|
| March 11 | 456.91 | 237.03 | 218.64 | 202.13 | 1.192 | 0.638 | 0.594 |
| April 9 | 291.14 | 18.27 | 9.65 | 6.40 | 0.596 | 0.028 | 0.018 |
| May 14 | 296.30 | 103.45 | 61.76 | 28.80 | 0.583 | 0.192 | 0.087 |

SWE is in mm and depth in metres across 29,393 matched cell centers.
April snow cover was 93.8% in ASO, 13.9% in fitted RST and 8.6% in
fitted H–P. Moving the comparison back to April 7 raises simulated SWE
to only 18.71 and 12.86 mm. The depth gaps substantially exceed the
reported ±0.08 m long-term depth uncertainty. Density estimation also
affects ASO SWE. These three dates in one year cannot establish an
optimal parameter for the basin.

From October 1, 2021 through April 9, 2022 the hills received 1,264.40 mm.
Fitted RST classified 364.94 mm as snow, fitted H–P 349.45 mm. Both are
below the original 390.91 mm RST and 806.85 mm H–P trials. Across the
full hillslope area, fitted runs released 1,254.72 and 1,258.01 mm to
the surface and routed 736.32 and 743.39 mm against 411.58 observed.
Their April–July flows fell to 330.61 and 320.49 mm against 622.79.
The basin already had too little SWE by March.

**Station choice matters.** Fitted RST's four-site score rises while its
mean station-weighted SWE RMSE rises from 208.3 to 214.2 mm. H–P improves
from 446.7 to 226.1 mm. Historical Fortran gives 207.6 mm.
[Depth RMSE](../calibration/stations.csv) favors fitted H–P over fitted
RST, 0.569 versus 0.624 m. The [station map](watershed.html#locations)
shows all five stations outside the basin. Ward and Tahoe City Cross
share hills but average 947 and 385 mm observed peak SWE. A phase
adjustment can compensate for site weather or exposure mismatch.
[Leaving Tahoe City Cross out](../calibration/README.md) almost erases
the difference between refitted rules.

## Floods and retention

[Ranked events](events.csv) · [Flood bias](floods.csv) · [Overprediction and shortfall](flood_errors.csv)

| Top 20 observed events | Peak bias within one day | Seven-day bias | Excess | Shortfall | Sum of absolute volume errors |
|---|---:|---:|---:|---:|---:|
| S12 distributed RST | −38.04% | −26.52% | 8.23 | −36.02 | 44.25 |
| Fitted distributed RST | −29.97% | −17.64% | 13.49 | −31.98 | 45.47 |
| Fitted distributed H–P | −22.91% | −8.83% | 17.75 | −27.00 | 44.76 |
| Historical wepp_260430 | −30.53% | −18.58% | 11.67 | −31.15 | 42.82 |

Volume columns are in million m³. The sign reversal across storms
matters more than the net bias. Fitted H–P overpredicts the week
centered on February 18, 1986 by 7.85 million m³. Its February 19
daily mean was 44.15 m³/s against 12.97 measured. Standard confirms
the cancellation, with top-20 net biases of −16.80% and −7.99% for
fitted RST and H–P, respectively.

| Distributed storm | RST rain / snow | H–P rain / snow | RST liquid | H–P liquid |
|---|---:|---:|---:|---:|
| Dec 29, 1996 – Jan 4, 1997 | 533.27 / 22.13 | 533.85 / 21.54 | 321.15 | 413.88 |
| Dec 31, 2005 – Jan 1, 2006 | 145.23 / 39.18 | 160.42 / 23.99 | 152.26 | 164.11 |
| Jan 8, 2017 | 192.11 / 0.00 | 191.81 / 0.29 | 0.00 | 0.00 |
| Apr 6–8, 2018 | 109.92 / 0.00 | 109.92 / 0.00 | 121.58 | 126.31 |

All quantities are mm water equivalent. In the 1997 week both runs
started with about 356 mm SWE and classified nearly the same snowfall.
H–P released 92.73 mm more liquid. Its daily peak reached 44.54 m³/s
against 35.10 for fitted RST and 56.63 observed. The whole-pack
histories differ, so this cannot identify a specific melt mechanism.

On January 8, 2017 both packs retained essentially all incoming rain.
Outlets gave 5.47 and 6.01 mm against 64.89 measured. During April
6–8, 2018 liquid exceeded precipitation in both runs, yet outlets
gave only 23.10 and 25.54 mm against 105.21 observed. The two misses
call for different diagnostics. There are no direct basin-wide hourly
phase observations.

## Physical checks and sediment

[Checks by run](runs.csv) · [Hill passes](checks.csv) · [Budgets](budgets.csv) · [Residuals](audit.csv) · [Paired differences](differences.csv)

All four runs exited successfully in 24–30 minutes while sharing a
host. Timings do not rank solver speed. All 16 station passes matched
byte for byte. The probe reproduced precipitation across all 39,232,670
OFE-days per run and SWE and release on 2,309 fixed-cover OFEs. Basin
rain plus snow agreed with daily received precipitation to 0.000011 mm.
Across the full distributed histories, received totals matched within
0.000001 mm. Winter dispatch can shift arrivals over midnight. On March
8, 1986 fitted H–P received 16.06 mm less than S12 despite identical
source files.

The largest absolute OFE snow residual was below 0.0036 mm. Over the
scored days basin daily snow residuals stayed below 0.000102 mm.
The reported channel water residual stayed below 1.64 m³ per day
including startup. Sediment and class residuals stayed below
1.7 × 10⁻⁹ and 4.4 × 10⁻¹⁰ kg, respectively.

**Distributed hillslope accounting remains incomplete.** On February 19,
1986 the hillslope remainders reached −6.14 mm in fitted RST and
−6.76 mm in fitted H–P after positive remainders on the two preceding
days. Over 44 years the sums were −2.00 and −2.13 mm. The standard
daily magnitudes stayed below 0.000084 mm. WAT omits distributed
mobile, retained and in-transit stocks. [S13](../outlet/README.md)
accounted for them on other storms. These fitted runs lack that trace,
so the daily remainder cannot be assigned conclusively.

For [January 1982 through September 1992](sediment.csv) suspended load
was 14,647 t. S12, fitted RST and fitted H–P exported 927, 1,037 and
1,081 t respectively. Fortran exported 5,469 t. In [36 observed event
windows](loads.csv), fitted exports totaled 625 and 666 t against
13,238 t. Neither fitted Rust run matched any event within ±50%.
All-class export and measured suspended sediment cover different material.
The flow improvement in selected floods leaves a large sediment deficit.

## Recommended next experiment

Hold the defaults and precipitation fixed for operator review. If
authorized, replay the January 1997 and January 2017 storms with identical
starting SWE, density, liquid storage and forcing to separate the phase
choice from retention and release. For February 1986 and April 2018,
trace temporary surface storage, infiltration and lateral export before
assigning discharge errors to snow. Obtain in-basin SWE and depth across
more years before using external stations to choose a basin setting.
No further fitting or adoption is part of this comparison.
