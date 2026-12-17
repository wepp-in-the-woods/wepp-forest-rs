# MR-03 and MR-04 · Irrigation across midnight

**Verified for supported schedules · 16 December 2026** · [Campaign](../20261216_midnight_rollover/package.md) · [Requirements](../../requirements/midnight-rollover.md#first-corrections) · [MR-19 review](../20261216_mr19_event_state/package.md#acceptance-review)

**Handoff** — Retain the [water and sediment checks](#water-and-sediment)
and [schedule controls](#scheduling). The [MR-19 review](../20261216_mr19_event_state/package.md#acceptance-review)
covers the last dry receiving interval. Review [absolute furrow yields](#sediment-sensitivity)
against observations before release. Keep pass admission and channel timing
separate. All native work remains deferred.

## Verified irrigation

Rust `058ec635d1df60305aa871b8425a9b680a039f8d` on Linux x86-64, Rust 1.92.0, compared with the saved
release at `2838d6cbd8fa5ff974cbafa10698a69bf84d575d` (same solver as
`ef5db94`). The baseline below retains its original observations. The
pinned openWEPP `ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2`
fixed-date and depletion parsers provide the requests. Forest
`b96bfced25b7388e930100693f5549df93375a99` provides hydraulic and
schedule references. The [matched probe](check-irrigation.sh) builds
unmodified routines from an archive in scratch.

### Water and sediment

The initial production assertion at 84,600 s failed with
0.006000000052154064 m versus 0.003000000026077032 m. All six
[overlap cases](#mr-03--tailwater-already-supplied) now pass. A
[recession](../../../src/continuous/furrow.rs) belongs to the receiving
OFE and retains the source day, supply and outlet endpoints, depths and
wetted geometry. Subtract cumulative volumes at the minute grid and
hydraulic endpoints. At 23:30 the one-hour tail delivers 3 mm per date,
0.1 mm in the first dry minute and nothing after 00:30. A later application
can start before the first clears. The two advances retain distinct loads.

FURRUN on the recorded late arrival and retreat, with the same 10.8 m³
and integrated infiltration, gives 0.0662251636 m applied, 0.0600424260 m
entry, 0.00618274277 m runoff and 2.84429552 × 10⁻⁶ m/s over 2,173.73438 s.
Rust matches those REAL hydraulic operands. FURRUN provides an effective
rectangle. Its within-event soil history is an approximation. Allocate
the infiltrated remainder over supply, funding all tailwater by cutoff
or the earlier toe completion. Reject a tail requiring future supply.
The driver's FIN excludes the complete original tail once. Closing stocks
include undelivered tailwater. After cutoff the remaining outflow draws
on that stock. The rain wave never routes it again.

[Transport](../../../src/continuous/erosion/timed.rs) uses one mixed
volume per steady advance. Integrate wet time at the 31 FURADV/FURREC
nodes with trapezoids in distance. Approximate a linear discharge profile
between the live head and toe rates and use its mean for SHEARS over the
mean grade. The head rate goes to zero at cutoff. The outlet still exerts
shear until the tail clears. Only the toe outflow fraction of mobile water
can export load. Use the [MR-09 laws](../20261216_mr09_sediment/package.md#verified-hourly-transport)
for YALIN capacity, detachment, settling, rill width and source-bound
chemistry. No splash or canopy credit comes from the head. The aggregate
gross amounts are spread uniformly for spatial summaries. Internal
detachment locations remain unresolved. Fully infiltrating applications
supply soil alone. Saturation return originates at the toe and carries
no extra detached load.

| Hourly P2 late | Day 150, hour 24 | Day 151, hour 1 |
| --- | ---: | ---: |
| Actual supply (mm) | 66.22517 | 0 |
| Soil entry from furrow (mm) | 60.04242 | 0 |
| Outlet depth (mm), also peak hourly mean (mm/h) | 4.407414 | 1.775329 |
| Closing tail (mm) | 1.775329 | 0 |
| Maximum shear / adjusted critical (Pa) | 8.868355 / 4.102142 | 3.695358 / 4.116102 |
| Physical detachment (kg) | 104,523.940263 | 0 |
| Deposition (kg) | 0 | 4,507.133002 |
| Closing suspension (kg) | 30,170.841992 | 0 |
| Admitted HBP readback (m³) | 535.476929 | 215.692902 |
| Admitted HBP readback (kg) | 74,353.098270 | 25,663.708991 |

The first 60 s at 23:00 now add 1.103753 mm at the head, credit
1.000707 mm to entry and store 0.103046 mm with zero outlet. The parent
only had a whole-hour erosion step. The first toe discharge starts at
84,850.4375 s. Both dates together deliver the same water to REAL
precision. The first dry minute discharges 0.170658 mm with no soil
credit. Width stays 0.080923 m across the read. The final 24.171875 s
empty all five classes at second 624.171875. Day 152 is clear. Daily
balance supplies 4.407689 and 1.776037 mm from its own entering soil
history. Both modes report the maximum hourly mean on furrow dates.
Daily soil still advances once with any saturation return at day close.

The [uninterrupted control](../../../src/continuous/erosion/timed/tests.rs)
holds physics and grid fixed, advances through two days in one call and
compares every step, class, source and stock with a split run. Reading the
report changes no state. The [executable regressions](../../../tests/irrigation.rs)
check hours 24 and 1 in paired HBP, an overlapping shower, a new furrow
advance and invalid supply. A 43,200 s stress supply yields 226.26492 mm
of direct tail and 457.95572 mm of independent saturation return on day
150. The furrow CSV adds `furrow_return_mm` to prevent classification as
rain. Parquet retains total Q and excludes both from QRain and QSnow.
Parquet keeps physical gross dates. Paired HBP dates detachment at
disposition under the [MR-14 convention](../20261216_mr09_sediment/package.md#output-compatibility).

The unmodified fixed schedule on day 180 supplies 22.075056 mm and
0.3 mm of rain with no direct outlet or sediment. The two-year test repeats P2 management with dry 18/8 °C weather in
2020–21. February 29 receives 1.478553 mm, January 1 receives 3.042147 mm,
both with positive sediment and zero new supply. The last December 31
reports 3.002914 mm still mobile plus five suspended masses. No extra
calendar day is simulated.

### Sediment sensitivity

The [final comparison](../20261216_midnight_acceptance/package.md#matched-furrow-experiments) repeats these experiments after MR-02.
Absolute yields change substantially. Early P2 export rises from
19.039405 to 112.141064 kg/m and late export from 20.237666 to
111.875623 kg/m. The original hourly steady route balanced an inlet
against an hourly mean outlet, with 681,174.758 kg gross detachment and
663,082.285 kg deposition on the late date. The mixed calculation
allows pre-arrival suspension, inhibits detachment as load approaches
capacity and settles overload during recession. The early case also
changes, so moving the reporting cut cannot explain the increase.

In separate scratch copies rebuild release after changing only the
60 s grid in `Recession::advance_to` to 30 and 15 s. Late export becomes
111.502157 and 111.284627 kg/m. Early export becomes 111.717339 and
111.472151 kg/m. In another 60 s diagnostic, replacing the mean discharge
in `State::furrow` with the toe discharge alone gives 56.767017 kg/m
late and 57.761010 early. This removes shear during advance and is only
a sensitivity check. Retain the measured inlet. These tests verify
transport accounting and identify sensitivity to internal hydraulics.
They do not validate absolute field yields. No parameter was fitted.

### Scheduling

[Pending sprinkler requests](../../../src/continuous/irrigation.rs)
keep source date, kind, rate, nozzle, requested and remaining depth on
each OFE. A fixed date on any OFE takes precedence over depletion. A new fixed dose interrupts the same OFE's unfinished dose,
which resumes at the first midnight after that fixed operation finishes.
Multiple interruptions resume in reverse order. Pending doses suppress
new depletion decisions through the final delivery date. The furrow
depletion pass plans only. The final cutoff controls actual supply.
Skipped targets give the reason on stderr. A fixed interval ending at
86,401 s fails before any output, as does a planned overlong head supply.
The CLI buffers irrigated output until the simulation succeeds.
See the [run-file limits](../../run-files/v1/hillslope.md#additional-inputs).

Native IRRIG gives 86,400 s and 0.00863999967 m on day 150 and zero
on day 151. Rust now keeps the unserved 11.35999989 mm outside physical
stocks. Days 150–152 give 8.639999, 8.639999 and 2.7200003 mm in CSV.
The remainder after day 151 is 2.72000022 mm, about 27,200 s. Final
pending water is zero. The first additional supply starts at day 151
second zero. A 3 mm fixed interruption on January 1 preserves the old
balance. The last date reports another unfinished 11.36 mm separately.
The combined depletion and fixed test delivers 23 mm once.

At 1.26 × 10⁻⁸ m/s the rounded daily capacity divided by rate is
86,400.0078125 s. The parent failed after 149 days on a 2 mm fixed
request at that rate. The revised 365-day replay gives 1.0886401 and
0.91136 mm on days 150 and 151. Full capacity now ends at midnight. The tests
cover neighboring REAL depths with and without rain. An initial change
to every DISAG endpoint perturbed the ordinary combined schedule on day
159 (25.507376 to 25.507368 mm). Limiting the correction to endpoints
that reach midnight preserves interior forcing.

### Full histories and checks

The [comparison table](comparisons.csv) matches OFE 1, year 1, days
1–365 for all nine decks in hourly and daily mode. It gives first changed
date, maximum absolute daily difference and both values and period sums.
Peak sums are diagnostic. Depths and peak use round-trip REAL output,
sediment and storage change binary64. Blank gap dates indicate equality.
All six original schedules retain their application and runoff histories.
The largest hourly runoff change is 1.7753292 mm on late day 151.
Annual Q changes from 13.08621976 to 13.08622036 mm. For the long
sprinkler Q changes from 6.9232442 to 6.9133729 mm, maximum gap
0.005009 mm on day 349. The largest daily sediment change in either
mode is 93.101658 kg/m on early day 150 in hourly balance.

The [audit](audit.py) checks every revised CSV against Parquet water,
peaks and export, reindexes P2 as hill 1 for the single-link reader and
checks admitted volume and kg. It independently sums early and late
intervals by class, including both sides of midnight. Maximum residuals
are 6.94 × 10⁻¹⁸ m and 3.64 × 10⁻¹² kg. Allow 16 binary64 roundings
at the applied or class scale and eight REAL epsilons for area, unit
conversions and printing. HBP volume rounds to 10⁻⁹ m³. The largest
whole-day residual across furrow histories is 0.000246 mm, allowing for
24 updates and ten REAL layers. Late hourly day 150 and 151 residuals
are −0.00004332 and −0.00001064 mm including storage change. The annual
residual is −0.002322 mm.

Run the baseline and verification commands below plus these checks.
The audit requires PyArrow. Use a fresh workspace for each repeat.

```sh
bash "$pkg/check-irrigation.sh" /workdir/wepp-forest
bash docs/work-packages/20261216_mr09_sediment/check-transport.sh /workdir/wepp-forest
cargo test --locked --test irrigation
python3 "$pkg/replay.py" "$work/parent-daily" --binary "$work/before" --daily
python3 "$pkg/replay.py" "$work/revised-daily" --daily
python3 "$pkg/audit.py" "$work"
diff "$pkg/comparisons.csv" "$work/comparisons.csv"
```

Formatting, six furrow and seven irrigation library checks, four irrigation,
nine timed rain and five breakpoint executable checks passed. Locked
workspace tests passed 501 with three ignored. The release rebuild
passed. The five ordinary histories match in all four CSV views and HBP
across 25,567 OFE-days. The [connected histories](../20261216_mr09_sediment/package.md#connected-histories)
match the parent byte for byte for both durations in both modes. The
[Grand Lake replay](../20261216_mr09_sediment/package.md#grand-lake)
repeats the earlier outlet timing and −20.716832 m³ residual unchanged.
These remain separate channel findings.

## Reproduce the baseline

Use Rust [ef5db94](https://github.com/wepp-in-the-woods/wepp-forest-rs/commit/ef5db943f1d243d7bacbc524d52f3a1072f97678).
From the revised repository root, save the parent in scratch. Keep
`work` for comparison. The [probe](probe.sh) exports the pinned revision
to scratch. It prints historical observations even after a correction.
The [replay](replay.py) uses the supplied executable and retains generated
run files, daily CSVs and day 150–152 traces for the three modified cases.

```sh
pkg=docs/work-packages/20261216_mr03_mr04_irrigation
work=$(mktemp -d)
mkdir "$work/source"
git archive 2838d6cbd8fa5ff974cbafa10698a69bf84d575d | tar -xf - -C "$work/source"
(cd "$work/source" && cargo build --release --locked)
cp "$work/source/target/release/wepp-forest-rs" "$work/before"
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

## Original implementation and acceptance criteria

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

## Verification commands

```sh
cargo fmt --all -- --check
cargo test --locked --lib furrow
cargo test --locked --lib irrigation
cargo test --locked --test timed_rain --test breakpoint
cargo test --workspace --locked
cargo build --release --locked
python3 "$pkg/replay.py" "$work/revised"
python3 docs/work-packages/20261216_mr19_event_state/replay.py "$work/before"
bash docs/work-packages/20261216_midnight_rollover/compare-ownership.sh "$work/before" "$PWD/target/release/wepp-forest-rs"
```

The parent passed 493 workspace tests with three ignored. Keep this
baseline separate from the [revised results](#full-histories-and-checks).
