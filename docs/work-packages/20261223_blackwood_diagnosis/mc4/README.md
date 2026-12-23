# S9.1–S9.2 · Channel travel time with a fixed water supply

[Offline comparison](routing.html) · [Pulse checks](pulses.csv) · [Five floods](floods.csv) · [Opening stock](opening.csv) · [Timings](repeat.csv)

**Carry the 60 s volume calculation into the storm timing experiment in scratch.**
It recovered the response to Manning roughness on short reaches and closely
tracked the five-second numerical reference across the five archived floods.
The existing ten-minute routing delay masks large errors in flood shape.
Removing it increased the gauge error in four of the five 48-hour windows
at n = 0.040. Keep the production router unchanged.

## Fixed pulse

The original [S8 pulse study](../../20261222_s8_blackwood/calibration/mc4/isolated/README.md)
shows why a shared outlet endpoint reserves water for the next interval.
For a dry, fully drained upstream pulse this adds at least half a step of
centroid delay per reach. Twenty independent pieces on the 600 s clock
therefore take at least 100 minutes even as wave speed increases.

Reach 759 is 1,585.2 m long. The 600 m³ triangular pulse rises to 1 m³/s
in 600 s and recedes in another 600 s. Only the subdivision changes within
each column pair. Values are centroid lag in minutes.

| Method | n = 0.040 intact | 20 pieces | n = 0.100 intact | 20 pieces |
|---|---:|---:|---:|---:|
| Production 600 s | 8.70 | 100.00 | 12.71 | 100.03 |
| Volume 600 s | 9.51 | 10.10 | 17.97 | 20.11 |
| Production equations 60 s | 7.73 | 10.16 | 14.42 | 15.03 |
| Volume 60 s | 7.94 | 8.33 | 14.90 | 15.39 |
| Production equations 5 s | 7.71 | 8.04 | 14.36 | 14.98 |

The 600 s volume trial still attenuates the split pulse. Its largest
ten-minute mean at n = 0.040 was 0.391 m³/s, versus 0.665 at 60 s and
0.704 for the five-second reference. Over the longest 58-reach path,
the 10 m³/s triangular pulse with a one-hour rise took 62.94 / 117.74 min
at 60 s with the trial and 62.63 / 117.30 min with the reference. The
corresponding production lags were 296.76 / 320.40 min. Short, intense
pulses remain sensitive to the clock and grid. Inspect the 50 m³/s,
600 s rise on the same path before generalizing to other networks.

## Five floods

The table uses n = 0.040, first the 600 s endpoint control and then the
60 s volume trial. Day peaks are the largest **aligned ten-minute means**
on the indicated day. The times give the start of that bin. RMSE compares
the selected day and the next day with USGS 10336660 in m³/s. All five
windows had 96 complete half-hour blocks. Each gauge block integrates
three consecutive quarter-hour readings by trapezoids on UTC−8.

| Date | Day peak m³/s | Peak bin starts | 48 h RMSE |
|---|---:|---|---:|
| Jan 1, 1997 | 147.07 → 176.70 | 11:20 → 09:00 | 47.29 → 61.03 |
| Dec 31, 2005 | 221.53 → 328.10 | 18:40 → 16:00 | 53.44 → 66.25 |
| Jan 8, 2017 | 1.31 → 1.32 | 00:30 → 00:10 | 20.95 → 20.94 |
| Apr 7, 2018 | 6.55 → 35.81 | 23:50 → 21:20 | 13.91 → 14.23 |
| Oct 24, 2021 | 67.03 → 159.70 | 05:50 → 23:50 | 50.23 → 57.40 |

On January 1, 1997, the equivalent duration fell from 6.29 to 5.32 h.
The first ten minutes after midnight averaged only 6.41 m³/s in the
trial. The gauge read 71.36 m³/s at midnight. Seven-day volume changed
from 7.258 to 7.272 million m³ against 13.065 million observed. January
2017 illustrates the importance of date alignment. The trial's weekly
peak was 39.32 m³/s, yet it missed the flood on January 8.

### Agreement with the five-second numerical reference

Maximum absolute differences across five weeks and both roughnesses
with their own opening histories. The common ten-minute support avoids
comparing endpoint maxima to interval averages. A different local peak
can win the week. Lag compares the outlet and external input centroids.
Storage and channel exchange can produce a negative lag in a real window.

| Method | Weekly peak | Peak bin shift | Centroid shift | Weekly volume |
|---|---:|---:|---:|---:|
| Endpoint 600 s | 65.06% | 1,160 min | 165.92 min | 1.9082% |
| Volume 600 s | 26.44% | 1,340 min | 1.88 min | 0.0092% or less |
| Endpoint 60 s | 7.46% | 30 min | 7.21 min | 0.0100% or less |
| Volume 120 s | 4.61% | 10 min | 0.31 min | 0.0023% or less |
| Volume 60 s | 1.25% | 0 min | 0.08 min | 0.0010% or less |
| Volume 30 s | 0.85% | 0 min | 0.08 min | 0.0008% or less |

For the January 1997 week, raising Manning’s n from 0.040 to 0.100 changed
the 60 s trial lag from 15.02 to 30.55 min. Production shifted from
157.88 to 157.15 min.
Check the additional `same` rows in the CSV for n = 0.100 with the
n = 0.040 history and requested exchanges. Both the five-second reference
and the trial include numerical approximations. Agreement between them
does not verify the generated storm, initial snowpack or hillslope delivery.

### Cost

Median elapsed time for the 39-day January 1997 replay at n = 0.040,
one process, three alternating repetitions including snapshot reads and
CSV writes. Each repetition reproduced its original water files exactly.

