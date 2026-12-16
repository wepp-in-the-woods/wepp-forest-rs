# MR-19 · Persistent event state

**In progress · 16 December 2026** · [Campaign](../20261216_midnight_rollover/package.md) · [Requirements](../../requirements/midnight-rollover.md#persistent-event-state)

**Next action** — Write the paired storm test below against the production
interval step. Start with one snow-free OFE, one timed input and fixed
weather. Add an owned `EventState` to [`PlaneState`](../../../src/continuous/mod.rs)
with a cursor for pending precipitation. The ownership refactor and the
breakpoint input checks are in place. The continuous driver still accepts
only no-breakpoint CLIGEN days. Timed delivery remains open.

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

## Remaining checks

- Repeat with two OFEs. Give each its assigned rain once. Trace runon as a
  separate transfer and reconcile volumes using each OFE's area.
- Test storm ends one second before, at and after midnight, a dry following
  date, overlapping forcing, leap day, year end and a final report while
  3.6 mm is still pending. Check restart if supported.
- Integrate the timed input with the driver under MR-01. Preserve intensity
  changes and gaps. Keep observed daily precipitation separate from events
  assigned in full to their start date.
- Keep MR-19 open through the ponding, recession and sediment cases in the
  [acceptance test](../../requirements/midnight-rollover.md#acceptance-test-for-mr-19).
  Add persistent fields as those processes connect. Use their physical
  completion conditions. Keep pass admission under MR-05–06 independent.
- Follow the [replay and closeout checks](../../requirements/midnight-rollover.md#how-to-close-an-item)
  and record the first differing OFE, date, interval and quantity here.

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
