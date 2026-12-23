# MC4 travel time at Blackwood Creek

[Interactive curves](../travel.html) · [Time steps](timesteps.csv) · [Friction](friction.csv) · [Isolated reaches](isolated/README.md) · [Full roughness sweep](../floods.md)

**The ten-minute interval masks the roughness response in short reaches.**
It also adds delay. Removing most of that delay makes the January 1997
flood arrive even earlier and with a higher crest. Keep the hydraulic
question separate from the timing and duration of hillslope delivery.

## Controlled tests

1. The [pulse tests](isolated/README.md) hold volume and geometry fixed.
   On an isolated upstream pulse starting and ending dry, the accepted
   endpoint must have enough water for both adjacent half intervals.
   This puts a lower bound of half a step per reach on centroid delay.
   There is no such general bound on the peak time in an actual flood.
   Splitting reach 759 into 20 pieces without changing its overall
   geometry raises the 600 s lag at n = 0.040 from 8.7 to 100.0 minutes.
   At 5 s the lags are 7.7 and 8.0 minutes. The 58-reach path and
   an independent Manning calculation show the same time scale issue.
2. Replay the coupled history from 1980 for [the matched forcing](../design.md)
   at n = 0.040 and 0.100. Capture all 315 reaches before the test
   windows. Reroute the whole tree, recomputing tributaries, hydraulic
   geometry, reference flow, cell count, signed undershoot, accepted
   endpoints and storage. Keep each external head and side inflow
   constant within its original 600 s interval. Divide the prescribed
   exchange volume equally among substeps and reduce withdrawals
   exceeding the available supply. Record the reduction separately.
3. Compare the separate histories with a third run at n = 0.100 that
   starts from the n = 0.040 channel state and shares its prescribed
   exchanges. `history_n` identifies the source of those quantities.
   Except for this substitution, each pair shares the same upstream
   weather and hillslope delivery. Keep the running reference window
   at one day by rescaling expiry indices. This changes MC4's internal
   time and associated spatial grid together. The 101-cell limit still
   applies. A finer solver interval cannot recover within-bin forcing.
4. In the friction experiment only, replace four days of head and side
   inflow. Reassemble hillslope surface, lateral, tile and groundwater
   in reach order, including the 1 ha groundwater entry rule. Require
   the ×1 reconstruction to reproduce every original binary32 head
   and side rate and both output files for the 600 s control. Hold
   opening state and requested exchanges at n = 0.040 in *all* friction
   contrasts. End the analysis on January 4.

No study parameter enters the CLI. The internal-clock and friction
runs evaluate **water only**. The [production sweep](../roughness.csv)
keeps sediment on its accepted 600 s water intervals. Do not extrapolate
its sediment totals to a refined solver.

| Test | First day replayed | Last day | Seven-day center |
|---|---|---|---|
| Largest observed daily flow | 1996-12-01 | 1997-01-08 | 1997-01-01 |
| Second largest | 2005-12-01 | 2006-01-08 | 2005-12-31 |
| Rain stored by snowpack | 2016-12-01 | 2017-01-14 | 2017-01-08 |
| Low runoff despite liquid supply | 2018-03-01 | 2018-04-14 | 2018-04-07 |
| Autumn flood | 2021-09-01 | 2021-10-31 | 2021-10-24 |

## January 1, 1997

Pairs below use n = 0.040 / 0.100 and their own full histories. Times
are on the model clock. The [USGS series](../coverage.csv) has 96
quarter-hour observations on January 1, with a maximum of 83.25 m³/s
at 14:15 Pacific standard time. At peak rate, observed daily volume
would last 16.3 hours. The model supplies just 6.3 equivalent hours
at 600 s and 5.3 at 5 s for n = 0.040.

| Step (s) | Crest (m³/s) | Time | Seven-day centroid lag (min) | Outlet limited (%) |
|---:|---:|---:|---:|---:|
| 600 | 147.17 / 147.59 | 11:30 / 11:30 | 157.88 / 157.15 | 95.64 / 83.01 |
| 300 | 166.93 / 166.77 | 10:20 / 10:20 | 78.22 / 83.82 | 81.58 / 61.10 |
| 150 | 172.47 / 172.73 | 09:55 / 10:00 | 41.24 / 49.37 | 59.71 / 43.44 |
| 60 | 174.30 / 171.99 | 09:11 / 09:42 | 21.27 / 34.11 | 32.27 / 13.88 |
| 30 | 176.34 / 172.00 | 09:06:30 / 09:18:30 | 16.69 / 30.93 | 12.88 / 5.71 |
| 15 | 176.97 / 172.27 | 09:05:45 / 09:18:15 | 15.15 / 30.63 | 5.35 / 0 |
| 5 | 177.14 / 172.47 | 09:05:30 / 09:19:50 | 15.04 / 30.59 | 0 / 0 |

