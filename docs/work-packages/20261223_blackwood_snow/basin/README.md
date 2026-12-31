# Blackwood Creek · Hourly Harder–Pomeroy basin trial

23 December 2026 · [Snowpack and streamflow](phase.html) · [Original controls](../blackwood.html) · [Work package](../package.md) · [Phase implementation](../phase.md)

**Keep the legacy rule as the default.** In this calibrated basin,
hourly Harder–Pomeroy improved total runoff and reduced the April 2022
snow deficit. It also left far more water in snow through May, missed
major floods and delayed the spring hydrograph. Both Rust modes give
the same decision. These results apply to this coupled implementation
with the Blackwood climate files and fixed S12 calibration.

## Streamflow and timing

| 1982–2025 | Daily NSE | Daily KGE | RMSE (m³/s) | Volume bias | Monthly NSE | Volume (million m³) |
|---|---:|---:|---:|---:|---:|---:|
| Distributed legacy (D) | 0.620 | 0.770 | 1.133 | −2.42% | 0.765 | 1,358.69 |
| Distributed hourly (HD) | −0.276 | 0.441 | 2.075 | −0.29% | −0.255 | 1,388.40 |
| Standard legacy (S) | 0.620 | 0.771 | 1.132 | −2.41% | 0.766 | 1,358.91 |
| Standard hourly (HS) | −0.270 | 0.444 | 2.070 | −0.26% | −0.247 | 1,388.75 |
| wepp_260430 (F) | 0.546 | 0.768 | 1.238 | −2.21% | 0.752 | 1,361.72 |

Negative daily NSE means the candidate produced more squared error than
using the mean observed flow every day. Removing gauge estimates and the
eight Fortran warning dates leaves D at 0.641 and HD at −0.278.
HD reduced daily squared error in 35 of 44 November–December periods,
10 of 44 April–July periods and 11 of 44 full calendar years.

| Mean discharge, equivalent mm | USGS | D | HD | S | HS | F |
|---|---:|---:|---:|---:|---:|---:|
| November–December | 72.54 | 147.73 | 71.57 | 147.99 | 71.46 | 155.73 |
| January–March | 206.51 | 287.96 | 66.85 | 288.30 | 66.82 | 307.41 |
| April–May | 540.54 | 377.01 | 272.77 | 378.18 | 274.82 | 384.26 |
| June–July | 337.15 | 296.67 | 668.94 | 295.44 | 668.23 | 266.76 |
| April–July | 877.70 | 673.68 | 941.71 | 673.62 | 943.05 | 651.02 |
| Annual | 1,190.64 | 1,161.79 | 1,187.19 | 1,161.98 | 1,187.49 | 1,164.38 |

**The seasonal totals hide opposing errors.** Half the April–July
volume arrived 47.32 days after April 1 at the gauge, 47.86 in D and
65.30 in HD. The flow centroid shifted from 0.54 days late to 17.07 days
late. In April–May HD received 608.56 mm of rain plus melt against
589.57 in D. Entering soil water was only 144.12 mm versus 303.30.
Soil storage rose 190.12 mm versus 29.92. Lateral flow fell from 296.15
to 220.52 mm. HD ended May with 784.22 mm SWE versus 269.37 in D and
released 778.48 mm of liquid in June–July versus 304.20. The 2022
April–July total improved from 341.93 to 540.36 mm against 622.79
observed. That year alone gives a misleading picture of long-term timing.

## Rain and snow by storm

In the [interactive phase report](phase.html), **Snow & flow** puts
basin SWE, SNOTEL versus hill SWE, and outlet flow on the same calendar.
The 43 complete water years run from October 1982 through September
2025. The initial view highlights April 9, 2022. Basin lines average
all modeled OFEs. Choose a grid date for the separate shared-cell
comparison. The daily CSV contains both sets of means.

