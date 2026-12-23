# Flood peaks, storm volumes and channel roughness

[Interactive flood report](floods.html) · [Travel time](mc4/README.md) · [Event attribution](january.md) · [Calibration](README.md)

## What changes with channel roughness?

Route identical S7 hillslope histories at five values of routing Manning’s
n on all 315 channels. Keep bare-channel n = 0.030, corrected widths,
600 s routing, R3 and all other parameters fixed. The reference uses
+20% precipitation, −1.5 °C and Kcb 0.95. These tests use the same
forcing even when a separate calibration objective prefers another case.

| n | Daily NSE | KGE | Jan 1, 1997 crest (m³/s) | Time | Week (million m³) | Sediment (t) |
|---:|---:|---:|---:|---:|---:|---:|
| 0.040 | 0.5616 | 0.7586 | 147.17 | 11:30 | 7.258 | 1,299 |
| 0.050 | 0.5614 | 0.7586 | 147.17 | 11:30 | 7.258 | 1,225 |
| 0.060 | 0.5613 | 0.7585 | 147.19 | 11:30 | 7.257 | 1,180 |
| 0.080 | 0.5610 | 0.7585 | 147.30 | 11:30 | 7.257 | 1,118 |
| 0.100 | 0.5607 | 0.7584 | 147.59 | 11:30 | 7.256 | 1,059 |
| USGS | | | 83.25 | 14:15 | 13.065 | 14,647 |

[Complete results](roughness.csv) use discharge from 1982–2025 and
total modeled export versus suspended load through September 29, 1992.
The sediment column is independent of the January flood. Increasing n
reduces an already low sediment yield. The [interval experiment](mc4/README.md)
isolates why daily flow is so insensitive to channel resistance at flood stage.

## Which events are missed?

Select the 50 largest observed daily means in descending order, with
at least seven days between centers. Ties go to the earlier day.
Use the highest modeled daily mean within one day either side of each
center and the volume in its centered seven days. Report the difference
of sums relative to the observed sum. Daily means and instantaneous
crests answer different questions. None of these weeks contain a
flagged Fortran discharge/peak inconsistency at this forcing.

| [Event set](high-flow-events.csv) | Daily bias, 260430 / S7 | Week bias, 260430 / S7 | Weeks with less S7 water |
|---|---:|---:|---:|
| Top 20 | −27.4% / −29.8% | −20.8% / −29.3% | 19 |
| Top 50 | −20.3% / −24.3% | −16.7% / −23.1% | 42 |

In the top 20 weeks the outlet difference is 8.898 million m³.
[Hillslope passes](aggregate.csv) already differ by 8.810 million m³,
of which 5.220 million m³ is lateral and 3.590 million m³ is surface.
The baseflow difference is 205 m³. Changing downstream travel time
cannot recover most of the missing water. The [event trace](january.md)
separates the native water balance defect, snow storage, storm timing
and routing.

For [43 complete water years](flood-peaks.csv) after warm-up,
S7 at 0.040 has its maximum within one day of the observed annual peak
only ten times. Nineteen simulated maxima occur in October–December
compared with four observed. The median simulated/observed ratio is
4.03 comparing separate annual maxima, 0.81 using the simulated maximum
within one day of the observed peak and 0.71 on the observed day.
A large annual crest can coexist with a badly missed observed storm.

## Observation clock and coverage

