# MR-03 and MR-04 · Irrigation across midnight

**Baseline reproduced · 16 December 2026** · [Campaign](../20261216_midnight_rollover/package.md) · [Requirements](../../requirements/midnight-rollover.md#first-corrections) · [MR-19 review](../20261216_mr19_event_state/package.md#acceptance-review)

**Next action** — Start with MR-03. Make the 6 mm split fail in a production
regression, then carry the tail and its five sediment classes into the
first dry interval. This is the outstanding MR-19 acceptance case. MR-04
covers the separate schedule decision for water still to be applied.

## Reproduce the baseline

Use Rust [ef5db94](https://github.com/wepp-in-the-woods/wepp-forest-rs/commit/ef5db943f1d243d7bacbc524d52f3a1072f97678).
From the repository root, save the parent release before editing. Keep
`work` for comparison. The [probe](probe.sh) exports the pinned revision
to scratch. It prints historical observations even after a correction.
The [replay](replay.py) uses the supplied executable and retains generated
run files, daily CSVs and day 150–152 traces for the three modified cases.

```sh
pkg=docs/work-packages/20261216_mr03_mr04_irrigation
work=$(mktemp -d)
cargo build --release --locked
cp target/release/wepp-forest-rs "$work/before"
bash "$pkg/probe.sh"
python3 "$pkg/replay.py" "$work/parent" --binary "$work/before"
```

### MR-03 · Tailwater already supplied

[Partition::furrow](../../../src/continuous/hourly.rs) deposits on the
current date's 24 slots, then rescales those slots to the entire tail.
The probe supplies 4 mm of soil entry over 22:00–24:00 and 6 mm of
uniform tailwater over 3,600 s. Only the arrival changes. For each
half-open interval, multiply the original depth by its overlap in seconds
divided by 3,600. The table rounds binary32 input depths to six decimals.

| Arrival (s from D start) | Observed D (mm) | Required D (mm) | Required D+1 (mm) |
| ---: | ---: | ---: | ---: |
| 82,799 | 6 | 6 | 0 |
| 82,800 | 6 | 6 | 0 |
| 82,801 | 6 | 5.998333 | 0.001667 |
| 84,600 | 6 | 3 | 3 |
| 86,400 or 86,401 | Interval support error | 0 | 6 |

For the 23:30 arrival, closing mobile tailwater is 3 mm. The first dry
minute releases 0.1 mm. The tail empties at 00:30. No new supply, rain
energy or second soil credit is due on D+1. The last two rows exercise
the partition directly, independently of which schedules produce them.

### P2 executable controls

Replay the [archived management cases](../../../diagnostics/hillslopes/management/release_audit/)
from initialization through all 365 days of simulation year 1. One OFE,
soil 7778, KSFLAG 1, management 98.4, hourly balance, original climate,
PMET and groundwater files. The six unmodified fixed, depletion and
combined schedules are controls. Each trial below replaces only the
fixed schedule. Days 150–152 are rainless.

| Day 150 supply | Applied (mm) | Tail on D / D+1 (mm) | Overlap D / D+1 (mm) | Export D / D+1 (kg/m) |
| --- | ---: | ---: | ---: | ---: |
| Furrow, 00:00–01:00 | 66.22517 | 6.1827602 / 0 | 6.182760 / 0 | 19.039405 / 0 |
| Furrow, 23:00–24:00 | 66.22517 | 6.1827426 / 0 | 4.407414 / 1.775329 | 20.237666 / 0 |

Both supply 0.003 m³/s per furrow for 3,600 s, or 10.8 m³ over a
135.9 m × 1.2 m strip. The field width is 894 m. The late
[hydraulic solve](../../../src/continuous/furrow.rs) gives arrival
84,850.4375 s and duration 2,173.734375 s. The uniform tail ends
624.171875 s into day 151. The overlap check uses the recorded REAL
event depth and times. It isolates allocation from differences between
the early and late advance solves. Compare sediment against uninterrupted
transport with the same forcing. Its concentration may vary during recession.

### MR-04 · Supply still pending

The day 150 sprinkler requests 20 mm at 10⁻⁷ m/s, nozzle factor 1.
[Application::checked](../../../src/continuous/irrigation.rs) caps the
dose at one day. The CSV gives 8.639999 mm on day 150 and zero on every
other date. The nominal unaccounted request is 11.36 mm.

For an accepted continuous request starting at midnight, 200,000 s
delivers 8.64, 8.64 and 2.72 mm over three dates. The remainder after
each date is 11.36, 2.72 and 0 mm. The last portion lasts 27,200 s.
Keep unapplied supply outside physical storage. If a schedule cannot be
represented, reject it explicitly before changing state. Preserve the
existing explicit rejection of unsupported fixed furrow intervals unless
their complete schedule and hydraulics are implemented.

## Implementation and acceptance

1. Separate a scheduled request, water applied at the head and water
   leaving the toe. Give pending application and undelivered tailwater
   separate owners in [event state](../../../src/continuous/precipitation.rs).
   Retain origin, source date, receiving OFE, rate, remaining interval
   and depth. Keep the original advance and recession clock. A midnight
   report must neither repeat the hydraulic solve nor trigger a new dose.
2. Trace the [driver](../../../src/continuous/mod.rs) through preparation,
   FIN, hourly soil updates, tailwater, peak and erosion. Changing the
   24-slot weights alone leaves full-event runoff in the daily calculation.
   Close opening water + actual supply + other arrivals against entry,
   outlet and closing water. Debit the tail once. Preserve source labels
   in `irrigation_mm`, `irrigation_runoff_mm`, rain and snow components.
   Check saturation return independently. No overhead energy or canopy
   interception comes from furrow water.
3. Supply the [sediment solver](../../../src/continuous/erosion/timed.rs)
   with the accepted furrow hydraulic history. Avoid routing the same
   tail through the rainfall wave twice. Account for the end of inlet
   supply separately from continuing shear at the outlet. Balance opening
   mobile kg, arrivals, detachment, deposition, departures and closing kg
   by class and source. Preserve rill widths, bed credits and attached
   loads. Require zero export without supporting water. Use [MR-09's
   independent checks](../20261216_mr09_sediment/package.md#independent-checks).
4. Compare identical calculation steps with and without reading the report.
   Check exact state equality across the read, first receiving interval,
   hours 24 and 1, all later stocks and completion times. Test full
   infiltration, a real dry gap, a new input during recession, leap day,
   year end and termination with water and sediment outstanding. Report
   unfinished stocks separately. Keep unsupported mixtures explicit.
5. For MR-04 test durations just below, at and above one day, depletion
   planning versus actual supply, continuation across year end and a new
   fixed or depletion request while one is pending. Preserve fixed-date
   precedence and one trigger per accepted operation. Reconcile requested,
   applied, pending and explicitly rejected or skipped amounts. Update the
   existing sprinkler cap test and [run-file guidance](../../run-files/v1/hillslope.md)
   with the selected behavior. Keep the one-OFE steady furrow scope.
6. Check [Forest FURRUN](https://github.com/wepp-in-the-woods/wepp-forest/blob/b96bfced25b7388e930100693f5549df93375a99/src/furrun.for#L161-L174)
   and [IRRIG](https://github.com/wepp-in-the-woods/wepp-forest/blob/b96bfced25b7388e930100693f5549df93375a99/src/irrig.for#L487-L496)
   on matched inputs. Inspect the [earlier P2 comparison](../20261213_hillslope_support/package.md#scope-and-invariants)
   and pinned openWEPP irrigation parsers before translating routines.
   Explain departures with overlap and independent balances. Keep native
   Forest unchanged.

## Verification and handoff

```sh
cargo fmt --all -- --check
cargo test --locked --lib furrow
cargo test --locked --lib irrigation
cargo test --locked --test timed_rain --test breakpoint
cargo test --workspace --locked
cargo build --release --locked
python3 "$pkg/replay.py" "$work/revised"
python3 docs/work-packages/20261216_mr19_event_state/replay.py
bash docs/work-packages/20261216_midnight_rollover/compare-ownership.sh "$work/before" "$PWD/target/release/wepp-forest-rs"
```

The parent passed 493 workspace tests with three ignored. All nine P2
histories completed. Compare parent and revised rows by OFE, year and
Julian day. Record revisions, first divergent interval, units, precision,
daily maxima and period totals. If an unsupported request now fails,
verify the diagnostic and absence of partial output. Derive tolerances
from arithmetic and serialization. Repeat daily-mode controls and check
CSV, Parquet, peaks and admitted pass readback. Track the [HBP detachment
date convention](../20261216_mr09_sediment/package.md#output-compatibility)
under MR-14. Keep winter timing, pass thresholds and channel findings
separate. Reassess each MR-19 criterion, record any remaining gaps, and
update the register, linked packages, index and board.
