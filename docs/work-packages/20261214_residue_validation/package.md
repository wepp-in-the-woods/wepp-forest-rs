# Does even residue release improve observed storm peaks?

**Validation complete. Keep even release experimental.** Spreading unused
residue water over the day improved Cedar Creek peak error in each of nine
calendar years. It also made the underprediction of the largest Cedar
floods worse. Annual peak error increased at both independent sites.
On days carrying the most observed sediment, both schedules exported too
little at both sites. Even release widened those deficits.

The [Topanga study](../20261214_topanga_residue_timing/package.md) showed
how the timing of daily evaporation concentrates surface return in hour 24.
A lower error at one watershed cannot tell us how fast water actually
drains from litter. A change in the assumed timing also affects how much
water percolates, travels laterally and reaches the next OFE.

![Annual peak error rises at Blackwood and South Fork Bull Run, where both models also miss much of the observed high-day sediment load.](validation.png)

## Cedar Creek with frost

We held the [calibration](../20261214_cedar_calibration/frost/README.md)
fixed at Kcb 1.1, bedrock conductivity ×0.25 and groundwater recession
0.12 per day. All 864 hills ran from January 1980 through December 2003.
The original validation window is 1 January 1995 through 29 September
2003. We used the original approved daily means and newly retrieved
[USGS 14139700 discharge](https://waterdata.usgs.gov/monitoring-location/USGS-14139700/).
No gauge record entered a parameter search here.

| Sample | Count | Current RMSE (m³/s) | Even RMSE (m³/s) | Even closer |
| --- | ---: | ---: | ---: | ---: |
| Daily peak, complete half-hour record | 3,013 | 2.402 | 2.323 | 2,076 |
| Daily peak, highest observed 5% | 151 | 7.815 | 7.491 | 82 |
| Maximum within three-day storms | 71 | 8.041 | 7.654 | 42 |
| Mean flow on day after a high peak | 151 | 4.146 | 4.131 | 110 |
| Daily mean, all validation days | 3,194 | 1.513 | 1.508 | 2,206 |
| Daily mean, December–February | 781 | 2.220 | 2.214 | 466 |
| Daily mean, any modeled soil ice in current run | 752 | 2.196 | 2.189 | 445 |

Daily mean Kling–Gupta efficiency rose from **0.81299 to 0.81354**.
For high peaks the signed bias changed from −12.02% to −13.79%.
The largest observed daily mean came on 25 November 1999. The gauge
peaked at 47.29 m³/s that day. The current simulation peaked at 39.20
and even release at 37.27 m³/s. The [daily record](cedar.csv) also
shows mean flow falling from 28.96 to 28.70 against 42.76 m³/s observed.

* [Half-hourly data](gauge.py) contain 146,119 unique approved readings
  including boundary dates. We converted UTC to Pacific civil time and
  required every expected half-hour in each day, including clock
  changes. This left 181 validation days without a scored peak. No
  gap filling. Sample means differed from published daily means by
  0.011 m³/s on average in absolute value. A sampled maximum can miss
  a short instantaneous crest. The router reports a daily maximum,
  so the hour of the outlet crest remains untested.
* The 95th percentile was 8.133 m³/s. For [storm windows](storms.csv),
  take observed peaks at or above that level in descending order,
  require a local maximum and three complete days centered on the peak,
  and skip overlapping windows. Compare each schedule's maximum in that
  window. Bias fell from +10.24% to +6.47%. The timing allowance changes
  the sign of the bias. Same-day and storm scores answer different questions.
* [Yearly checks](years.csv) show lower daily peak RMSE in all nine years,
  including partial 2003. The overall daily, upper-tail and storm RMSE
  gains survive omitting any one calendar year. These overlapping tests
  are sensitivity checks on the same events.

## Independent peak and sediment records

We matched two archived production watersheds to USGS stations by outlet
location, then checked drainage area, dates and historical forcing.
Both kept their archived parameters. The measured quantity is suspended
sediment discharge. WEPP reports total export. The comparison can expose
a shortfall when even total export falls below suspended load. Agreement
in total mass alone offers weak evidence of accuracy.

| Gauge | Outlet offset | Slope area / gauge area (km²) | Hills / channels | Daily sediment comparison |
| --- | ---: | ---: | ---: | --- |
| [Blackwood Creek, CA](https://waterdata.usgs.gov/monitoring-location/USGS-10336660/) | 40 m | 26.70 / 29.01 | 586 / 306 | 1982-01-01 to 1992-09-29 |
| [South Fork Bull Run River, OR](https://waterdata.usgs.gov/monitoring-location/USGS-14139800/) | 35 m | 37.51 / 40.66 | 783 / 378 | 1982-01-01 to 1986-09-29 |

We compared raw outlet quantities without area scaling. The basins
modeled are about 8% smaller than their gauge areas. Cedar's slope
area is 19.33 km² versus 20.54 km² at the gauge. Each replay includes
1980–81 as warm-up. USGS daily statistics use 00003 for 00060 (flow)
and 80155 (suspended load). Convert ft³/s by 0.3048³ and short tons/day
by 907.18474 to kg/day. The [download script](gauge.py) checks pagination.
All daily loads were approved and unflagged. The daily tables preserve
estimated-flow flags.

### Annual floods

[USGS annual instantaneous maxima](water_year.csv) are independent of
how we binned the half-hour readings. We compared magnitudes over
October–September water years. The table retains both simulated dates
and the gauge date. Years can have different largest storms.

| Station | Water years | Peak RMSE current → even (m³/s) | Bias current → even |
| --- | --- | ---: | ---: |
| Cedar | 1996–2003 | 8.66 → 8.53 | +8.3% → +2.7% |
| Blackwood | 1983–1992 | 13.07 → 13.24 | −58.4% → −60.6% |
| South Fork Bull Run | 1983–1986 | 13.74 → 18.07 | −23.7% → −33.4% |

Cedar split four wins each. The other two basins already underestimated
floods and annual RMSE worsened in every leave-one-water-year-out check.
The Bull Run record has only four full post-warm-up water years. At
Blackwood daily mean discharge bias was about −36% under either schedule.
At Bull Run it was +3.4%. Large hydrologic errors limit what can be
inferred about the sediment mechanism.

### Sediment mass in metric tonnes

| Sample | Days | Observed suspended | Current total | Even total |
| --- | ---: | ---: | ---: | ---: |
| [Blackwood](10336660.csv) | 3,925 | 14,647 | 16,231 | 16,032 |
| Blackwood top 5% by observed load | 198 | 12,889 | 4,682 | 4,587 |
| [South Fork Bull Run](14139800.csv) | 1,733 | 3,549 | 2,512 | 2,413 |
| South Fork Bull Run top 5% | 88 | 2,874 | 839 | 814 |

[Scores](scores.csv) include all days tied at the observed 95th percentile.
Adding a day on either side of each high-load day and counting overlaps
once still leaves deficits of 57–58% at Blackwood and 66–67% at Bull Run.
Daily load MAE fell at both sites. Daily RMSE fell slightly at Blackwood
and rose slightly at Bull Run. Sediment KGE stayed negative at both sites.

The [USGS Blackwood record](https://pubs.usgs.gov/wdr/1990/ca-90/WDR-1990-vol3.pdf#page=89)
identifies 8 March 1986 as an extreme sediment day. The observed daily
mean was 26.05 m³/s and suspended load 2,458 tonnes. Both schedules
simulated about 3.14 m³/s and 5 tonnes. On 7 November 1985 at Bull Run,
the observed 38.79 m³/s and 720 tonnes compare with current 16.52 m³/s
and 17.57 tonnes, and even 15.94 m³/s and 15.71 tonnes.

## Model checks and reproduction

* We built Rust `83c9e5d4fbb6ddd6254f8e16d7a3bb4d7bf72dc4` twice.
  The [scratch patch](even.patch) reserves daily Penman–Monteith
  evaporation and puts the unused intercepted residue water into the
  top layer in 24 equal shares after hourly percolation. ET still runs
  once. Fresh passes and the corresponding Rust router were used for each
  schedule. Forest `23918d27f54dde8e45ee55b244080f1091fec517` was checked
  in the preceding Topanga experiment. These three validation replays
  used Rust only. Production sources remain unchanged.
* [Hillslope passes](passes.csv) pair 12,358,869 daily records per
  schedule by hill, receiving element, calendar year and Julian day.
  At Cedar all 383 multi-OFE hills changed surface volume on at least
  one day. Their combined surface volume fell 0.166%, lateral flow rose
  0.129% and sediment delivery fell 1.26%. We regenerated all 1,728
  Cedar passes from the OFE water reports and verified byte identity
  with the routing inputs. Both schedules recorded ice on every hill
  at least once. Across 1,904 OFEs the largest change in area-weighted
  daily ice was 0.00720 mm and in snow water equivalent 0.00000238 mm.
* [Full histories](totals.csv) include warm-up and dates beyond the
  observations. Outlet volume changed by +0.00061% at Cedar, +0.01561%
  at Blackwood and −0.00132% at Bull Run. Export changed by −1.43%,
  −1.46% and −4.32%. The table records full volume (m³), maximum
  peak (m³/s) and total mass (kg), with both daily values on the date
  of largest absolute change. Daily flow and peak are m³/s and daily
  mass is kg. Tables use 12 significant digits from Rust CSV and binary
  passes. Cedar's rerun differs from the earlier calibration by at most
  0.000210 m³/s in daily mean, on 27 November 1995. We used the fresh
  current run for every comparison.
* The [runner](run.sh) uses the Cedar frost snapshot, Blackwood
  `throbbing-sylvan` (V9002, ObservedPRISM) and Bull Run
  `mdobre-accredited-gumdrop` (V7778, GridMetPRISM). All used hourly
  balance and archived PM parameters with the stated Cedar overrides.
  The latter two archives retained their original frost flags and
  zero-pond files. We set the run lengths to the 13 and 7 calendar
  years through the final sediment year, preserving earlier forcing.
  Cedar used V7778 with frost enabled. Paired input files matched.
* Run `bash docs/work-packages/20261214_residue_validation/run.sh` from
  the Rust checkout with the local archives, USGS access, Cargo, Python
  3.12, NumPy, pandas, PyArrow and Matplotlib. Allow 20 GB of scratch
  space. The script regenerates and checks nine tables. The observation
  file SHA-256 was `32f1f93fd3fe859f55e5fa44c3c0eb4195bb4368f48715fee505fbd4dddffa8f`.
  The staged input manifests for Blackwood and Bull Run hashed to
  `98ae5f32d683083a570da746051842c8dee78b32e0cc2cbd4d4d18c669f540bc`
  and `789874a4c6897505065029ab94fe3658f408fe81ef7d4d37db1272cd8b7090e1`.

**Next action.** Trace precipitation, snow storage, runoff generation and
routing on the two largest observed sediment days above. Compare the
water delivered to channels before interpreting erosion. For residue
timing, prioritize direct wetting and drainage measurements over fitting
the release schedule to watershed peaks.
