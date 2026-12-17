# MR-07 · Ponding and depression storage across midnight

**Hourly timed rain verified · 16 December 2026** · [Campaign](../20261216_midnight_rollover/package.md) · [MR-19](../20261216_mr19_event_state/package.md) · [Requirements](../../requirements/midnight-rollover.md#follow-the-same-event-through-the-calculation)

**Handoff** — [MR-08](../20261216_mr08_recession/package.md#recession-results)
replaced the prefix estimate below with a mobile balance and verified
dry-day runon. [MR-09](../20261216_mr09_sediment/package.md#connected-histories)
preserved the water controls through sediment recession. The [MR-19 review](../20261216_mr19_event_state/package.md#acceptance-review)
includes their repeat alongside MR-03. Results below describe the MR-07 build.

## Verified hourly path

Rust [ad7646c](https://github.com/wepp-in-the-woods/wepp-forest-rs/commit/ad7646c1350c51464b94c07834f31118e48bf18d)
against parent `04039684ea410996bd60e80632250bc06afc2acd`, Linux x86-64,
Rust 1.92.0. The [negative control](probe.rs) reproduced the table below.
A first-minute assertion on fresh halves failed on the parent at 0.033960614
versus 0.033073884 m (binary32 addition).

- Each [event cursor](../../../src/continuous/precipitation.rs) owns a
  [wetting front and depression](../../../src/event/ponding.rs). Only the
  retained metres add to closing physical storage. The front is the integral
  of soil entry before recession infiltration. Its Green-Ampt integral
  supplies the equivalent ponding time under the current conductivity and
  suction. The receiving soil column supplies remaining pore space.
- [Hourly timed rain](../../../src/continuous/hourly.rs) stops on minute
  boundaries and every forcing change, including the leading and trailing
  dry intervals. It takes interception from the leading water once using
  the compensated daily net supply. It advances even below conductivity.
  Wetting, storage and cumulative fluxes use binary64. Daily rows and
  column inputs retain REAL precision. Trace row times here are seconds
  since midnight and infiltration excludes retained and recession water.
- The physical onset is at Fp. The timed path omits GRNA's 0.1 mm onset
  allowance, final storm cutoff and last-row reassignment. These depend on
  step size or the reporting horizon. Any water above soil entry fills
  available depressions, then spills. During a lull, rain and standing
  water share the same infiltration capacity and soil room. A positive
  interval without gross rain retires the front and QINF history when
  the store is empty. Interception alone cannot end an episode. This is a
  surface recovery assumption. Soil moisture still carries forward.
- The [driver](../../../src/continuous/mod.rs) keeps Forest's equivalent
  hydraulics and local depression depth on each OFE. Only the accepted
  contour or field solution commits state. Storage change adjusts water
  available to connected routing before soil allocation. Dry drainage
  contributes no rain energy. Daily mode and ordinary untimed starts retain
  the legacy solve. Timed storms wholly within a day use the same new grid
  and accounting as crossings. Concurrent melt and furrow inflow remain
  separate paths under MR-02–04.

### Continuity and independent checks

The [report test](../../../src/continuous/precipitation.rs) holds all physical
inputs fixed. State snapshots compare exactly before and after writing.
Every minute agrees exactly with the run omitting reports, including entry,
overflow, runoff, ponding and remaining water. Checkpoints bracket onset
and filling by one second. The 80 mm storm is followed by a 120 s gap,
2 mm in 60 s, a 1,620 s gap and another 2 mm burst. Even the 1 mm store
empties before the last burst. The [daily-buffer test](../../../src/continuous/hourly.rs)
also runs one hour versus two half hours through drainage. It compares the
first receiving minute and subsequent rows and checks integrated soil input
and runoff within four binary32 epsilons at 80 mm for cumulative conversions.

[Physical controls](../../../src/event.rs) check the implicit equation
below at each minute within one relative root bracket (10⁻¹²) per solve.
The interval budget allows six binary64 epsilons at opening depth plus
net input. Entry + recession infiltration + runoff + closing depth equals
that supply. The light-rain test drains 0.50 to 0.47 mm in 60 s with
0.03 mm input and 0.06 mm entry, then admits only 0.10 mm into limited
soil room. Onset, filling and conductivity have separate boundary tests.

The following depths are mm to six decimals. The first three pairs are
cumulative post-storage excess, Rust timed / uninterrupted native GRNA.
The last pair is integrated runoff after QINF. Native inputs and REAL
precision match the historical control. The [native probe](check-grna.sh)
compiles the pinned routines in scratch. At intermediate times it subtracts
the independently known full store from raw excess. It reads GRNA's final
runoff directly.

| Suction / capacity (mm) | Midnight | 00:01 | 00:30 | Runoff through 00:30 |
| --- | ---: | ---: | ---: | ---: |
| 10 / 0 | 32.769451 / 32.769457 | 33.960610 / 33.960611 | 68.982950 / 68.982959 | 68.805734 / 68.896167 |
| 0 / 0 | 38.200000 / 38.200002 | 39.473333 / 39.473336 | 76.400000 / 76.400004 | 76.341808 / 76.341815 |
| 0 / 1 | 37.200000 / 37.200004 | 38.473333 / 38.473338 | 75.400000 / 75.400002 | 75.341836 / 75.341836 |

The 10 mm suction case gives 11.017050 mm of soil entry. Both zero-suction
cases admit 3.600000 mm. Native terminal FF in the third case is 4.600003
mm including the detained water. Streaming retains 1 mm separately.

### Recession limit

QINF estimates final discharge for the excess accumulated so far. The timed
solver evaluates each wet prefix and bounds incremental runoff between zero
and that interval's excess. It credits the remainder to soil once. A report
does no hydraulic work. This approximation cannot delay a mobile tail.
In the 10 mm case, cumulative recession infiltration reaches 0.177216 mm
before midnight. The terminal-only formula would reduce that to about
0.0868 mm, requiring a debit to past entry. The test independently evaluates
both algebraic branches for unit geometry and verifies the maximum loss
over these prefixes, allowing 16 REAL epsilons for QINF arithmetic. The
0.090433 mm runoff difference from Forest survives without a report.
Replace this approximation only with a balanced routing history under MR-08.

### Full histories

Use the [MR-19 configurations](../20261216_mr19_event_state/package.md#executable-and-receiver-checks)
without parameter changes. Compare CSV by OFE, year and Julian day.
Grand Lake uses synthetic year 1. McKenzie Bridge year 1 maps to 2020
and year 2 to 2021. Depths are round-trip REAL mm and sediment is binary64
kg/m of width. Pairs below give parent / revised. Period values sum daily
fluxes or give the last soil stock. Rain differences are zero throughout,
with 89.2 mm at Grand Lake and 100 mm per connected OFE.

| Plane and quantity | Day of largest absolute change | Daily pair | Period pair |
| --- | ---: | ---: | ---: |
| Grand Lake 1 excess | 60 | 20.832360 / 26.465610 | 35.047738 / 40.680983 |
| Grand Lake 1 runoff | 60 | 14.935796 / 26.465610 | 23.122061 / 34.651869 |
| Grand Lake 1 soil water | 60 | 68.947640 / 57.470320 | 14.452659 / 14.451850 |
| Grand Lake 1 lateral | 63 | 1.189999 / 0.621328 | 40.081501 / 32.535906 |
| Grand Lake 1 deep | 82 | 0.024480 / 0 | 1.432080 / 1.353540 |
| Grand Lake 1 sediment | 60 | 16.033840 / 31.348446 | 21.709538 / 37.024136 |
| McKenzie 1 excess | 60 | 5.039054 / 17.393795 | 5.039054 / 17.393795 |
| McKenzie 1 runoff | 60 | 11.011449 / 15.694544 | 11.011449 / 15.694544 |
| McKenzie 1 soil water | 92 | 303.375060 / 298.691200 | 308.538060 / 304.355530 |
| McKenzie 1 sediment | 60 | 0.274988 / 0.391939 | 0.274988 / 0.391939 |
| McKenzie 2 excess | 60 | 5.039058 / 17.393795 | 5.039058 / 17.393795 |
| McKenzie 2 runoff | 60 | 10.897907 / 15.167145 | 10.897907 / 15.167145 |
| McKenzie 2 soil water | 92 | 303.715670 / 300.273380 | 308.878660 / 305.743800 |
| McKenzie 2 sediment | 60 | 0.411064 / 0.581322 | 0.411064 / 0.581322 |

Grand Lake day 59 first differs at 23:32 in cumulative throughfall,
0.663173 versus 0.663174 mm, from rounding the compensated dose. Closing
excess is 14.215378 versus 14.215373 mm. The new front is 23.781134 mm.
Interception is 2.0034935 and 2.003494 mm on days 59 and 60. Suction is
17.188242 then 5.6369295 mm (parent 5.636932 on day 60). At 00:01 both
have zero net water. At 00:02 the parent admits all 0.663173 mm. The new
solve admits 0.411668 and exports 0.251506 mm excess. Day 60's runoff
increase includes 5.633250 mm additional excess and 5.896564 mm less
recession infiltration. The prefix bound is active. Daily inputs differ,
so use the controlled experiment above to isolate continuity.

Both connected planes open day 60 with front 39.473437 and retained depth
0.052493 mm. First-minute entry changes from 0.859533 to 0.770040 mm.
OFE 1 exports 15.694544 mm over 200 m² and OFE 2 receives 31.389088 mm
over 100 m², both 3.1389088 m³. The [executable tests](../../../tests/timed_rain.rs)
also cover year end and a dry receiver. With Grand Lake grade 0.01,
length 20 m and width 10 m, 40 mm ending at midnight leaves 8.960000 mm.
The first dry minute admits 0.422652 mm and the first hour drains it all.
The test reconciles soil change, losses and ET. Repeating on day 365 leaves
8.960000 mm reported separately from zero pending rain.

The [routed replay](../20261216_mr19_event_state/replay.py) matched whole
events and dated observations byte for byte across 365 daily, pass and
budget rows, 52,560 outlet intervals and 3,650 bed rows. Both routers
matched with the same revised pass. Surface m³ prints nine decimal places.
Sediment and residuals below are rounded to six decimals. Surface and
sediment differences peak on day 60. The largest change in the water
residual occurs on day 61, +0.190027 to +0.072260 m³ (−0.117767 m³).

| Quantity | Day 59 revised | Day 60 parent / revised | Year parent / revised |
| --- | ---: | ---: | ---: |
| HBP surface (m³) | 758.787354 | 1384.404297 / 2453.106934 | 2143.192078 / 3211.894287 |
| HBP sediment (kg) | 2113.626932 | 5971.001944 / 11674.161317 | 8084.631923 / 13787.788249 |
| Outlet sediment (kg) | 523.957496 | 1932.462816 / 4116.891598 | 2456.421100 / 4640.849094 |
| Channel residual (m³) | +42.692902 | −63.146744 / −63.162094 | −20.716784 / −20.717072 |

MR-10–12 remain open. Element 2 still exports 97.967598 kg in the interval
ending 23:20 before the 23:30 storm. The expected pre-storm mass is zero.

### Verification

Run the [commands below](#executable-checks-and-handoff) with a saved
`0403968` release binary. Also run the following from the root.

```sh
cargo fmt --all -- --check
cargo test --locked --lib midnight_ponding -- --nocapture
bash docs/work-packages/20261216_mr07_ponding/check-grna.sh /workdir/wepp-forest
python3 docs/work-packages/20261216_mr19_event_state/replay.py "$before"
```

Formatting, 17 focused event tests, nine executable tests and the locked
workspace passed (476 passed, three ignored). Daily mode matched the parent
on both timed histories. All five control histories matched in four CSV
views and HBP across 25,567 OFE-days. All corresponding daily maxima
and period differences were zero at output precision.

The additional [agricultural corpus](../20261211_agricultural_management/package.md)
expects positional run files, rejected by both binaries. In scratch, use
`tools/convert_run.py` on each staged `p2.run` and pass `p2.run.toml` to
the CLI for both daily and harvest views. All 25 cases and 83 operations
passed and both views matched the parent exactly. The separate high-ridge
contour check passed in daily mode. In hourly mode both builds failed its
year 1 day 1 strip equality with 72.20499 mm on 20 m and 72.34458 mm on
135.9 m. This untimed discrepancy predates MR-07.

## Historical reset

The [timed rain cursor](../../../src/continuous/precipitation.rs) delivers
the correct depth to each date. The [driver](../../../src/continuous/mod.rs)
at the parent calls [solve_plane](../../../src/event.rs) with a daily shape.
`solve_plane_with_runon` starts with an empty row and no ponding time.
`surface_excess` initializes depression storage locally and overwrites
the final infiltration with liquid minus storm excess. A daily call can
therefore lose the wetting history and credit storage capacity again.

Compare the pinned Forest [GRNA](https://github.com/wepp-in-the-woods/wepp-forest/blob/b96bfced25b7388e930100693f5549df93375a99/src/grna.for#L274-L292)
and [DEPSTO](https://github.com/wepp-in-the-woods/wepp-forest/blob/b96bfced25b7388e930100693f5549df93375a99/src/depsto.for#L133-L186)
for the original state updates. Keep native Forest unchanged. The separate
[openWEPP infiltration kernel](https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/crates/openwepp-hillslope-orchestrator/src/ofe_routing/infiltration.rs)
uses different runon physics. Keep the existing connected-plane model.

## Reproduce the reset

Use Rust [0b6db4e](https://github.com/wepp-in-the-woods/wepp-forest-rs/commit/0b6db4ed956db5c33cb344fcb42fc51bdee12d3d).
Run from the repository root with the default Cargo target directory.
The probe prints historical observations. It deliberately gives the second
half a fresh solve, so it remains a negative control after implementation.

```sh
cargo build --release --locked
pkg=docs/work-packages/20261216_mr07_ponding
work=$(mktemp -d)
rustc --edition 2024 "$pkg/probe.rs" -L dependency=target/release/deps \
  --extern wepp_forest_rs=target/release/libwepp_forest_rs.rlib -o "$work/probe"
"$work/probe"
```

Use the MR-19 strong storm of 80 mm from 23:30 to 00:30. Supply explicit
60 s endpoints so the duration-dependent grid cannot change between the
3,600 s solve and the two 1,800 s solves. Use the existing reponding
test's conductivity of 10⁻⁶ m/s and nonbinding storage of 2 m. Set
interception, percolation and runon to zero. Compare cumulative surface
excess after DEPSTO and before QINF, in mm rounded to six decimals.
Both paths agree at midnight in each case.

| Suction / depression capacity (mm) | Midnight | 00:01 continuous | 00:01 fresh | 00:30 continuous | 00:30 fresh |
| --- | ---: | ---: | ---: | ---: | ---: |
| 10 / 0 | 32.769457 | 33.960614 | 33.073882 | 68.982959 | 65.538913 |
| 0 / 0 | 38.200002 | 39.473336 | 39.473335 | 76.400004 | 76.400004 |
| 0 / 1 | 37.200004 | 38.473338 | 37.473337 | 75.400002 | 74.400008 |

**Ponding check.** For uniform rate `r`, conductivity `K` and effective
suction `S`, the onset depth is `Fp = K S / (r − K)` and onset time is
`tp = Fp / r`. After onset, solve
`F − Fp − S ln((F + S) / (Fp + S)) = K (t − tp)` for cumulative infiltration
in metres. With 10 mm suction, onset is about 21.2 s after 23:30. At
3,600 s the independent solution gives 11.017050 mm infiltration and
68.982950 mm excess. A fresh solve loses about 3.444 mm of excess.

**Storage check.** With zero suction the soil admits 3.6 mm in one hour.
The control leaves 76.4 mm. A 1 mm depression fills before midnight and
remains full under steady excess, leaving 75.4 mm. Two fresh solves withhold
that millimetre twice. This comparison isolates storage from the ponding
clock. The final row's infiltration field includes withheld water, so trace
soil entry and retained surface water separately.

## Original implementation and acceptance criteria

1. Extend the per-OFE event state with cumulative infiltration, the active
   ponding clock or equivalent, and the depth and drainage history needed
   to resume depression storage. Keep every stock with one owner. Borrow
   it for each step and discard completed daily buffers. Avoid applying
   the end-of-event adjustment merely because a report is due.
2. Preserve the forcing grid and hold soil properties, temperature, ET,
   cover and management fixed in the paired test. Snapshot state on both
   sides of the report and require exact equality. Compare interval fluxes
   through recovery, including the first minute, ponding transitions,
   excess and runoff. Derive tolerances from precision and operation count.
3. Check opening surface water plus net rain equals soil entry, outgoing
   excess and closing surface water. Reconcile recession infiltration
   separately when following excess to runoff. Count neither pending rain
   nor cumulative infiltration as a second water stock.
4. Test a partial store, a full store, a dry interval with retained water,
   drainage to empty and a second burst. Document the physical recovery
   rule. Exercise reports just before, at and after ponding and filling.
   Preserve the existing reponding and no-ponding controls. Check a dry
   next day and a final report with water still retained.
5. Wire the handoff through the production driver. Trace paths that skip
   the solve when intensity falls below conductivity. Verify soil updates
   and interception only charge water once. Check daily mode separately
   and document any changes to established within-day behavior.

## Executable checks and handoff

Replay [Grand Lake P1](../20261216_mr19_event_state/package.md#routed-replay-and-limits)
from initialization. To capture both dates before the temporary deck
expires, insert these lines after `daily = run("run", h)` inside `replay`
in a scratch copy of [replay.py](../20261216_mr19_event_state/replay.py).

```python
    if not observed:
        for day in (59, 60):
            run("run", h, "--trace", "1", str(day))
```

Read the traces on stderr. At the baseline, OFE 1 ended day 59 with
14.215378 mm of excess. The new solve started
at zero and its first 60 s had zero liquid. Check the interception requests
of 2.0034935 and 2.003494 mm and suction of 17.188242 and 5.636932 mm
respectively. The daily inputs differ. Use the fixed-grid test to isolate
the reset before attributing any deck change to it.

```sh
cargo test --locked --lib event::tests
cargo test --locked --test timed_rain --test breakpoint
cargo test --workspace --locked
cargo build --release --locked
python3 docs/work-packages/20261216_mr19_event_state/replay.py
bash docs/work-packages/20261216_midnight_rollover/compare-ownership.sh "$before" "$PWD/target/release/wepp-forest-rs"
```

The baseline passed 469 workspace tests with three ignored. For the final
comparison, set `before` to a separately saved baseline release executable
for the [five full-history controls](../20261216_midnight_rollover/package.md#first-increment--mr-19).
Record the regression, revisions, first differing interval, daily maxima
and period totals by OFE, with units and precision. Compare matched inputs
with native Forest and explain departures with the independent checks.
The baseline routed replay matched both rain representations over 365 days.
Keep MR-19 open for recession and sediment. Track the early outlet sediment
and channel water residual under MR-10–12 and pass admission under MR-05–06.