**Rain or snow?** shows the two Rust phase rules before snowpack mixing,
melt or retention. Choose a study interval or enter any inclusive range
in 1982–2025. **Storm split** opens the wet spell containing the chart
date, or the day itself when dry. A wet spell includes consecutive dates
when any of the four Rust basin histories received precipitation. A dry
day in all four separates spells. This descriptive grouping keeps the
calendar fixed across switches. It can combine separate meteorological
storms. The selector offers the full basin and four station hills.
The basin ledger always covers all hills. Fortran contributes historical
SWE and flow. Its saved outputs do not provide the hourly split.

| Distributed interval | P | Legacy rain | Legacy snow | H–P rain | H–P snow | H–P liquid |
|---|---:|---:|---:|---:|---:|---:|
| Dec 29, 1996 – Jan 4, 1997 | 555.40 | 533.23 | 22.17 | 500.00 | 55.39 | 161.65 |
| Dec 31, 2005 – Jan 1, 2006 | 184.41 | 137.63 | 46.78 | 121.35 | 63.06 | 43.68 |
| Jan 8, 2017 | 192.11 | 192.11 | 0.00 | 110.75 | 81.36 | 0.00 |
| Jan 8–9, 2017 | 243.73 | 205.29 | 38.44 | 111.18 | 132.55 | 0.42 |
| Apr 6–8, 2018 | 109.92 | 109.92 | 0.00 | 108.72 | 1.19 | 45.15 |
| Oct 24–25, 2021 | 340.77 | 325.48 | 15.29 | 180.24 | 160.53 | 175.45 |

All terms are mm water equivalent. The January rows overlap. The two
rules agree on total received precipitation for these windows at the
displayed precision. During April 6–8, 2018 the candidate classified
only 1.19 mm as snow, yet storage increased 64.77 mm. Even if every
millimetre of snowfall remained, the pack also had to retain at least
63.57 mm of the incoming rain. This lower bound follows from rain
minus all liquid released. It cannot identify the age of released water.
There is no direct basin-wide observation of precipitation phase.

Between October 1, 2021 and April 9, 2022 the coupled HD run classified
806.85 mm as snowfall against 390.91 in D, with 1,264.40 mm received.
This differs from applying the candidate to the legacy activation history.
Each run's own snow state determines when the winter routine runs.

### Hourly replay

[partition.py](partition.py) builds [a scratch probe](probe.rs) with the
repository's CLIGEN adapter, slope and soil readers, solar geometry,
phase solver and winter routine. It instruments a copy of the winter
routine to sum hourly rain and the frozen remainder of incoming water
immediately after the phase choice. The shared model sources are unchanged.
Nonwinter precipitation is rain. Both modes start in January 1980 and
retain their production water precision, pending arrivals, temperature
smoothing and daily climate-file dew point. These decks use generated
storms with frost disabled. Dispatch uses each run's archived opening
snow presence. Plant cover enters the melt calculation after the split.

All 601 hills reproduced WAT precipitation exactly on every OFE-day
in D, HD, S and HS. For 2,309 of 2,335 OFEs, canopy cover was constant
in the event records. The replay also matched all published daily SWE
and RM values exactly on those OFEs. For the 26 with varying cover,
only the pre-melt split is used. The report takes all snow stocks and
liquid releases directly from the archived runs. Basin daily rain plus
snow matched precipitation within 0.000011 mm, with zero omitted trace
water. [Daily partition](partition.csv) contains water depths in mm.
The optional H-number prefix denotes a station hill. Unprefixed columns
use hillslope area across all 601 hills.

## Floods and sediment

| Daily mean, m³/s | USGS | D | HD | S | HS | F |
|---|---:|---:|---:|---:|---:|---:|
| Jan 1, 1997 | 56.63 | 23.75 | 3.47 | 22.70 | 3.13 | 41.38 |
| Dec 31, 2005 | 37.94 | 41.27 | 0.88 | 39.80 | 0.76 | 42.85 |
| Jan 8, 2017 | 19.96 | 1.34 | 0.36 | 1.33 | 0.36 | 1.47 |
| Apr 7, 2018 | 18.24 | 2.33 | 0.52 | 2.26 | 0.50 | 2.29 |