[Reach::solve](../../../../../src/channel.rs) limits a candidate discharge
when it would overdraw the available water including the next half
interval. Counts use all reach intervals with positive reference flow
on the center day. At 600 s, 93.3% / 78.7% have full reach travel
time below 300 s. At 5 s none are below 2.5 s. Percentages count
intervals equally, irrespective of volume. The cap protects conservation.
Disabling it would allow negative stocks.

The lag integrates the exact first moment of the piecewise linear outlet
minus that of the piecewise constant external supply over seven days.
It includes effects of opening and closing stocks and exchanges. It
is neither a tracer residence time nor the historical WEPP TOC.
The short intervals bring out a 15.55 minute difference in this lag.
The 15 to 5 s change is under seven seconds at each roughness for
this flood. Instantaneous maxima can move between neighboring crests.

Both histories receive 7.248 million m³ of hillslope water. At 5 s
and n = 0.040, net exchange adds 31,771 m³, channel stock grows by
8,103 m³, and export is 7.272 million m³ against 13.065 million m³
observed. Repeating n = 0.100 at 5 s from the lower roughness history
changes the crest by less than 0.001 m³/s and one 5 s step.

### The two pulses on the model clock

The [ten-minute series](../jan1997-10min.csv) shows a more consequential
difference than the hour of the largest ordinate. At the reference
roughness S7 nearly stops between two large waves. The gauge maintains
high discharge overnight. All entries are m³/s. Surface denotes the
ten-minute mean ending at the stated time. The other columns use
the instantaneous or modeled endpoint values.

| Model time | Gauge | S7 surface | S7 outlet | 260430 outlet |
|---|---:|---:|---:|---:|
| Jan 1, 09:00 | 57.20 | 177.25 | 89.11 | 54.0 |
| Jan 1, 12:00 | 77.02 | 8.82 | 143.24 | 52.0 |
| Jan 1, 18:00 | 74.19 | 5.30 | 6.26 | 51.7 |
| Jan 2, 00:00 | 71.36 | 5.34 | 6.24 | 12.9 |
| Jan 2, 06:00 | 70.79 | 19.11 | 143.14 | 30.9 |
| Jan 2, 12:00 | 64.00 | 2.42 | 4.19 | 31.7 |

The generated [winter storms](../clock.csv) last ten and five hours
from midnight on successive dates, with common timing across the
basin. Discharge alone cannot identify the actual storm shape. The
next comparison should establish the observed duration and spatial
timing of liquid input before assigning this pattern to MC4.

## Hillslope friction at the outlet

[Before channel routing](hillslopes/README.md) · [Rerouted flows](friction.csv)

S7 uses α = √(8gS/f) and q = αh³ᐟ². A scratch run divides only
the wave coefficient by 1, 2 or 4, equivalent to multiplying total
wave resistance by 1, 4 or 16. These large changes test the mechanism
and do not specify plausible site parameters. The synthetic saturated
plane produced a strong response. At Blackwood the 601 hills instead
contributed broad, overlapping pulses. The largest combined surface
bin ended at 10:00 for all three settings. At 16×, it still reached
98.9% of the sum of individual four-day maxima. One hill could not
explain the result. In the control, 139 hills supplied half of the crest.

| Wave f | MC4 step (s) | n = 0.040 crest and time | n = 0.100 crest and time | n = 0.040 week (million m³) |
|---|---:|---:|---:|---:|
| 1× | 600 | 147.17 at 11:30 | 147.59 at 11:30 | 7.258 |
| 4× | 600 | 145.06 at 11:40 | 145.53 at 11:40 | 7.250 |
| 16× | 600 | 139.92 at 12:00 | 140.50 at 12:00 | 7.237 |
| 1× | 5 | 177.14 at 09:05:30 | 172.47 at 09:19:55 | 7.272 |
| 4× | 5 | 174.35 at 10:05:05 | 170.07 at 10:10:30 | 7.263 |
| 16× | 5 | 171.17 at 10:05:05 | 168.68 at 10:11:30 | 7.251 |

Rates are m³/s. Holding channel history fixed accounts for the five
seconds of difference between the two n = 0.100, 5 s controls above.
On the ten-minute clock at n = 0.040, 16× f reduces the crest by 4.9%
and moves it 30 minutes later. The observed gap was 63.92 m³/s and
165 minutes. At 5 s, increasing f selects a later local maximum.
The total four-day surface centroid shifts by 48 minutes. Slower
waves permit storage and reinfiltration to respond. At 16×, four-day
surface delivery fell by 32,018 m³, lateral flow rose by 11,615 m³
and pass volume fell by 20,404 m³. The final surface, transit and
soil stocks explain that difference. No liquid or melt forcing changed.

## Does the effect persist across events?

The week centered on April 7, 2018 illustrates a limitation of using
the centroid difference alone. At 5 s and n = 0.040, 27,290 m³ of
net exchange and a 6,190 m³ storage increase alter the shape and
timing of 579,535 m³ exported. Its centroid precedes that of the
external hillslope rates by 79 minutes. A negative difference here
cannot be interpreted as negative travel time.

