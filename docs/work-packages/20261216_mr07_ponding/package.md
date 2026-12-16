# MR-07 · Ponding and depression storage across midnight

**Reproduced at the routine level · 16 December 2026** · [Campaign](../20261216_midnight_rollover/package.md) · [MR-19](../20261216_mr19_event_state/package.md) · [Requirements](../../requirements/midnight-rollover.md#follow-the-same-event-through-the-calculation)

**Next action** — Turn the [fixed-grid probe](probe.rs) into a failing
continuity test for one OFE. Advance the same storm with and without a
midnight report. Compare the first minute after midnight before comparing
totals. Implement the state handoff in the hourly hillslope driver, then
exercise a real dry gap. No solver changes have landed in this package.

## What restarts

The [timed rain cursor](../../../src/continuous/precipitation.rs) delivers
the correct depth to each date. The [driver](../../../src/continuous/mod.rs)
still calls [solve_plane](../../../src/event.rs) with a daily shape.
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

## Implementation and acceptance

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