For the 20 largest observed events the peak bias worsened from −38.04%
to −85.66% even with one day of timing tolerance. Seven-day volume bias
worsened from −26.52% to −79.00%. The largest HD error was −53.16 m³/s
on January 1, 1997. The largest HD − D change was −40.39 m³/s on
December 31, 2005. On December 30, HD released 3.10 mm against 154.68
mm in D. The two-day interval starting December 31 opened with 888.88 mm SWE in HD
versus 179.18 in D. Of 184.41 mm received across those two days, net
snow storage rose 140.73 mm in HD versus 37.67 in D.

On January 8–9, 2017 HD released 0.42 mm of liquid from 243.73 mm
received. On April 6–8, 2018 HD stored another 64.77 mm and discharged
5.63 mm against 105.21 at the gauge. At the closest model closes
SNODAS implies −58.40 mm of storage change versus about +64.8 mm
for HD and −8.53 for D. Pairing the grid a day earlier still gives
a gain for HD. On January 8, 2017 HD gains about 192 mm or 61 mm
depending on the pairing, against +52.79 mm in SNODAS.

Over the shorter sediment record, HD increased total export from
926.79 to 1,131.92 t versus 14,647.38 t observed. Export within the
36 events fell from 499.59 to 209.86 t against 13,237.64 t observed.
The annual flow bias gives little information about sediment delivery.

## Balance checks and decision

Across the 44 scored years both distributed runs received 80,291.51 mm.
HD opened with 901.27 mm SWE after initialization versus 128.48 in D,
and closed with 156.08 versus 46.54. The different net drawdown
accounts for HD's extra 663.25 mm of liquid. HD also used 587.14 mm
less ET over the record. October 1, 2021 through April 9, 2022 began
bare in both runs. From 1,264.40 mm precipitation HD released 1,056.78
and retained 207.62 mm on the WAT area. D retained 18.53 mm. The
189.09 mm increase is retained water, which can include rain.

Both depth checks passed on 39,232,670 OFE-days each. The largest
absolute OFE snow residuals were 0.000247 mm (HD) and 0.004929 mm (HS).
Basin daily snow residuals stayed below 0.000108 mm. The HD hillslope
remainder reached +1.249 mm on November 10, 1983 and summed to +0.782 mm
over the scored period. Daily groundwater residuals stayed below
0.00000003 mm. Maximum routing ledger residuals were 0.928 m³ and
0.628 m³. The reconstructed HD routing discrepancy reached 1.318 m³.
Maximum sediment ledger and class residuals were below 0.000000001 kg.
Both histories met the 600 s interval volume bound. See [audit](audit.csv)
and [run checks](runs.csv) for signed balances, precision and hashes.