As a second check, divide mean network water storage by mean outlet
discharge in the same week. This time scale includes stored water
whether or not it leaves during the window. Reconstruct the inventory
from each midnight's starting stock, the constant external rates and
exchanges and the linearly varying outlet. Integrate storage within
each interval. Use requested withdrawals in this diagnostic. The
largest curtailed withdrawal sums to 0.141 m³ or less in any of the
105 weeks. After accounting for this curtailment the largest absolute
daily closing stock discrepancy was 0.137 m³ or less. The three
histories have maximum absolute seven-day residual 0.231 m³.

| Seven-day center | Storage ÷ flow at 600 s (min) | At 5 s (min) | Week crest at 600 s (m³/s) | At 5 s (m³/s) |
|---|---:|---:|---:|---:|
| Jan 1, 1997 | 199 / 204 | 30 / 57 | 147.2 / 147.6 | 177.1 / 172.5 |
| Dec 31, 2005 | 201 / 206 | 28 / 54 | 221.9 / 222.3 | 330.6 / 322.7 |
| Jan 8, 2017 | 195 / 223 | 61 / 116 | 19.7 / 19.6 | 39.5 / 35.1 |
| Apr 7, 2018 | 204 / 244 | 73 / 139 | 12.7 / 12.9 | 36.7 / 32.4 |
| Oct 24, 2021 | 206 / 209 | 27 / 51 | 161.3 / 161.4 | 186.8 / 176.5 |

Rate and timing errors can change in opposite directions. In December
2005 the observed peak was 64.00 m³/s at 11:15. Refining n = 0.040
from 600 to 5 s moves the peak from 18:40 to 16:01:55 and increases
the magnitude error. In January 2017 the 5 s weekly maximum occurs on
January 10, two days after the observed flood. The modeled January 8
peak remains near 1.3 m³/s. A week maximum alone hides that miss.

Across the ten combinations of five floods and two roughnesses, the
largest absolute differences from the 5 s run are as follows. Time
differences compare the first largest **weekly** ordinates. A different
lobe becoming largest can cause a large jump.

| Step | Weekly crest (%) | Peak time (min) | Storage ÷ flow (min) | Weekly volume (%) |
|---:|---:|---:|---:|---:|
| 600 s | 65.57 | 1,166.25 | 178.66 | 1.91 |
| 60 s | 7.06 | 22.17 | 7.34 | 0.01 |
| 30 s | 4.63 | 7.42 | 1.90 | <0.002 |
| 15 s | 2.80 | 1.58 | 0.17 | <0.001 |

Use 15 s as a **diagnostic comparison** for a less costly channel
update. Five seconds is the finest tested clock. The remaining crest
difference, cell cap and fixed ten-minute forcing preclude a claim
of exact convergence. Preserve both halves of accepted endpoints
and channel water and class balances in any revision. Check the
split-reach pulse, the five floods and runtime before changing
production. Re-evaluate channel sediment on the same accepted water
intervals. Keep empirical TOC reporting separate.

## Reproduction

Start at the repository root with the [calibration capture](../design.md#reproduction)
and project Python. The original `mc` scratch replay uses the
`e8f69f07` pass history and a `260dc20c` instrumented channel build.
Both 46-year daily event Parquet files and both sediment budgets match
the corresponding uninstrumented profile runs byte for byte. All ten
600 s own-history replays reproduce the routed upstream amounts, every
accepted endpoint and closing stock at every reach exactly. The daily
report is binary32. The replay integrates individual binary32 endpoints
in binary64, which accounts for small differences from the daily total.

For a fresh replay, point `study` at this directory, and use a new
scratch tree with `final`, `final-roughness` and `continuous` linked
to the verified calibration results. The script below uses the final
histories. Keep private input files in scratch. The [friction
instructions](hillslopes/README.md) require the archive in
`$capture/friction/friction-private-inputs.tar.zst` with SHA-256
`55002f67d591dff18dc5eb62f01ee6390ac080557f9100d15aaa25f36863c31f`.

```bash
study=docs/work-packages/20261222_s8_blackwood/calibration/mc4
p=.venv/bin/python
work=$(mktemp -d)
for dir in final final-roughness continuous; do ln -s "$capture/$dir" "$work/$dir"; done
bash "$study/reproduce.sh" "$work" "$work/mc"
# Complete the manual hillslope replay in "$work/friction" before the next step.
"$p" -B "$study/friction.py" "$work" "$work/mc"
"$p" -B "$study/travel.py" "$work" "$work/mc"
```

The [capture](snapshot.rs) and [insertion script](insert.py) write
per-reach snapshots in a fresh export. The [builder](build.py) takes
the MC4 implementation from that source and replaces only reporting
and sediment callbacks with counters. The [replay](replay.rs) scales
the internal step and reference clock and rebuilds tributaries.
[Summary code](summary.py) integrates the seven-day results.
`friction.py --summarize` rereads completed channel runs. The
[offline viewer](../travel.html) needs no other files.
