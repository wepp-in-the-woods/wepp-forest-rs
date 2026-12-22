# S6 · Wave-1 station cost

**Passed in scratch · 22 December 2026.** The development median was
**1.19× native** against a 2× target. All eight histories finished
below 8×. The slowest relative to native was **485 at 7.52×**, down
from 10.91×. Keep both exact reductions for S7. Production still uses
transient hillslope sediment.

[Methods and replay](methods.md) · [S5 baseline](../20261222_s5_coupled/package.md) ·
[Performance requirements](../../requirements/distributed-hydrology-performance.md#coupled-development)

## Results

Median wall seconds include startup, all preceding history and
requested outputs. Ratios are medians of three alternating pairs
with fresh hourly Forest runs. Native lacks the P11 chemistry reports.

| Deck | Native s | S5 s | S6 s | S6 / native | Pair range |
|---|---:|---:|---:|---:|---:|
| 1 | 0.803 | 0.874 | 0.871 | 1.08× | 1.08–1.15 |
| 925 | 0.990 | 1.049 | 1.038 | 1.05× | 1.02–1.05 |
| 1641 | 0.841 | 1.018 | 1.001 | 1.19× | 1.17–1.20 |
| 1617 | 0.165 | 0.669 | 0.603 | 3.82× | 3.09–4.25 |
| 1660 | 0.141 | 0.601 | 0.576 | 4.00× | 3.91–4.11 |
| 459 | 0.739 | 1.742 | 1.521 | 2.07× | 1.97–2.22 |
| 485 | 0.967 | 10.658 | 7.294 | **7.52×** | 7.46–7.69 |
| 1143 | 2.245 | 12.036 | 9.523 | **4.28×** | 4.24–4.30 |

| Group | Median | p95 | Worst pair | S6 / native summed s | Ratio of sums |
|---|---:|---:|---:|---:|---:|
| Development | 1.19× | 4.00× | 4.25× | 12.276 / 8.807 | 1.39× |
| All eight | 2.94× | 7.52× | 7.69× | 67.883 / 20.727 | 3.28× |

[Raw measurements](raw.csv) · [Scores](scores.csv) · [Groups](groups.csv) · [S5 comparison](cost.csv)

485 saved 3.364 s (31.6%) and 1143 saved 2.513 s (20.9%) against
S5. For planning, 485 has 0.445 s of margin at eight times its median
native time. All 64 executions completed. Excluding warm-ups, CPU
totals were 67.645 s for S6 and 20.487 s for native. Maximum reported
resident sizes were 57,628 and 95,024 KiB. The largest measured Rust
scheduling gap was 0.197 s on 459 in round two. Its slowest pair was
2.22×. Even the slowest pair on every deck met the per-history budget.

All 16 additional [P11 runs](p11.csv) completed. Chemistry and its
outputs added a [median paired](increments.csv) 0.199 s on 1617 and
0.179 s on 1660. Every product common to the two modes was identical.

## What saved time

1. **Zero-load segments.** The first [screen](screen.csv) skipped
   shear powers for zero erodibility and took 8.624 s on 485. Applying
   the existing zero-load solution across an entire eligible segment
   took 7.655 s. On 485 this applied to 27,507,900 of 27,508,200
   station intervals. The remaining 300 still used the full calculation.
   The [branch](empty.rs) retains the existing shear classification,
   capacity polynomial, station locations and independent closure checks.
2. **Upper rill width.** At accepted incoming water crossings the model
   used only the width returned by SHEART. Reuse the existing Gilley
   update without solving for the discarded depth and shear. Continue
   computing shear at every site that uses it. Both changes together
   produced the measured S6 result.

A separate trial shortened the strip history. It took 7.635 s on 485,
only 0.020 s faster than the segment screen. It also moved a positive
discharge check past a division that can underflow. Discard that trial.
The final build retains the S5 water history and peak calculation.

[User-cycle samples](stacks.csv) attributed 28.1% of 485's S5 cost
to EROD. No S6 sample on 485 hit EROD. Its sampled share on 1143
fell from 30.8% to 16.3%. A zero sample count still allows rare calls.

## Verification

The [paired checks](matches.csv) repeated the original station dispatch
beside the shortcut for 2,977,853 segments covering 49,627,794 stations
across the eight histories. All grids, outlet rates and loads matched.
All 2,558,283 accepted upper widths matched bit for bit. The independent
S4 control replay matched the complete original model traces, including
the shifted pulses on 1641, station refinements on 1143 and the positive
load blend. Both clock and composition boundary tests passed.

All 92 [S5 products](../20261222_s5_coupled/products.csv) matched byte
for byte in the probe, release and timing runs. The accepted water and
mineral histories, source and bed ledgers, six P11 species budgets,
strict HBP readback and largest daily differences reproduced the
[S5 tables](../20261222_s5_coupled/package.md#consumer-checks) exactly.
The solver still processed all 624,086 intervals. There is no new
sediment process, mass cutoff, mesh change or timing approximation.

## Watershed timing

The [S5 issue](../20261222_s5_coupled/package.md#time-of-concentration-on-1143)
can change which tributary controls the optional outlet report. Route
the same six-year 1143 pass with the original 925 side pass. In a
second run restore only the two old 1143 concentration times at the
channel input. The [results](outlet.csv) isolate this dependency.

| Date | Old time restored, h | S6 outlet, h | Change, min | Controlling tributary |
|---|---:|---:|---:|---|
| 2020/014 | 1.378494 | 1.268213 | −6.62 | 1 in both |
| 2024/129 | 1.224952 | 0.886284 | −20.32 | 1 → 2 |

On 2024/129 the [two tributary times](paths.csv) were 0.520650 and
0.525838 h in S6, about 19 seconds apart. The second path carries
zero hillslope time. Selecting it drops the first hill's entire
contribution when the outlet recomputes travel time for the combined
channel length. Only two of 2,096 timing rows changed. All 19 other
files matched byte for byte, including routed water, sediment, bed
storage and source delivery. The timing dependency predates S6.

## Handoff

Proceed to S7 qualification. Preserve the two reductions, the full
consumer checks and the 485 timing margin. Before promotion decide
how zero-shear planes contribute friction independently of mineral
activity. Retain both 1143 dates and the tributary switch. The S6
comparison kept reporting semantics fixed. These rainfed scratch
builds do not establish coverage of furrows, contours or the wider
archive. A06, the full archive, H2637, P181 and the 240-control suite
remain held.