| Method | Seconds |
|---|---:|
| Endpoint 600 s | 0.476 |
| Volume 600 s | 0.416 |
| Volume 120 s | 0.976 |
| Volume 60 s | 1.914 |
| Endpoint 60 s | 2.342 |

The selected trial cost 4.02 times the original water replay and 82%
of the same-clock endpoint replay. The two harnesses differ in memory
layout and diagnostics. These are elapsed times for this experiment.
The cost of a coupled watershed run with R3 remains unknown.

## Limits and next test

The largest weekly peak deviation rose from 0.85% at 30 s to 2.51% at
15 s. The latter was April 2018 at n = 0.100. Changing the clock also
changes the cell count and the activity of the coefficient bounds.
The current evidence does not establish monotone convergence or identify
which clock best represents actual hydraulics. The 60 s choice is a
cost and accuracy compromise for the next experiment.

For S9.3, cross the two routing calculations with generated and observed
storm timing while preserving daily precipitation. Start with the merged
hourly soil calculation and independently replay antecedent states from
January 1980. Keep snow physics fixed. Compare the ten-minute hydrograph,
overnight flow, daily and weekly volume and gauge errors. This stage
used the **archived S8 inputs** to isolate routing. It cannot show how
the later soil and winter placement changes affect those floods.

No new production setting or sediment assumption is proposed. The trial
passes interval volumes between reaches. It cannot replace a shared
endpoint at the existing interface without addressing the report clock,
channel exchange and both R3 updates on every accepted water interval.
Verify those coupled budgets and runtime before considering promotion.

## How the numerical trial works

The [scratch calculation](volume.rs) uses the existing parabolic Manning
geometry, celerity, rolling one-day reference and MC4 grid. Let h be the
step in seconds, K the cell travel time in seconds, X the MC4 weight, I
and O the inlet and outlet rates in m³/s and S the water inventory in m³.
For a fixed cell without lateral supply, write the closing inventory as

```text
a = K X + h/2
b = K − a
S_new = a I + b O
S_new = S_old + h (I − O)
O = [S_old + (h − a) I] / (h + b)
```

Eliminating the old inventory gives the three usual MC4 coefficients
`(h−a)/(h+b)`, `a/(h+b)` and `b/(h+b)`. The trial applies these weights
to interval means. It bounds a to [0, min(K, h)] so that the fractions
leaving and staying are nonnegative. This modifies the weights whenever
the unbounded update would use a negative coefficient. For a fast cell
where a reaches K, the inventory becomes K times the current inlet
rate. No future endpoint needs a reserve. For constant K, a drained
unit pulse has centroid delay K by summing the closing stocks.

The trial shares the uniform side supply equally between the upstream
and downstream faces of each cell. It carries water in binary64,
remaps by length overlap on grid changes and updates the rolling
reference from the interval mean. The original solver uses upstream
endpoints and a signed profile. The comparison measures the combined
effect of these numerical choices. It does not isolate the effect of
each choice. [Independent checks](check.rs) exercise fixed travel time
just below, at and above one step, a fast cell, multiple cells and
conservative resizing.

## Verification and reproduction

The [pulse harness](pulse.sh) extracts the solver at Rust `4587bff7`.
The original S8 harness reproduced all 420 archived summaries byte for
byte at this revision. The expanded harness checks those controls again
and runs both methods at seven clocks, for 980 cases in all. The maximum
absolute volume residual was below 7 × 10⁻⁹ m³. In the pulse CSV, `peak`
is an endpoint for the original code and a step mean for the trial.
Compare `peak600` for aligned ten-minute means.

The [network harness](network.py) uses the [S8 snapshots and five-second
references](../../20261222_s8_blackwood/calibration/mc4/README.md#reproduction)
from `e8f69f07` hillslope histories and `260dc20c` channel instrumentation.
All fifteen 600 s endpoint controls reproduced archived files byte for
byte. The trial holds each external rate constant within a ten-minute
interval, divides requested exchange equally, limits withdrawals to
supply and records any shortfall. Across all 75 volume replays the
largest daily balance residual was below 10⁻⁷ m³. At most 0.134 m³ of
requested withdrawal was curtailed per scoring week. The [analysis](compare.py)
checks opening water, external inputs and requests against each reference
and integrates the outlet independently.

Each trial starts with the archived reach inventory distributed uniformly
by length. The endpoint solver's internal signed nodes have no direct
equivalent in the volume trial. Repeating at 60 s with all opening water
in each reach's upstream or downstream half changed first-day discharge
by up to 1.53 m³/s. All 20 checks matched the uniform start throughout
the respective scoring weeks at the recorded one-minute resolution.

Use project Python with the analysis dependencies and an existing S8
capture on forest. The standalone scripts compile only in scratch.
The last command uses the local Playwright installation for the offline
browser checks.

```bash
set -eu
s=docs/work-packages/20261223_blackwood_diagnosis/mc4
cal=/home/workdir/blackwood-s7-11-wJBQjzfU/rerun/calibration
w=$(mktemp -d)
p=.venv/bin/python
bash "$s/pulse.sh" "$w/pulse"
"$p" -B "$s/network.py" "$cal/mc" "$w/net"
"$p" -B "$s/timing.py" "$cal/mc" "$w/net"
"$p" -B "$s/opening.py" "$cal/mc" "$w/net"
"$p" -B "$s/compare.py" "$cal" "$w/net"
"$p" -B "$s/render.py" "$w/pulse" "$w/net"
/workdir/wepppy/.venv/bin/python -B "$s/browser.py" "$w/net/routing.html"
```