Use [USGS continuous discharge](https://api.waterdata.usgs.gov/ogcapi/v1/collections/continuous)
at station 10336660. The [request log](observation_sources.csv) records
queries and digests. Map timestamped readings to UTC−8 throughout the
year. Keep civil dates on daily data and older date-only peak records.
The [nine timed annual peaks](annual_time_check.csv) in WY 2017–25
match continuous readings at their UTC timestamps. Eight move to the
preceding date on this clock. Preserve the [source dates](peak-clock.csv).
A model hour on a generated storm and a gauge timestamp need not refer
to the same part of a real storm.

The [108 windows](windows.csv) merge the 50 daily centers with the
43 observed and 43 S7 annual peak dates. Some windows overlap. Use the
top 50 alone for the independent event screen. [Coverage](coverage.csv)
includes all original samples, flags and missing quarter hours.
87 windows have readings, including 39 of the top 50. Nineteen of
those 50 have complete quarter-hour coverage. To compare on a common
grid [sample the model](sampled.csv) by linear interpolation at observed
quarter hours, leaving gaps missing. Include flagged samples. This gives
23,972 comparisons per run across 39 weeks.

| Case | Pooled RMS error (m³/s) | Median week MAE (m³/s) | Median ratio of sampled maxima |
|---|---:|---:|---:|
| 260430 original | 6.47 | 3.08 | 0.54 |
| 260430 adjusted | 7.88 | 2.89 | 0.76 |
| S7 original | 8.09 | 3.71 | 0.63 |
| S7 adjusted | 10.32 | 3.37 | 0.93 |
| S7 adjusted, n = 0.100 | 10.38 | 3.39 | 0.93 |

The higher-precipitation, colder threshold case improves median
sampled peak magnitude and typical week error, while large individual
errors increase the pooled RMS error. Native hydrographs come from
printed channel output. Retain the [native warning](../paired.md#fortran-outlet-peak-warning)
for annual peaks. The in-sample daily objective does not measure
instantaneous timing or shape.

### How far can retiming alone go?

For each complete week, sort the 672 observed rates and the 672
simulated rates separately, then pair them in ascending order.
This minimizes squared error over **every possible rearrangement**
of the sampled simulated values within that week. Swapping any two
out-of-order matches reduces or preserves their squared error.
The procedure gives the model more freedom than a single time shift.
It preserves all sampled magnitudes. It cannot represent attenuation,
changes in runoff generation or water moving across week boundaries.

Across the 19 complete weeks, adjusted S7 at n = 0.040 has RMS error
10.12 m³/s. Even the optimal rearrangement leaves 7.26 m³/s, or **51.4%
of squared error**. The RMS of week mean biases is 3.38 m³/s and the
RMS of centered differences between sorted values is 6.42 m³/s.
These two contributions add in quadrature to the remaining error.
Using every available quarter hour across 39 weeks leaves 62.6%
of squared error, subject to incomplete sampling. On the 671 observed
January 1997 points the best rearrangement leaves 23.48 of the original
26.02 m³/s RMS error. Daily calibration can improve volume bias while
excessively high, short-lived pulses persist.

## How much of the peak is already in the passes?

For each seven-day window form the [surface inflow series](arrivals.py)
from the ten-minute volume bins of all 601 passes. Divide its maximum
by the sum of each hill's separate maximum in the same week. A ratio of
one means all individual maxima can occur simultaneously. Broad or flat
crests can give high ratios even if individual first peak times differ.

| Adjusted forcing | Combined peak (m³/s) | Sum of maxima | Ratio | Hills supplying half the crest |
|---|---:|---:|---:|---:|
| Jan 1, 1997 | 178.33 | 179.92 | 0.991 | 139 |
| Dec 31, 2005 | 329.32 | 337.04 | 0.977 | 134 |
| Oct 24, 2021 week | 189.23 | 317.23 | 0.597 | 92 |

The median [ratio](synchrony.csv) across the largest 20 observed days
is 0.838. On those same dates with the original forcing it is 0.751.
On Jan 1, 1997 the highest surface bin ends at 10:00, with 54.9% of
its volume coming from hills whose first individual maxima are within
30 minutes of it. The [winter input](../../../../src/continuous/winter.rs)
uses the day of year to [choose the storm start](../../../../src/continuous/solar.rs).
The [January clock](clock.csv) gives all hills the same ten hours from
midnight. This is a source of synchronization. Measured storm timing
would be needed to establish the error in this assumption. On other
dates the assumed start, duration, snow release, and spatial overlap
can differ substantially. [Weather and surface totals](drivers.csv)
include SWE change, with end minus opening positive for storage.

## Manual reproduction

Use the [archived calibration tree](design.md#reproduction). The
following commands describe the order for a fresh tree after the eight
cases. The four new reroutes require unused working directories. Only
the optional USGS download requires the network.

```bash
p=.venv/bin/python
study=docs/work-packages/20261222_s8_blackwood/calibration
dest=$(mktemp -d)
"$p" -B "$study/roughness.py" "$capture"
"$p" -B "$study/floods.py" "$capture" "$dest"
"$p" -B "$study/observations.py" "$dest/windows.csv" "$capture" --fetch
"$p" -B "$study/arrivals.py" "$capture" "$capture/final-roughness"
"$p" -B "$study/hydrographs.py" "$capture" "$dest"
```

The last command expects the cached `continuous/observations.csv` and
five `roughness/profiles` histories under the capture. The original
`roughness/profile.py` copies runs into scratch and changes only the
first digit of `chan.inp` from 1 to 3 to request every outlet interval.
`Foriginal` and `F040` use the native baseline and adjusted forcing.
`Roriginal`, `R040` and `R100` use S7 `e8f69f07` with original and
adjusted inputs, the last with routing n = 0.100. Both native reports
match their daily event files after the headers. Each Rust reroute
matches its original sediment budget and daily event table. All five
profiles include 2,419,488 ten-minute endpoints at element 916.
The ten-minute surface arrivals for all 800 dates in each forcing case and the daily peaks and volumes for all five roughnesses matched `260dc20c` exactly. Use the archived
profiles with the final sediment results. The [January CSV](jan1997-10min.csv)
uses interval endpoints. The entering midnight has no preceding
surface bin in that window.
