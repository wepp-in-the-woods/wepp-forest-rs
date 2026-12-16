# MR-14 · Report dates, peaks and final stocks

**Ready · 16 December 2026** · [Campaign](../20261216_midnight_rollover/package.md) · [Requirements](../../requirements/midnight-rollover.md#follow-the-same-event-through-the-calculation) · [MR-13 handoff](../20261216_mr13_operations/package.md#verified-arrivals)

**Next action** — Trace the 2021 year-end storm from hourly delivery to
the event and annual summaries. Reconcile every difference with the
report definition and the change in storage. Add permanent regressions,
correct demonstrated Rust defects and document where a user can find the
remaining water and sediment. The [parent checks](#parent-observations)
pass. Start with the [open checks](#acceptance-still-required).

## Reproduce the parent

Rust `760183c1d1448a7cf97b202e41ecc8025315fdd5` passed 531 workspace
tests with four ignored. From the branch root, save the release before
editing. Use a new scratch directory and a Python environment with PyArrow.

```sh
work=$(mktemp -d)
pkg=docs/work-packages/20261216_mr14_reporting
py=/workdir/wepppy/.venv/bin/python
git rev-parse HEAD > "$work/parent-revision"
cargo build --release --locked
cp target/release/wepp-forest-rs "$work/before"

check_reports() (
    set -eu
    cargo build --release --locked -p wepp-forest-input-contract
    rustc --edition=2024 -L dependency=target/release/deps \
        --extern wepp_forest_input_contract=target/release/libwepp_forest_input_contract.rlib \
        "$pkg/read_pass.rs" -o "$work/read-pass"
    "$py" -B "$pkg/replay.py" "$1" --binary "$2"
    for run in stop full; do
        "$work/read-pass" "$1/$run/output/H1.hbp" > "$1/$run/records.csv"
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

## Acceptance still required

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

## Verification and handoff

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
p13=docs/work-packages/20261216_mr13_operations
"$py" -B "$p13/replay.py" "$work/wq" --verify --forest /workdir/wepp-forest
"$py" -B "$p13/controls.py" "$work/wq" "$work/extra"
python3 -B docs/work-packages/20261216_mr10_mr12_channel/grand_lake.py "$work/channel" --check-onset
bash docs/work-packages/20261216_midnight_rollover/compare-ownership.sh \
    "$work/before" "$after" "$work/histories"
```

The history script retains differing files when given a scratch directory.
Inspect every difference in all five histories (25,567 OFE-days) and protect [MR-15–18](../../requirements/midnight-rollover.md#protect-existing-corrections).
Record parent and revised commits, classifications, regression results
and remaining limitations here. Update user documentation, requirements,
index, campaign and [board](../../../ROADMAP.md). Commit and push to
`midnight-rollover` and verify the remote. The [wepppyo3 HBP 2.2 update](../20261216_midnight_rollover/package.md#wepppyo3-before-campaign-closure)
remains mandatory before merge. Leave release qualification for later.