**Next experiment for review.** Prioritize December 30–31, 2005,
January 8, 2017 and April 6–8, 2018. Hold the entering snow mass, depth,
density, temperature and hourly arrival fixed in a scratch routine test.
Record fractional snowfall, liquid rain, melt, rain held, outflow and
the signed heat terms separately. Check the [retention branch](../../../../src/continuous/winter.rs#L290-L316)
around 350 kg/m³ with independent pack drainage observations. Repeat
with each history's actual opening state to measure antecedent effects.
Check storm humidity and phase against local measurements where possible.
This replay cannot separate the phase calculation from its feedback
through winter activation, pack density, soil and release. Keep the
S12 calibration and opt-in setting unchanged pending operator review.

## Snow evidence

**More stored snow reduced the April SWE deficit.**
At the same precipitation, HD cut the April 9 deficit by 188.18 mm.
It started March above the survey, then lost 318.39 mm by April 9
against 165.77 mm in the grids. After further storms HD was high again
in May. The sign sequence holds in each of the three elevation bands
at the final flight closes. HD and HS agree to 0.01 mm on these basin means.

| Survey close in 2022 | ASO SWE | D | HD | F | ASO depth | HD depth |
|---|---:|---:|---:|---:|---:|---:|
| March 11 | 456.91 | 237.03 | 524.84 | 236.88 | 1.192 | 1.623 |
| April 9 | 291.14 | 18.27 | 206.45 | 14.76 | 0.596 | 0.590 |
| May 14 | 296.30 | 103.45 | 413.63 | 92.39 | 0.583 | 1.336 |

SWE is in mm and depth in m. Across the full flight timing brackets HD
gave 524.84–525.35, 206.45–243.78 and 413.63–422.57 mm. On April 9
the mean depths nearly agree while the fraction of cells with positive
SWE is 66.62% in HD versus 93.76% in ASO. Depth alone hides a mismatch
in the distribution and water content of the pack. Between April 9 and
May 14, ASO gained 5.16 mm and HD gained 207.19 mm. Check both
loss and replenishment before choosing an accumulation adjustment.

**SNOTEL gives a different answer depending on the measure.** Mean
absolute annual peak error fell on four of seven pairs. Daily SWE and
depth RMSE rose on all seven. At Ward Creek / H195 the observed mean
annual peak was 946.95 mm, D gave 601.34 mm and HD gave 1,221.29 mm.
Mean peak timing shifted from 18.4 days early to 9.5 days late.
Daily SWE RMSE increased from 233.88 to 357.31 mm. At Rubicon / H417
it increased from 143.34 to 487.11 mm. These are point-to-hill comparisons.

On Ward Creek's original 104 wet, bare-start days, the station gained
596.90 mm, D gained 169.95 and HD gained 655.93. On the 90 dates when
HD also began bare with precipitation, gains were 436.88, 129.39 and
416.76 mm. Daily mean absolute error barely changed (3.92 to 3.94 mm).
Only eight of those days had all four V flags. On 471 wet days with
snow already present, the station gained 8,255 mm, D gained 7,611 and
HD gained 11,723. HD released only 128 mm against 4,240 in D. The
excess gain persists on 229 V days, including 51 with observed gain
above reported precipitation. On 682 dry days with snow, D lost
1,482 mm and HD lost 556 mm while the pillow gained 25 mm. These
nonconsecutive changes describe conditional samples.

**The largest daily precipitation shift was a receiving-time difference.**
On March 7, 1986 H1 OFE 1 opened bare in D and with 881.96 mm SWE in
HD. Minimum temperature was +0.5 °C. The [winter dispatch](../../../../src/continuous/driver.rs#L628-L638)
kept HD in winter processing. Its [arrival clock](../../../../src/continuous/winter.rs#L101-L137)
received 10 of the storm's 19 hours on March 7. Of 83.52 mm, 43.96 mm
arrived that day and 39.56 mm carried into March 8. D received all
83.52 mm on March 7. Both [two-day totals](timing.csv) are 109.56 mm.
Fixed climate inputs therefore do not guarantee identical daily WAT P.

## Design

We changed the precipitation phase selector in every hillslope run file
and in the watershed run file. The candidate uses hourly air temperature
and the daily climate-file dew point during winter processing. Both Rust
modes retained the [S12 inputs and calibration](../../20261223_blackwood_diagnosis/calibrated/methods.md),
including positive precipitation ×1.20, hourly water balance, the selected
soils and channel settings. The experiment used the same climate files
throughout. It involved no parameter fitting or independent holdout.

| Key | Hydrology | Phase | Source |
|---|---|---|---|
| D | Distributed, primary control | Legacy threshold −1.5 °C | Rust `fd748085` |
| HD | Distributed | Hourly Harder–Pomeroy | Rust `e4b37223` |
| S | Standard, paired control | Legacy threshold −1.5 °C | Rust `fd748085` |
| HS | Standard | Hourly Harder–Pomeroy | Rust `e4b37223` |
| F | Historical WEPP Forest | Historical threshold | wepp_260430 `dac3c950` |

HD − D and HS − S include feedback through snow, soil and streamflow
over the full history. F also differs in storm placement, drainage and
other implementation details. The candidate was built at `26bb055a`,
a documentation-only child of `e4b37223`. We reused the three archived
controls. The current executable reproduced the S12 H195 and H417
binary passes with the default selector in both hydrology modes. Their
four candidate passes also matched the [two-hill replay](../phase.md#two-hill-replay).

## Measurements and accounting

- All histories start on January 1, 1980. Compare outlet 916 with USGS
  10336660 for 1982–2025 after two initialization years. Divide daily
  outlet volumes by 86,400 s. No area adjustment enters the flow scores.
  Use 26,579,114.31 m² of hillslopes for equivalent water depths on both
  sides. The model area is 8.12% smaller than the gauge basin.
- [Daily flows](daily.csv) contain the two new series in m³/s. Join them
  by date to the [observations and controls](../../20261223_blackwood_diagnosis/calibrated/daily.csv).
  [Scores](scores.csv) include the 16,071 daily means, 528 equally
  weighted monthly means, subsets excluding estimated or flagged dates
  and seasonal scores. Original KGE uses correlation, variability and
  mean ratios. Monthly volume is left blank because months differ in length.
  [Years](years.csv) and [means](means.csv) measure timing in days from
  the first day of each period, starting at zero. The centroid weights
  days by flow. The half date is the first cumulative 50% crossing.
- [Floods](floods.csv) use the [same observed centers](events.csv) as S12,
  ranked separately by season with a seven-day minimum separation.
  Compare the observed daily mean with the maximum daily mean within one
  day and compare centered seven-day volumes. Aggregate bias uses sums.
  The [sediment comparison](sediment.csv) uses the S12 suspended-load
  record and its 36 windows. Simulated export includes all sediment classes.
- [Stations](stations.csv) and [annual peaks](peaks.csv) use the same
  complete, unshifted water years as [S13](../snow/methods.md). Take
  the first maximum of each series independently. SWE is in mm and
  physical depth in metres. Each error uses observed days with data.
  Repeated hills and sites limit independence. [Conditions](conditions.csv)
  fix the S13 November–December sample outside the 20 largest observed
  event weeks. The common sample additionally requires HD to match
  observed wet/dry status and snow presence at opening. The last sample
  requires V flags at both endpoints for precipitation and SWE.
- [Grids](grids.csv) retain the [S13 footprints and clock checks](../spatial/README.md).
  The 50 m ASO surveys cover 29,393 shared 30 m hillslope cell centers.
  SNODAS uses all 29,532 centers. Repeated coarse pixels are dependent.
  Grid means and WAT area means have different spatial support. ASO
  derives SWE with modeled density. The April report cites ±0.08 m
  long-term depth uncertainty. No basin SWE error distribution is known.
  SNODAS assimilates observations and is sensitive to clock alignment.
  No May 2023 survey was available here.
- [Water](water.csv) uses the WAT area and terminal PASS volumes. Periods
  without dates are means of 44 totals. Dated rows overlap. Subtract rain
  plus melt (RM) and ΔSWE from received precipitation for the snow
  residual. RM combines rain and snowpack release. It cannot identify
  snowfall or melt separately. Subtract Δsoil, ET, deep loss, surface
  and lateral export from RM for the unassigned remainder. Add baseflow
  once to surface and lateral export, then add net routing and channel
  exchange to recover the outlet.
- [Detailed candidate budgets](budgets.csv) and [extrema](audit.csv)
  use the [S13 ledger definitions](../outlet/README.md), including
  interception carryover, groundwater and channel stocks. The hillslope
  remainder includes unpublished storage and transfer timing. Report
  its sign without treating it as measured infiltration. Units are mm
  except routing volumes in m³ and the outlet contrast in m³/s.
  [Run checks](runs.csv) cover the full 16,802 days, including startup.
  [Distributed](D-checks.csv) and [standard](S-checks.csv) pass checks
  include the largest absolute daily snow gap per hill, signed in mm,
  with its OFE and date. Consecutive closes start January 2, 1980.

## Verification

Both model runs exited successfully. Wall times were 19 min 20 s for
distributed and 16 min 20 s for standard. They shared a host with unequal
worker counts and different periods of contention. These timings cannot
measure relative model cost. We discarded an interrupted first launch
and restarted both histories from 1980 in fresh directories.

The archived S12 run file and pass hashes matched on all 1,202 hillslope
runs. We reproduced the S13 baseline, 40 original tables and four
spatial tables. A second extraction from the completed candidate runs
matched all published trial tables. The [original S13 report](../blackwood.html) is byte-identical to
`26bb055a`. The [phase report](phase.html) is a separate offline file. Chrome checks cover the offline file and the
Pages build at 390 and 1,350 pixels, including keyboard controls, links,
chart inspection and CSV downloads.

## Reproduce

Use the [project Python environment](../../../python.md), the
[S12 archive](../../20261223_blackwood_diagnosis/calibrated/methods.md)
and the S13 [station and flow](../snow/methods.md) and
[spatial](../spatial/README.md#reproduction) scratch products. These are
manual checks. Keep outputs on a filesystem with room for both histories.
Run from the repository root. The original scratch paths on this host were

```sh
s=docs/work-packages/20261223_blackwood_snow
archive=/home/workdir/blackwood-three-TOsLHmyQ
work=/home/workdir/blackwood-hp-DGLoiItw
project=/wc1/runs/gr/graceful-ratification
grids=/tmp/blackwood-check-1vK10b
original="$work/recheck"
```

For a fresh replay, choose empty working directories and supply the same
archived S12 and S9.3 histories and terrain. The spatial verification can
reuse cached NOAA and USGS responses. The two Rust batches use 39 and
seven hill workers, respectively, and 16 routing threads each.

```sh
work=$(mktemp -d /home/workdir/blackwood-hp-XXXXXXXX)
original="$work/recheck"
grids="$work/grids"
bash "$s/verify.sh" "$archive" /home/workdir/s93-1mMmBWLE "$original"
bash "$s/spatial/verify.sh" "$project" "$archive" "$grids"
bash "$s/basin/replay.sh" "$archive/P25/base" "$work"
```

To analyze completed simulations, start here. [analyze.sh](analyze.sh)
reads the completed histories, regenerates the analysis tables, compares
them to this revision and rebuilds both standalone reports. The
executable hash in runs.csv is build-specific. If it differs on another
toolchain, check the input, pass and daily output hashes separately.

```sh
bash "$s/basin/analyze.sh" "$archive" "$work" "$original" "$project" "$grids"
```

[hills.py](hills.py) compares all 3,015 files per mode to the corresponding
S12 decks, allowing only one phase selector per run file. The input digests
hash sorted file names, each followed by a zero byte and the raw SHA-256
of its contents. It checks every run file and pass against the manifest,
matches calendar and OFE order, and checks depth × density against WAT
SWE within the [publication precision bound](../spatial/depth.py).
[maps.py](maps.py) checks the original coverage and observation columns
before appending candidate values. [evaluate.py](evaluate.py) checks
outlet volumes against the channel water history and exported sediment
against the routing ledger.

To repeat only the phase extraction and [report build](render.py) after
the basin analysis, run

```sh
.venv/bin/python -B "$s/basin/partition.py" "$archive" "$work"
cmp "$work/analysis/partition.csv" "$s/basin/partition.csv"
.venv/bin/python -B "$s/basin/render.py" "$work/analysis" "$work/phase.html"
cmp "$work/phase.html" "$s/basin/phase.html"
```

The renderer reads the original S13 report, saved trial tables and
eight hash-checked station-hill histories. The [browser checks](../snow/methods.md#interactive-report)
exercise both reports in the site and offline.
