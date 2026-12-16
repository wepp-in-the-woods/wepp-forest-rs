# MR-05 and MR-06 · Hillslope pass admission

**Ready · 16 December 2026** · [Campaign](../20261216_midnight_rollover/package.md) · [Requirements](../../requirements/midnight-rollover.md#first-corrections) · [Board](../../../ROADMAP.md)

**Next action** — Turn the [split pulses](#split-pulses) into failing
writer-to-inlet regressions. Separate legacy reporting thresholds from
physical delivery in Rust. Verify paired hourly HBP 2.1 first and record
the compatibility decision for daily 2.0 and Forest source components.
Stop at the reach inlet. Keep channel routing, sediment disposition dates
and the Grand Lake residual under MR-10–14. Leave native Forest unchanged.

## Reproduce the parent

Rust `ca71bb1b785bf764b2f9aaa64400ecf22f463d22` passed 511 workspace
tests with three ignored. From the clean scaffold on `midnight-rollover`,
save the parent release and keep the shell variables for verification.

```sh
pkg=docs/work-packages/20261216_mr05_mr06_pass
work=$(mktemp -d)
git rev-parse HEAD > "$work/parent-revision"
cargo build --release --locked
cp target/release/wepp-forest-rs "$work/before"
bash "$pkg/parent.sh" > "$work/pulses.csv"
cat "$work/pulses.csv"
python3 "$pkg/replay.py" "$work/parent" --binary "$work/before"
```

### Split pulses

The [pinned probe](parent.sh) supplies terminal fluxes in a scratch
archive of the parent. It uses a 100 m by 10 m plane, 2 kg/m³ with
equal mass in five classes, and independent 0.003 m³ daily baseflow.
It exercises the production admission branches, hourly HBP writer,
parser and [HillDay decoder](../../../src/pass_day.rs). It substitutes
the outlet hydrograph and sediment inputs to isolate admission. Use
the executable controls below for actual runoff and erosion.

| Days | Supplied at the final OFE | Parent readback | Required readback |
| --- | --- | --- | --- |
| 1 | 1.5 mm in slot 24 | 1.5 m³, 3 kg | Same, 0.6 kg per class |
| 2–3 | 0.75 mm in slot 24 then 0.75 mm in slot 1 | Both zero | Each date 0.75 m³, 1.5 kg, 0.3 kg per class |
| 4 | 0.012 m³ lateral | 0.012 m³ | Same |
| 5–6 | 0.006 m³ lateral per date | Both zero | 0.006 m³ per date |
| 7–8 | Same plus 0.002 m³ tile per date | Both components pass | 0.011 m³ slow flow per date including baseflow |
| 9–10 | Same lateral with 1.5 mm surface and no tile | Both components pass | 0.009 m³ slow flow per date including baseflow |
| 11–13 | Adjacent binary32 depths below, at and above 1 mm | Only the first is lost | All three pass |
| 14–16 | Adjacent binary32 lateral volumes below, at and above 0.01 m³ | Only the last passes | All three pass |
| 17 | Baseflow alone | 0.003 m³ | Same, no surface event |

The probe always measures the parent. Repeat the split with the same
two hourly portions inside one date, then move only the reporting cut.
Compare the incoming hourly water and total kg, daily class masses and
period integrals. Preserve the first receiving slot. The one-slot control
checks totals only. HBP stores one class mixture per date.

### Executable histories

The [replay](replay.py) retains daily and boundary CSVs, the binary pass,
reader output and logs. All three decks use hourly balance and no tile.
The example structure maps hill 1 to element 2 for readback. Reindex P25
only for that mapping. Match the terminal OFE by calendar year and Julian
day. Convert `qofe_mm` and lateral depth over its own area to m³, and
`sed_leave_kg_m` over its width to kg. The boundary CSV shares the
writer gate, so use the daily OFE as the independent source. Baseflow
can only be compared from the boundary onward in this script.

| History and quantity | Missing dates | First date and amount | Largest date and amount | Full source → read |
| --- | ---: | --- | --- | --- |
| McCall P25 surface, m³ | 6 | 5/97 · 96.368881 | 9/107 · 214.885049 | 178195.329246 → 177481.538788 |
| McMinnville P1 surface, m³ | 7 | 2002/26 · 0.680516 | 2009/7 · 1.265077 | 10106.152201 → 10100.744926 |
| McMinnville P1 lateral, m³ | 8 | 2006/153 · 0.000020108 | 2008/158 · 0.008186487 | 46290.911062 → 46290.870146 |
| Grand Lake P1 surface, m³ | 1 | 1/1 · 54.608411 | Same | 54.608411 → 0 |
| Grand Lake P1 sediment, kg | 1 | 1/1 · 0.530169 | Same | 0.530169 → 0 |

All 23 differences have zero at both boundary and reader. Full-period
differences also include geometry and output rounding. McCall and road
use the [archived configurations](../20261216_mr02_winter/package.md#verified-winter-arrivals)
with soil 9002, KSFLAG 0, PMET, groundwater and original snow settings.
Retain the [earlier P25 results](../20261216_midnight_rollover/package.md#mccall-p25-pass-readback)
on their own revision. For [Grand Lake](../../../examples/run-files/p1.run.toml)
change only day 1 precipitation from 80 to 30 mm. Keep soil 9003,
KSFLAG 0, management 98.4, PMET and no groundwater. The year starts
with 0.58914876 mm runoff and 0.0014236550570518737 kg/m export.

## Implementation and acceptance

1. Check the pinned [openWEPP HBP contract](https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/docs/specifications/science-contracts/contracts/SC-INFILE-HBP-001.md)
   and parser before translating. Compare matched inputs with Forest
   [WSHPAS surface](https://github.com/wepp-in-the-woods/wepp-forest/blob/b96bfced25b7388e930100693f5549df93375a99/src/wshpas.for#L170)
   and [lateral](https://github.com/wepp-in-the-woods/wepp-forest/blob/b96bfced25b7388e930100693f5549df93375a99/src/wshpas.for#L260-L264)
   branches in scratch. Their physical rationale is unknown. Document
   departures with the independent area and mass checks.
2. Trace the [outlet decision](../../../src/continuous/mod.rs#L2376-L2467)
   through [record kind and serialization](../../../src/continuous/hbp.rs),
   [Parquet](../../../src/continuous/parquet.rs), [readback](../../../src/pass_boundary.rs)
   and [PassStore::inflow](../../../src/pass_store.rs) into one reach.
   Keep EVENT, SUBEVENT and NO_EVENT consistent with the delivered fields.
   Verify surface-only, lateral-only, tile-only, combined, baseflow-only
   and dry cases. Check raw tile and lateral fields before their separate
   conversions and sum. The reader CSV combines both as `lateral_m3`.
   Test a companion pulse on just one date and tile contributions from
   multiple OFEs. Use the [tile importer check](../../../tests/tile_pass.rs).
3. Cover contours, partial contributing lengths, unequal widths, return
   flow and small dry-day recession tails. Distinguish effective depth from
   outlet volume. Multiply by width once. Keep all 24 bins, peak, duration
   and routing parameters finite and physically consistent. Preserve the
   [paired mass checks](../20261216_mr09_sediment/package.md#output-compatibility).
   Require zero dry export. Check exact zero and adjacent representable
   values near the HBP rounding boundary. Account explicitly for quantities
   below storage precision. Avoid new hydrologic cutoffs or delayed delivery.
4. Confirm unchanged upstream hydrology, sediment production and event
   stocks. Check leap and common year boundaries, padding and final day.
   Test each supported layout with its matching reader, including
   `--forest-sources`. Document any retained reporting suppression,
   affected consumers and units. Preserve format validation. Separate
   changed pass inputs from routing effects by giving both executables
   the same pass.

## Verification and handoff

```sh
cargo fmt --all -- --check
cargo test --locked --lib hbp
cargo test --locked --bin wepp-forest-rs pass_store
cargo test --workspace --locked
cargo build --release --locked
python3 "$pkg/replay.py" "$work/revised" --verify
bash docs/work-packages/20261216_midnight_rollover/compare-ownership.sh "$work/before" "$PWD/target/release/wepp-forest-rs" "$work/histories"
python3 docs/work-packages/20261216_mr02_winter/histories.py "$work/histories" > "$work/differences.csv"
python3 docs/work-packages/20261216_mr19_event_state/replay.py "$work/before"
```

The parent fails `--verify` on 23 quantities. The script allows binary32
area and CSV conversions plus half a 10⁻⁹ m³ volume increment, propagated
through concentration for kg. Add permanent regressions for the split
pulses and the reach inlet. Retain all five histories across 25,567
OFE-days and explain each changed boundary or pass. Check unexpected
failures against the parent. Record revisions, configuration, first changed
interval, extrema, totals and precision under the [closure rules](../../requirements/midnight-rollover.md#how-to-close-an-item).
Update this package, campaign, register, index and board. Commit and push
the verified work to `midnight-rollover`.
