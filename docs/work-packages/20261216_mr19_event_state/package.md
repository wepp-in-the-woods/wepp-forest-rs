# MR-19 · Persistent event state

**MR-19 closed for the specified hillslope controls · 16 December 2026** · [Campaign](../20261216_midnight_rollover/package.md) · [Requirements](../../requirements/midnight-rollover.md#persistent-event-state)

**Handoff** — Preserve the [irrigation controls](../20261216_mr03_mr04_irrigation/package.md#verified-irrigation)
with the rain, ponding, runon and sediment controls.
[MR-02](../20261216_mr02_winter/package.md#verified-winter-arrivals)
extends the forcing checks to winter. The snow owner retains the
generated tail and temperature on each receiver. The OFE cursor retains
timed source admission. Pass thresholds, reach continuity and field
validation remain separate.

## Acceptance review

At Rust `058ec635d1df60305aa871b8425a9b680a039f8d` the
[acceptance test and closeout checks](../../requirements/midnight-rollover.md#acceptance-test-for-mr-19)
pass for the specified hillslope cases. This supersedes the open decision
at `143ac0d`. That revision still charged all 6 mm to the first date at
84,600 s. The [historical probe](../20261216_mr03_mr04_irrigation/probe.sh)
retains the failure.

| Criterion | Evidence and disposition |
| --- | --- |
| Same grid with and without reading the report | Passed for hourly timed rain. [Cursor checks](#verified-snow-free-rain) preserve clock and pending sources exactly. [Water steps](../20261216_mr08_recession/package.md#recession-results) and [sediment snapshots](../20261216_mr09_sediment/package.md#independent-checks) compare the first receiving interval, subsequent fluxes, widths, stocks and completion. Real daily weather and management updates still run. |
| Unfallen input, recipients and overlapping storms | Passed for MR-01. Each OFE holds 3.6 mm pending separately from storage and runon and receives it once by 00:30. The new shower makes 5.6 mm on D+1. Tests include simultaneous input, gaps, consecutive wet dates and a storm spanning three dates. |
| Ponding, retention and drainage | [MR-07](../20261216_mr07_ponding/package.md#continuity-and-independent-checks) and [MR-08](../20261216_mr08_recession/package.md#verified-hourly-routing) pass independent onset, entry, wave and recovery checks. A dry date advances the tail. Closing the report cannot give back infiltration or storage capacity. |
| Dry-date sediment and water transfers | [MR-09](../20261216_mr09_sediment/package.md#connected-histories) passes on rain recession. Both connected histories preserve MR-08 water. Five-class mobile, bed and link budgets close through the first dry hour. Further tests cover a second dry hour, simultaneous arrivals, reinfiltration, unequal widths and ±1 s about midnight. |
| Completion and terminal stocks | Passed on timed rain. The fronts recover, mobile water and sediment and incoming transfers drain, and credited beds remain. [Executable controls](../../../tests/timed_rain.rs) retain real leap day, day 366 and January 1, plus separate final pending rain, water, mobile kg and pending kg without pulling them forward. No continuous restart interface exists to compare. |
| Numerical and replay checks | [MR-09 verification](../20261216_mr09_sediment/package.md#verification) covers full single, connected and routed histories, within-day and cross-date storms, adjusted shear neighbors, precision bounds, daily controls and pass readback. Paired HBP dates detachment at disposition. MR-05–06 and MR-10–14 remain separate. |
| Dry-day furrow water and sediment | Passed. The [uninterrupted solve](../../../src/continuous/erosion/timed/tests.rs) agrees through the report, first minute, later intervals and final withdrawal. The 23:30 tail gives 3 + 3 mm and empties at 00:30. All six overlap positions pass, including a wholly deferred tail. The [P2 histories](../20261216_mr03_mr04_irrigation/package.md#water-and-sediment) close opening water, application, entry, return, mobile stock and outlet. All five classes carry across the report, with zero outlet load before arrival. Rill widths, bed credits and suspension agree across hours 24 and 1. |
| Unapplied irrigation and concurrent inputs | Passed. [Scheduling](../20261216_mr03_mr04_irrigation/package.md#scheduling) conserves 20 mm over three dates. A fixed interruption resumes the previous balance without retriggering depletion. A second head supply or a snow-free hourly shower can arrive during recession. Unsupported mixes and supply intervals fail explicitly. |
| Furrow completion, calendars and reporting | Passed. The [P2 replay](../20261216_mr03_mr04_irrigation/package.md#water-and-sediment) and [executable checks](../../../tests/irrigation.rs) include full infiltration, a clear dry gap, February 29, real day 366, January 1, terminal water and mobile classes, and final pending sprinkler water. Both admitted HBP pulses preserve the receiving hour. The continuous driver has no restart interface. |
| Repeat verification | Passed. [Parent comparisons](../20261216_mr03_mr04_irrigation/package.md#full-histories-and-checks) include 18 P2 histories with Parquet and reader checks, two connected storm durations in both modes, routed Grand Lake and 25,567 unchanged ordinary OFE-days. Maximum absolute furrow interval errors are 6.94 × 10⁻¹⁸ m and 3.64 × 10⁻¹² kg. The locked suite passed 501 tests with three ignored. |

This closes the reporting-boundary acceptance cases. The one-volume
furrow sediment approximation changes [absolute yields](../20261216_mr03_mr04_irrigation/package.md#sediment-sensitivity)
substantially. Retain that uncertainty for scientific review. Mixed winter
forcing, unsupported irrigation combinations, MR-05–06 admission and the
MR-10–14 routing and reporting issues remain outside this decision.

The following measurements retain their original revisions.

## First increment

1. Supply one uniform 7.2 mm event from 23:30 on D to 00:30 on D+1.
   Use elapsed seconds [84,600, 88,200) relative to D. Keep the timed
   series immutable. Record the source, receiver, remaining interval,
   progress and undelivered depth in m. Keep unfallen rain out of the
   physical water balance until delivery.
2. Advance two runs over identical intervals. In one, close the daily
   report at 86,400 s and discard the daily buffers. In the other, omit
   just the report. Snapshot the event clock, cursor and pending depth
   before and after the report. Require exact equality across that read.
3. Borrow event state only for each step. Retain the existing hillslope
   preparation and routing order. Consume each overlap once. Do not keep
   yesterday's `PreparedDay`, `Transfer` or `HourlyChain` alive.

| Observation | Rain delivered in interval (mm) | Pending from original storm (mm) |
| --- | ---: | ---: |
| D, 23:30–24:00 | 3.6 | 3.6 |
| Midnight report | 0 | 3.6 |
| D+1, 00:00–00:30 | 3.6 | 0 |
| D+1, 00:30–00:45 | 0 | 0 |
| Optional new shower, 00:45–01:00 | 2.0 | 0 |

Compute expected depths independently as 7.2 mm times the overlap in seconds
divided by 3,600 s. Require 7.2 mm delivered through 00:30 and 5.6 mm on
D+1 with the extra shower. Bound numerical error from the operations and
storage precision. Compare the first receiving interval and subsequent
fluxes, stocks and completion times in both runs. A matching period total
alone can hide early delivery.

## Verified snow-free rain

[Rust 5114d5e](https://github.com/wepp-in-the-woods/wepp-forest-rs/commit/5114d5ee5654d7183de0c1ee40e3bfdc07dcbce6)
adds [per-OFE event state](../../../src/continuous/precipitation.rs) to
[PlaneState](../../../src/continuous/mod.rs). The immutable series uses
elapsed seconds from the start of the run. Each receiver advances to the
next rate change or calculation boundary. An active source retains its
index, source day, end time and remaining metres. The event clock gives the
start of its remaining interval. A source retires at its end time, including
when another source is still active. Unfallen rain never enters interception,
soil, SWE or runoff. The daily preparation, hillslope IRS decision and
routing passes retain their order. The driver discards daily work buffers.

At parent `b1c735e902d6c210587c86733a3179b9722f9f80`, the [replay](replay.py)
failed before OFE 1, year 1 day 1, 23:30–24:00. The continuous driver
rejected breakpoint climate after the header. The unsplit input failed on
the unknown `rain_events` key. Neither produced a depth to compare with
the expected 3.6 mm. The new [run-file input](../../run-files/v1/hillslope.md#timed-rain)
distinguishes a whole storm assigned to its start from cumulative daily
observations. It rejects a nonzero initial breakpoint because no interval
accounts for that depth.

The [paired test](../../../src/continuous/precipitation.rs#L316) produced
the table above. Reading the midnight report left all state exactly equal.
The two runs agreed at every interval, including completion at 88,200 s,
the dry gap and the new shower. The independent integral uses elapsed
overlap. The test allows six binary64 epsilons at the combined 9.2 mm
scale for conversions, products and sums. A 3,600 s storm ending at
86,399, 86,400 or 86,401 s left 0, 0 or 0.002 mm respectively. A second
source beginning at midnight delivered 2 mm in 900 s alongside 1.8 mm
from the first. Only the first source remained for the next 900 s.
Another test delivers 2, 4 and 2 mm across three dates.

### Executable and receiver checks

The [executable tests](../../../tests/timed_rain.rs) use fixed 11/1 °C
weather, 180 langleys/day and no irrigation. With and without the event
report, all daily fluxes and closing stocks matched byte for byte. The
driver still performs the daily physical calculation in both runs.
There is no continuous restart interface.

- Grand Lake P1, synthetic year 1, soil 9003, KSFLAG 0, management 98.4,
  original geometry and PMET. The unsplit storm and shower matched the
  dated breakpoint fixture over 365 days, separately in hourly and daily
  balance. Maximum daily and total differences were zero at CSV precision.
  Both delivered 9.2 mm. Hourly net rain fell only in hour 24 and then
  hour 1. The 900 s zero rate remained in the event shape.
- McKenzie Bridge P1, 2020–21, soil 7777, KSFLAG 1, management 98.4,
  hourly balance, no sidecars. The test sets 10 m width and 20 and 10 m
  lengths. Each OFE received 100 mm over 731 days. An additional 80 mm
  storm split equally across February 28–29. On day 60 the first OFE
  exported 11.011449 mm over 200 m². The second received 22.022898 mm
  over 100 m², both 2.2022898 m³ at printed precision. Both outlets
  flowed only in hour 1. The local rain remained 40 mm on each OFE.
  The test bounds REAL conversion and area arithmetic by four binary32
  epsilons at the measured scale. December 31, 2020 and January 1, 2021
  each received 3.6 mm. December 31, 2021 delivered 3.6 mm and reported
  another 0.0036 m pending per OFE on stderr. No extra date was emitted.

### Routed replay and limits

[Replay](replay.py) uses the same Grand Lake inputs and weather, hourly
balance, the original single reach and dry channel weather. In addition
to the MR-01 pair it supplies 80 mm over one hour starting at 23:30 on
day 59. The second run uses independently dated breakpoints. Across both
runs the daily and pass-reader CSVs, 52,560 outlet steps, 3,650 bed rows
and 365 sediment budgets matched byte for byte. The largest daily and
full-period differences were zero. Daily depths use round-trip REAL
printing, surface volume is reported to 10⁻⁹ m³ and sediment uses binary64
output. Values below are rounded for display.

| Quantity | Day 59 | Day 60 | Year 1 |
| --- | ---: | ---: | ---: |
| Delivered rain (mm) | 40 | 40 | 89.2 |
| Runoff (mm) | 8.186265 | 14.935796 | 23.122061 |
| Surface volume read from HBP (m³) | 758.787781 | 1,384.404297 | 2,143.192078 |
| Hillslope sediment read from HBP (kg) | 2,113.629979 | 5,971.001944 | 8,084.631923 |
| Outlet sediment (kg) | 523.958284 | 1,932.462816 | 2,456.421100 |
| Channel water residual (m³) | +42.693008 | −63.146744 | −20.716784 |

**Historical MR-10–12 failure.** Hourly HBP cannot locate a shower within its
hour. At outlet element 2, day 59, the first sediment appeared in
[83,400, 84,000) s, before the 84,600 s start. The five classes totaled
97.967745 kg versus 0 kg expected before rain. Check the within-hour
allocation and water balance independently. The largest absolute daily
water residual was 63.146744 m³ on day 60. Feeding the very same pass to
the parent router reproduced all three channel CSVs byte for byte.
Agreement between representations does not establish physical closure.

### Reproduce

Linux x86-64, Rust 1.92.0. Build the parent with `cargo build --release --locked`
in a separate checkout of `b1c735e`. Set `before` to the absolute path of
its executable. Run from the revised root.

```sh
cargo fmt --all -- --check
cargo test --locked --lib continuous::precipitation
cargo test --locked --test timed_rain --test breakpoint
cargo test --workspace --locked
cargo build --release --locked
python3 docs/work-packages/20261216_mr19_event_state/replay.py "$before"
bash docs/work-packages/20261216_midnight_rollover/compare-ownership.sh "$before" "$PWD/target/release/wepp-forest-rs"
```

The locked suite passed 469 tests with three external fixtures ignored.
The [five parent controls](../20261216_midnight_rollover/package.md#first-increment--mr-19)
matched over 25,567 OFE-days in all four CSV views and HBP. The unmodified
[connected example](../../run-files/v1/README.md#run-the-included-storm)
also matched in its HBP, 19 Parquet files and three CSVs. All differences
were zero at output precision.

Pinned openWEPP `ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2` has the
climate adapter but lacks this continuous cursor. The unmodified Forest
[BRKPT](https://github.com/wepp-in-the-woods/wepp-forest/blob/b96bfced25b7388e930100693f5549df93375a99/src/brkpt.for#L59-L99)
probe below reproduced the historical results. Rust keeps its relative
storm clock for GRNA and uses the supplied start for hourly placement.
The new cross-date check uses overlap as the independent reference.
Native Forest changes remain deferred.

## Separate campaign checks

- Preserve snow-free, unfrozen timing. MR-02 covers receiving-hour winter
  phase. The [irrigation guide](../../run-files/v1/hillslope.md#additional-inputs)
  describes unsupported simultaneous supply.
- Preserve the [verified inlet](../20261216_mr05_mr06_pass/package.md#verified-delivery). Retain the [MR-10–12 timing and balance checks](../20261216_mr10_mr12_channel/package.md#verified-channel-routing) on regenerated passes.

## Breakpoint input controls

The [two-day file](../../../tests/fixtures/climate/midnight.cli) already
splits the rain between dates. It tests the reader. Use the single unsplit
event above to prove carryover. A time of 24 on D followed by 0 on D+1 is
valid. Within D+1, the 00:30 and 00:45 points both have 3.6 mm. That dry
gap consumes 900 seconds. The final point at 01:00 brings the total to
5.6 mm over 3,600 seconds.

At Rust `a9907ed`, the CLI rejected malformed times, but the parser's
`allow_legacy_zero_drain_non_positive_dtime` option admitted them at equal
depth. The [regression](../../../tests/breakpoint.rs) failed with the option
enabled for line 23, year 1, January 2, at 0.75 h and 3.6 mm.
[Rust 5bc2ad1](https://github.com/wepp-in-the-woods/wepp-forest-rs/commit/5bc2ad1f69b297db89e8b30f2314935ce7838727)
retains the option for source compatibility and ignores it. All modes
compare parsed hours and cumulative mm directly, without a minimum spacing
tolerance. The runtime adapter also checks that converted seconds advance.

[Native BRKPT](https://github.com/wepp-in-the-woods/wepp-forest/blob/b96bfced25b7388e930100693f5549df93375a99/src/brkpt.for#L75-L99)
checks the sign of elapsed time only when rainfall increases. For the
following trials, replace only the last point after (0.75 h, 3.6 mm).
A completed 2,700 s interval cannot shrink to 900 s during a dry gap.

| Last point (h, mm) | Native Forest | Rust parser, all modes |
| --- | --- | --- |
| 1, 5.6 | 3,600 s, 0.00559999980 m | Accept |
| 0.75, 3.6 | 2,700 s, 0.00359999994 m | Reject duplicate |
| 0.25, 3.6 | 900 s, 0.00359999994 m | Reject reversal |
| 0.75 or 0.25, 5.6 | Stops with time error | Reject duplicate or reversal |

Reproduce from the repository root. The [native probe](check-brkpt.sh)
extracts Forest `b96bfced25b7388e930100693f5549df93375a99` into a temporary
directory and calls its unmodified routine with GNU Fortran.

```sh
cargo test --locked --test breakpoint
bash docs/work-packages/20261216_mr19_event_state/check-brkpt.sh /workdir/wepp-forest
cargo test --workspace --locked
cargo build --release --locked
target/release/wepp-forest-rs forcing tests/fixtures/climate/midnight.cli
```

All four focused tests passed. Both `forcing` and `run` rejected the four
bad endings before writing any rows, with line 23 and both times in the
error. The valid forcing CSV matched the parent byte for byte. The locked
workspace suite passed 460 tests with three ignored. The [five full-history
controls](../20261216_midnight_rollover/package.md#first-increment--mr-19)
at `a9907ed` and `5bc2ad1` matched across 25,567 OFE-days. Daily, element,
outlet and boundary CSVs and binary passes were byte-identical. Maximum
daily and full-period differences were zero at output precision.
