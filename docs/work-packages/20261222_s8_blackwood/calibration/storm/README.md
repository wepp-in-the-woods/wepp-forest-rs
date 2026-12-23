# Storm duration and snow storage at Blackwood Creek

[Interactive timing comparison](../storm.html) · [Outlet metrics](timing.csv) · [Daily hill inputs](supply.csv) · [OFE totals](planes.csv)

**Changing only the storm schedule removes the deep overnight trough.**
At the production 600 s channel interval Ward Creek timing cuts 48 h RMS
error by 46%. At 5 s it cuts it by 61%. This dwarfs the effect of the
[16× friction change](../mc4/hillslopes/README.md). Substantial errors
remain. The crest moves too late and weekly volume falls further.
This supports testing observed subdaily forcing before fitting
additional resistance parameters.

| Storm | MC4 step | January 1 crest (m³/s) | Time | Jan 2 midnight (m³/s) | 48 h RMSE (m³/s) | Week (million m³) |
|---|---:|---:|---:|---:|---:|---:|
| USGS | | 83.25 | 14:15 | 71.36 | | 13.065 |
| Generated | 600 s | 147.17 | 11:30 | 6.24 | 47.36 | 7.258 |
| Uniform | 600 s | 72.81 | 24:00 | 72.81 | 31.22 | 6.947 |
| Ward timing | 600 s | 62.46 | 21:00 | 59.01 | 25.51 | 6.987 |
| Generated | 5 s | 177.14 | 09:05:30 | 6.21 | 61.24 | 7.272 |
| Uniform | 5 s | 75.71 | 21:10:30 | 73.42 | 28.72 | 6.967 |
| Ward timing | 5 s | 67.25 | 18:10:40 | 58.93 | 23.69 | 7.007 |

Finer channel routing worsens the generated storm but improves RMS
error with either extended storm. The direction of the apparent
routing benefit depends on the hillslope forcing. The simulation
already opens January 1 near 1.5 m³/s against 14.70 observed. The
two-day change cannot recover the missing antecedent runoff.
All three trials retain synchronized precipitation. Unequal storm
duration alone is enough to explain much of the double peak on these
dates. No independent conclusion about spatial phasing follows.

## Independent weather evidence

