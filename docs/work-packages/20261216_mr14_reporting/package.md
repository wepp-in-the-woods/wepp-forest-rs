# MR-14 · Report dates, peaks and final stocks

**Verified for timed hillslopes and MC4 · 16 December 2026** · [Campaign](../20261216_midnight_rollover/package.md) · [Requirements](../../requirements/midnight-rollover.md#follow-the-same-event-through-the-calculation) · [MR-13 handoff](../20261216_mr13_operations/package.md#verified-arrivals)

**Handoff** — Keep the [verified reports](#verified-reports) and
[connected stocks](#connected-stocks) in the campaign replay. Retain
the [verified wepppyo3 HBP 2.2 controls](../20261216_wepppyo3_hbp22/package.md#verified-reader).
Native Forest remains unchanged.

## Reproduce the parent

Rust `760183c1d1448a7cf97b202e41ecc8025315fdd5` passed 531 workspace
tests with four ignored. The assignment
at `755e718` added controls only. Use the current scripts for both
releases. From the branch root, build the parent in scratch with Cargo.
Use Python with PyArrow and a Fortran compiler for the matched operands.

```sh
work=$(mktemp -d)
pkg=docs/work-packages/20261216_mr14_reporting
py=/workdir/wepppy/.venv/bin/python
mkdir "$work/source"
git archive 755e718 | tar -x -C "$work/source"
(cd "$work/source" && cargo build --release --locked)
cp "$work/source/target/release/wepp-forest-rs" "$work/before"

check_reports() (
    set -eu
    cargo build --release --locked -p wepp-forest-input-contract
    rustc --edition=2024 -L dependency=target/release/deps \
        --extern wepp_forest_input_contract=target/release/libwepp_forest_input_contract.rlib \
        "$pkg/read_pass.rs" -o "$work/read-pass"
    "$py" -B "$pkg/replay.py" "$1" --binary "$2"
    for run in stop full; do
        "$work/read-pass" "$1/$run/output/H1.hbp" "$1/$run/bins.csv" > "$1/$run/records.csv"
    done
    "$py" -B "$pkg/audit.py" "$1"
)
check_reports "$work/parent" "$work/before"
```

The [replay](replay.py) extends [Grand Lake](../20261216_mr10_mr12_channel/grand_lake.py)
with synthetic dry weather in 2020–22. Keep the archived P1 inputs,
one hourly OFE (92,690.36 m²), channel element 2 and 600 s MC4 routing.
The day 1 pulse delivers 3.6 mm on each date. A 2 mm shower follows
at 00:45 on day 2. The February 28, 2020 storm delivers 40 mm on
each side of midnight. The 80 mm storm starting at 23:30 on December 31, 2020 lasts
30 minutes. On December 31, 2021 the same depth lasts an hour. Stop at
the end of 2021 and independently run through 2022 from initialization.
These are prefix comparisons. Persisted restart remains unsupported.

## Parent observations

The direct and batch HBP files matched within each run. The [slot reader](read_pass.rs)
uses the Rust contract before [calendar filtering](../../../src/pass_boundary.rs).
The [audit](audit.py) found 732 and 1,098 raw slots, 731 and 1,096 real
dates. It retained 2020/366, skipped empty common-year slots and matched
the stopped CSV and dated Parquet prefixes. It excludes LOSS aggregates.
Changing channel samples from daily peaks to all endpoints preserved
`chanwb` and `ebe_pw0` exactly.

| Calendar date | Rain received (mm) | Channel peak (m³/s) | Time from day opening (s) |
| --- | ---: | ---: | ---: |
| 2020/366 | 80 | 2.866357803 | 86400 |
| 2021/001 | 0 | 2.866357803 | 0 |
| 2021/365 | 40 | 0.278335184 | 86400 |
| 2022/001 | 40 | 1.336827517 | 1800 |

On 2021/365 the [hourly hillslope peak](../../../src/continuous/hbp.rs)
is 368.443023682 m³ / 3,600 s = 0.102345284 m³/s. The largest 600 s
volume is 296.882447225 m³. The routed discharge above is a sampled
endpoint. Each quantity has its own clock and location.

At the cutoff, `stop/daily.csv.log` records 40 mm pending rain,
10.240178985 mm mobile water and 2,735.218286549 kg mobile sediment.
The [physical Parquet](../../../src/continuous/parquet.rs) detachment
is 3,159.783851506 kg that day. [Completed HBP](../../../src/continuous/erosion/timed.rs)
detachment is 424.565564957 kg, comprising 0.012748818 kg deposition
and 424.552816139 kg export. Physical minus completed detachment for
2020, 2021 and 2022 is respectively +6,703.061121067,
−3,967.842834520 and −2,735.218286549 kg. The cumulative difference
matches the mobile hillslope stock through 2021 and clears in 2022.
Channel suspension is a separate 303.195179244 kg in
`stop/peak/sediment_budget.csv`. Keep the two inventories separate.

## Acceptance checks

1. **Dates and totals.** Join by hill, OFE or reach, calendar year and
   Julian day. Follow [interchange conventions](../20261214_direct_parquet/package.md)
   for simulation year, water year, sparse ELEMENT and runoff-only EBE.
   Map CSV daily, element, outlet and boundary rows to H.wat, H.element,
   H.ebe, H.pass and H.loss. Check inlet, channel series, water balance,
   watershed EBE and annual and all-years LOSS against independent sums
   of dated volumes and masses. Recompute normalized yields, class
   fractions and means with their actual denominators. Check dates with
   a dry recession and no new rain. Retain the real leap day and prove
   padding never advances a clock, consumes a stock or enters a mean.
2. **Peak and duration.** Reconstruct hourly volumes and five classes
   from the 144 HBP intervals. Check the hourly maximum and equivalent
   duration, local depth rates and area conversions. Reconstruct channel
   peaks from the preceding closing ordinate and positive-time samples.
   Preserve [WSHCHR tie order](../../../src/channel.rs) for zero flow,
   opening-only maxima and equal maxima. Add a tied positive peak through
   the writer. Check just before, at and after midnight. Integrate the
   shared endpoint with half weight on each side. Compare against
   `sediment_steps.csv` interval means and `chanwb` outflow.
3. **Mineral inventories.** For each class reconcile opening mobile and
   in-transit mass plus physical detachment with deposition, boundary
   export and closing mass. Check the [paired pass convention](../20261216_mr09_sediment/package.md#output-compatibility)
   against completed fates, including dry days. Preserve distinct physical
   dates in Parquet. Track channel bed, remobilization and suspension by
   source through the next receiving interval. Verify the first and last
   deliveries independently of full-period totals.
4. **Terminal visibility.** Inventory pending precipitation and irrigation,
   snow, ponded and mobile water, runon, channel storage, mineral stocks
   and chemical loads where active. Inspect stderr and published outputs
   with and without optional diagnostics. Identify the report, units and
   owner of each stock. Expose missing terminal amounts without draining
   the model. Demonstrate unchanged prefix, next opening and exactly one
   later delivery on both a single OFE and a connected history.
5. **Connected chemistry.** Repeat [MR-13](../20261216_mr13_operations/package.md#verified-arrivals)
   below. P11 OFE 2 ends 2000/366 with 0.000218436116 kg dissolved
   pesticide and 5.807653 × 10⁻¹⁰ kg attached on the incoming link.
   January 1 accepts 0.000219524328 kg dissolved including new departures.
   Reconcile each species in kg. Convert local kg/ha by OFE area and
   count suspended and routed dissolved stores inside local closing
   inventory. Pending link kg sit outside it.

## Verification commands

Search [pinned openWEPP](https://github.com/rogerlew/openWEPP/tree/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2)
before translating. Compare common inputs with WSHCHR, WSHPAS and SEDOUT
in [pinned Forest](https://github.com/wepp-in-the-woods/wepp-forest/tree/b96bfced25b7388e930100693f5549df93375a99/src)
in scratch. Keep native Forest unchanged. For each discrepancy save the
first input, interval, opening stocks, both values and units. Bound
roundoff by arithmetic and output precision, including the 10⁻⁹ HBP
scalar quantum. Record the largest daily difference and period totals.

```sh
cargo test --workspace --locked
cargo build --release --locked
after="$PWD/target/release/wepp-forest-rs"
check_reports "$work/revised" "$after"
"$py" -B "$pkg/reconcile.py" "$work/revised"
"$py" -B "$pkg/native.py" "$work/revised" /workdir/wepp-forest
p13=docs/work-packages/20261216_mr13_operations
"$py" -B "$p13/replay.py" "$work/wq" --verify --forest /workdir/wepp-forest
"$py" -B "$p13/controls.py" "$work/wq" "$work/extra"
"$py" -B "$pkg/connected.py" "$work/extra" "$work/connected" "$work/before"
"$py" -B docs/work-packages/20261216_mr02_winter/replay.py "$work/winter" --verify
"$py" -B docs/work-packages/20261216_mr03_mr04_irrigation/replay.py "$work/irr"
python3 -B docs/work-packages/20261216_mr10_mr12_channel/grand_lake.py "$work/channel" --check-onset
bash docs/work-packages/20261216_midnight_rollover/compare-ownership.sh \
    "$work/before" "$after" "$work/histories"
```

## Verified reports

Rust `04d6c10d6f75a32b7be58bd4661410801a961ffb` against
`755e718b20113347d958d97068c80d2b4e1133f3`. The changes affect reports
only. The [user guide](../../user-guide.md#reading-a-storm-across-midnight)
lists the units, stock owners and fallback reports.

### Internal deposition

P11, 2000/180, starts with empty mobile and incoming mineral stores.
The 72 mm pulse starts at 23:00. OFE 1 discharges 0.037669605 m³.
OFE 2 accepts 0.000005998 m³ starting at 86,322.599 s. The balance
arrives on day 181. No surface runoff exits OFE 3. The parent used this
last condition to suppress both gross fields in [H.pass](../../../src/continuous/parquet.rs).
The new timed path retains the hourly sums even on SUBEVENT and NO EVENT dates.

| Date | Parent detachment / deposition (kg) | Revised detachment / deposition (kg) | Closing mobile plus incoming (kg) |
| --- | --- | --- | --- |
| 2000/180 | 0 / 0 | 0.000223279236 / 0.000217234404 | 0.0000060448315 |
| 2000/181 | 0 / 0 | 0 / 0.0000060448315 | 0 |

Day 180 has both largest changes. Over 1,096 days each field changes
from zero to 0.000223279236 kg. Reconstructing each class separately
from arrivals, interrill and rill detachment, deposition, export and
closing mass gives those same values. EBE includes day 180 because an
upstream OFE ran off. Its runoff-only convention omits day 181.
The [two-OFE regression](../../../tests/timed_rain.rs) failed on the parent
at 2020/59 with 0 instead of 0.586496742 kg detached. It also checks dry
settlement and the five final soil additions after the wave drains.

The binary event contract is unchanged. With no surface delivery, WSHPAS
and Rust have no mineral payload. Binary-based watershed LOSS therefore
omits these internal fates. Do not infer suspension from the difference
between physical and recognized detachment alone on such a history.
Use physical detachment minus deposition and export, plus opening mass.
Both P11 HBP files and all other hillslope tables match their parents.

### Dates, peaks and totals

[Reconstruction](reconcile.py) checks all four CSV views, the dated
Parquet keys and sparse schedules, and 144 interval volumes and five
class masses per event against both hourly arrays, pass concentrations,
class fractions, export and peak. The [prefix audit](audit.py) retains
2020/366 and skips exactly one and two empty slots in the two histories.
All 731 real dates match the longer run. Event clocks advance only by
real days. The last 40 mm still due at the 2021 cutoff fall in hour 1
of 2022. The 10.240179 mm mobile depth is the next opening depth.
Net rain plus opening water closes against soil entry, outflow and final
surface water. Total precipitation is 209.2 and 249.2 mm respectively.

The four peaks in the parent table stand. At 2021/365 the 3,600 s
equivalent duration and 3.974987 mm/h hill peak follow from the hourly
volume and 92,690.36 m². Channel integration uses the preceding closing
sample and 144 positive-time samples. The last 2020 and first 2021
intervals average 2.113508880 and 2.470241547 m³/s. The 2.866357803 m³/s
ordinate contributes 300 s to each. On 2021/003 the maximum
0.0000338521204 m³/s repeats from 64,800 s and the writer selects
64,800 s. A synthetic tie including the opening selects 600 s. Zero
flow and an opening-only maximum select 0 s.

| Calendar year | Hill surface m³ | Integrated reach m³ | Outlet kg | Delivery ratio |
| --- | ---: | ---: | ---: | ---: |
| 2020 | 5,945.390320 | 7,818.481369 | 7,753.646922 | 0.325618 |
| 2021 | 1,790.852081 | 2,645.910664 | 5,608.256362 | 0.490318 |
| 2022 | 2,751.131836 | 3,758.370763 | 5,913.175274 | 0.358440 |
| Period | 10,487.374237 | 14,222.762796 | 19,275.078558 | 0.372486 |

Annual and mean LOSS use two or three complete calendar years including
dry days. Hill totals use serialized deliveries. The outlet area is
9.331615625 ha including the channel plane. Watershed precipitation
uses its dry climate, which has no hill-only TOML pulses. Mean outlet yield is
6.425026186 tonnes/yr, or 0.688522379 tonnes/ha/yr after dividing by
the contributing area. Class shares use each
outlet's own delivered mass. The period ratio uses completed hill
detachment plus fresh channel erosion, 0.258617853 kg of the latter.
The largest daily physical versus recognized difference is −6,703.061121 kg
on dry 2021/001. Period detachment totals are 51,746.846036051 and
51,746.846036052 kg. The difference is within half a 10⁻⁹ kg quantum
per serialized event. Export is 45,094.963506 kg and the remaining
6,651.882530 kg is cumulative hillslope deposition. Parent stderr lost
that class breakdown after recession. It now reports `bed_kg` alone.

### Reach and terminal checks

Every interval mean matched the endpoint pair. Summing the resulting
daily volumes after REAL conversion gives 14,222.762902 m³, exactly
the daily EBE and chanwb sum. Using unrounded step storage and endpoint
integration with reported inflow and loss gives a largest daily residual
of +0.000040233 m³ on 2021/001 and +0.000049026 m³ over the run.
Using the model's REAL balance gives −0.000119450 m³ on 2022/001
and −0.000135412 m³ over the run. The [audit](reconcile.py) budgets
eight REAL roundings on the sum of absolute water operands, including
a subnormal allowance. CSV REAL values round-trip at binary32 precision.
Local CSV QOFE and the cumulative WAT alias can differ by an ulp on
one OFE and have different area bases on multiple OFEs.

The first export is 0.538226718 kg ending at 85,800 s on 2020/059.
The last interval in 2021 exports 37.320527407 kg. Its closing water
239.574986540 m³, loose bed 17,047.450465784 kg and suspension
303.195179244 kg open the next interval. The first 600 s of 2022
export 416.118633192 kg with new supply. Five independent class balances
for each origin debit release from bed and credit it to transport.
Remobilization totals 51.038846 kg. The last positive sediment entry
is a numerical tail of 1.45 × 10⁻²⁴⁷ kg ending at 5,400 s on 2022/024.
At the final cutoff the reach has 25,820.143566 kg on the bed,
1.05 × 10⁻²⁸⁵ kg in suspension and 5.49 × 10⁻⁴³ m³. No cutoff or
artificial drain was applied.

Without optional CSVs the parent emitted no reach mineral stocks.
[Terminal reporting](../../../src/channel_storage.rs) now reproduces
every closing class by origin from storage alone. All standard tables
match with diagnostics on or off. Keeping the same hill pass and making
the final channel day −5 °C with 3 mm snow showed an empty parent text
log and 3.000000492 mm SWE in Parquet. Text mode now reports
0.0030000005 m SWE and 239.731600141 m³ storage alongside the rounded
239.73 m³ in chanwb. The winter regression also verifies 13 mm hill
SWE and 3 mm still pending per OFE in outlet mode.

P2 controls exercised pending sprinkler doses and furrow water and
mineral tails. To repeat the terminal check, move day 150 to 365 in
the fixed schedules of `sprinkler-long` and `furrow-late` from the
irrigation replay. Retain the first 365 dates and replace the remaining
daily fields with `0 0 0 0 18 8 180 2 170 4`. The 20 mm sprinkler
request delivers 8.64 mm and retains 11.36 mm. Furrow runoff delivers
9.233855 mm and retains 3.041514 mm of 12.275370 mm, with 49,604.668 kg
suspended. This accounting check does not resolve the
[furrow yield sensitivity](../../backlog/20261216-furrow-sediment-validation.md).

### Connected stocks

[Connected audit](connected.py) repeats P11 from initialization with
MR-13 fixtures at Forest `4c46152ccd91a7de8a55fc417b9dbc20814c527e`.
The 366-day water and chemical prefixes match. At 2000/366 OFE 2
holds 17.866250 mm in depressions and 1.325125 mm moving. Its incoming
link holds 0.003379266 m³ direct and 3.177501694 m³ return. Hour 1
accepts those plus 0.028564120 m³ from OFE 1. Five mineral classes
close on both links. Physical detachment and deposition over this
1,096-day calendar control are unchanged at 0.249700979 and
0.246284807 kg.

| Species at OFE 2 | Pending dissolved / attached kg | January 1 accepted dissolved / attached kg |
| --- | ---: | ---: |
| 1 | 8.739005e−7 / 4.039653e−8 | 8.849019e−7 / 5.730401e−7 |
| 2 | 1.806631e−5 / 2.689259e−7 | 1.822847e−5 / 3.814816e−6 |
| 3 | 2.184361e−4 / 5.807653e−10 | 2.195243e−4 / 8.238376e−9 |

All six amounts on the OFE 2 link clear after including new departures. Reconstructing
local closing pools including suspension and dissolved storage, weighting
by 0.024336, 0.012168 and 0.012168 ha and adding external link kg once
gives a maximum local discrepancy of 1.861 × 10⁻¹³ kg/ha. Full-history
slope residuals by species are +3.86 × 10⁻¹⁶, +1.20 × 10⁻¹⁴ and
+8.72 × 10⁻¹⁷ kg.

### Compatibility and limits

The pinned openWEPP search found the hourly watershed kernel and tests
at `ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2`. No routine was ported.
[Matched operands](native.py) compile reporting blocks extracted in
scratch from Forest `b96bfced25b7388e930100693f5549df93375a99`.
WSHCHR matches all 1,096 daily peak times, peak rates and REAL volumes.
WSHPAS event kinds and peak conversions agree on these Grand Lake
inputs. The P11 zero-outlet control is a SUBEVENT. SEDOUT peak depth
rates agree within F7.3 rounding plus REAL arithmetic. This comparison
checks report arithmetic on common inputs. Forest has no equivalent
of the timed TOML history. No native files were changed.

Cargo formatting and locked workspace tests passed, 534 passed and four
external agricultural and tile fixtures ignored. After rebuilding
release, all 90 Parquet, 35 CSV, four HBP and two text data files in the
calendar controls matched the parent byte for byte. The five
[ownership histories](../20261216_midnight_rollover/compare-ownership.sh)
matched in all 25 comparisons over 25,567 OFE-days. MR-13 replays,
winter phase, irrigation, both Grand Lake onset cases and both routing
settings passed. The midnight case exported zero through 23:30 and
5,490.365247 kg over the year. Keep the [MR-15–18 protections](../../requirements/midnight-rollover.md#protect-existing-corrections).
Ponds remain library-only. Persisted restart, watershed chemistry,
native tile parity and field calibration remain outside this verification.
The wepppyo3 reader requirement is met. The [final baseline review](../20261216_midnight_acceptance/package.md#earlier-gates-and-reporting) repeated the parent failure and terminal checks.