The generated S7 winter clock delivers the entire January 1, 1997
precipitation between midnight and 10:00, then all of January 2
between midnight and 05:00. The [S7 trace](../clock.csv) puts all
2,335 OFEs on that schedule. The calibrated basin means are 211.91
and 106.68 mm respectively. The [Ward Creek #3 station](https://wcc.sc.egov.usda.gov/nwcc/site?sitenum=848)
recorded 228.60 and 101.60 mm. On January 1 the station recorded
96.52 mm after noon, 42% of that day's total.

| Ward Creek increase (mm) | 00–06 | 06–12 | 12–18 | 18–24 |
|---|---:|---:|---:|---:|
| January 1 | 66.04 | 66.04 | 50.80 | 45.72 |
| January 2 | 43.18 | 35.56 | 12.70 | 10.16 |

Use observed cumulative precipitation at six-hour boundaries on both
days. The [original readings](samples.csv) cover those boundaries.
The [NRCS site notes](https://wcc.sc.egov.usda.gov/nwcc/sitenotes?sitenum=848)
distinguish quality assessment of midnight measurements from the
intermediate observations. Other stations have gaps or negative
increments in this interval. Keep raw values. Avoid inferring intensity
within a six-hour block.

### Snow water equivalent

Compare midnight readings, UTC−8 throughout, from four nearby SNOTEL
sites between 6,750 and 8,010 feet. Each week starts three days before
the center date and ends at midnight after day seven. Compare the change
in SWE in mm with S7's area-weighted change on the hillslopes.
[Station metadata](sites.csv) · [AWDB queries and digests](sources.csv) ·
[Center days and weeks](storage.csv) · [Both models](../snow.csv)

| Week centered on | Ward Creek #3 | Tahoe City Cross | Rubicon #2 | Palisades Tahoe | S7 |
|---|---:|---:|---:|---:|---:|
| 1982-02-16 | +38 | −46 | +25 | +119 | +147 |
| 1997-01-01 | 0 | −81 | −28 | −38 | +224 |
| 2005-12-31 | +117 | +46 | +102 | +419 | +89 |
| 2017-01-08 | +287 | +135 | +264 | +325 | +447 |
| 2018-04-07 | −104 | −137 | −91 | −165 | −54 |

The 1997 comparison is particularly informative. Ward Creek and S7
have nearly equal weekly precipitation (556 vs 555 mm), yet the
modeled storage gain removes about 224 mm from the precipitation
available for liquid release. Most of the divergence starts before
January 1. The [daily model trace](../clock.csv) assigns almost all
December 29–31 precipitation to SWE. In 2017 both models retain all
January 8 precipitation. Ward Creek shows 224 mm entering the gauge
and a gain of only 25 mm in SWE that day. Rubicon, by contrast,
shows 122 mm for both. This spatial variation matters.

SWE at a snow pillow is a point measurement. Differences in terrain,
exposure, wind, catch efficiency, and local precipitation can all
contribute. No station is a basin average. Precipitation minus the
change in SWE is a screening quantity. It can include sublimation,
redistribution, measurement errors and water carried over midnight.
It cannot determine runoff or supply a calibration multiplier.

## Controlled precipitation timing

Replay the calibrated control from January 1980 and fork from the
same states at January 1, 1997 for each of 601 hills. Change only
the winter precipitation schedule on January 1 and 2. Use the original
schedule, a uniform rate over 24 hours, and the six-hour Ward Creek
fractions applied to **each hill's original daily total**. Keep all
hills synchronized in every case. Continue through January 4 to
capture recession. Keep the existing snow, infiltration, resistance
and sediment calculations. The [patch](patch.py) checks for trace
precipitation or pending tails before altering a schedule.

Use the [friction study](../mc4/hillslopes/README.md) input and
control archives. Verify the original four days on each hill against
the stored HBP payloads and compare entering soil and surface stores,
precipitation and the applied wave coefficient. Route with the
[MC4 water replay](../mc4/README.md) at n = 0.040 and the same requested
channel exchanges, at 600 s and 5 s. Include all upstream tributaries.
Compare RMS error on all 192 observations from January 1 at 00:00
through January 2 at 23:45. The observed January 1 peak occurs at
14:15. Use the original calibrated days from December 29–31 to close
the seven-day window. This event cannot establish a change in
full-record skill.

### Where the extra time goes

All 601 hills completed and the 2,404 control payloads match the
calibrated archive byte for byte. Across the 2,335 OFEs precipitation
totaled 8.468 million m³ on January 1–2 in every branch. Cumulative
liquid supply differed by less than 0.05%. The main changes were in
the timing of supply, entry into soil and retained water.

| January 1–2, million m³ | Generated | Uniform | Ward timing |
|---|---:|---:|---:|
| Liquid supply | 8.794 | 8.798 | 8.797 |
| Total entry into soil | 2.926 | 3.233 | 3.225 |
| Of which reinfiltration | 0.203 | 0.508 | 0.470 |
| Soil water at January 2 close | 13.800 | 14.125 | 14.106 |
| Mobile, retained and in transit at close | 0.152 | 0.306 | 0.243 |

By the end of January 4 the Ward branch still has 0.262 million m³
more water in the soil than the control. Allowing entry to respond
is important when lengthening the storm. A simple delay of outlet
flow would have missed that feedback. This experiment measures the
response to a different schedule within S7. It cannot establish how
much reinfiltration explains the difference from historical Fortran.

## Manual reproduction

Use the [calibration capture](../design.md#reproduction) and a fresh
scratch directory on Linux. The station comparison requires curl and
a connection for the initial AWDB extraction. Reuse a populated cache
for the same archived inputs.

```bash
study=docs/work-packages/20261222_s8_blackwood/calibration
capture=/home/workdir/blackwood-s7-11-wJBQjzfU/rerun/calibration
w=$(mktemp -d)
mkdir "$w/tree" "$w/cache" "$w/results"
p=.venv/bin/python
"$p" -B "$study/storm/stations.py" "$w/cache" "$w/results"
git archive 260dc20c | tar xf - -C "$w/tree"
"$p" -B "$study/storm/patch.py" "$w"
ln -s "$capture/friction/portable/"{control,inputs} "$w/"
(cd "$w/tree" && cargo build --release --locked)
cp "$w/tree/target/release/wepp-forest-rs" "$w/probe"
"$p" -B "$w/run.py" --workers 12
"$p" -B "$study/storm/route.py" "$capture" "$w" "$w/results"
```
