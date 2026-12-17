# MR-05 and MR-06 · Hillslope pass admission

**Verified through the reach inlet · 16 December 2026** · [Campaign](../20261216_midnight_rollover/package.md) · [Requirements](../../requirements/midnight-rollover.md#first-corrections) · [Board](../../../ROADMAP.md)

**Handoff** — Preserve the [inlet controls](#verified-delivery) at Rust
`24c7bf2`. The [verified channel replay](../20261216_mr10_mr12_channel/package.md#verified-channel-routing)
resolves the Grand Lake residual and supersedes the default 2.1 writer.
The [independent tile discrepancy](#tile-histories) remains open. Native Forest is unchanged.
The parent evidence and assignment below describe the starting point.

## Reproduce the parent

Rust `ca71bb1b785bf764b2f9aaa64400ecf22f463d22` passed 511 workspace
tests with three ignored. The scaffold `0821257` adds only documentation.
From the repository root build its archived sources in scratch. Keep
the shell variables for verification.

```sh
pkg=docs/work-packages/20261216_mr05_mr06_pass
work=$(mktemp -d)
parent=0821257339e4a107327c2de5f76653f57d917aae
mkdir "$work/src"
git archive "$parent" | tar -x -C "$work/src"
(cd "$work/src" && cargo build --release --locked)
cp "$work/src/target/release/wepp-forest-rs" "$work/before"
bash "$pkg/native.sh"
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
# Use a Python environment with PyArrow for the remaining layout checks.
python3 -B "$pkg/compatibility.py" "$work"
# Run separately. This returns nonzero on the known native parity failure.
bash "$pkg/tile.sh" "$work"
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

## Verified delivery

At Rust `24c7bf2fc1274fdec4d31cc11fe98f1ccc0a7dbd` against
`0821257339e4a107327c2de5f76653f57d917aae`, formatting, the focused
library and binary checks and the locked workspace passed (516 passed,
four fixture-dependent checks ignored). The tile checks below ran
separately. The release build recovered all 23 missing quantities.
The two new controls failed before correction at the first split date
and Grand Lake day 1 respectively. The old road count of 255 failed
after correction. The seven additional events agree with the terminal
OFE and the [Parquet regression](../../../tests/parquet.rs) checks 262
paired events and all 5,844 date classifications.

[Native control](native.sh) compiles the admission statements from
Forest `b96bfced25b7388e930100693f5549df93375a99` in scratch. With
identical REAL inputs WSHPAS selected EVENT at 1.5 mm and NO EVENT at
0.75 mm. The 0.006 m³ lateral pulse selected NO EVENT alone, SUBEVENT
with tile and EVENT with 1.5 mm runoff. No physical sink or later
repayment was identified. Rust departs from these reporting rules.
The pinned openWEPP contract and parser above supply the payload layouts.

- [Terminal delivery](../../../src/continuous/mod.rs) uses outlet volume
  per metre times terminal width. The effective or contour depth remains
  a descriptive field. Lateral volume and accumulated OFE tile volumes
  enter independently. Baseflow alone leaves the record at NO EVENT.
  Boundary CSV and H.pass use the unquantized flux. No legacy threshold
  remains in these three outputs. Other reports and erosion generation
  retain their existing rules.
- [Split controls](../../../src/continuous/hbp.rs) cover dry, base-only,
  tile-only and combined days, asymmetric companions and the adjacent
  binary32 values at both old thresholds. The [inlet](../../../src/pass_store.rs)
  receives 0.75 m³ and 1.5 kg in each of two hours whether within one day
  or in slots 24 and 1. Each class delivers 0.3 kg per hour, 0.6 kg over
  both. Two 0.006 m³ lateral deliveries equal 0.012 m³. With 0.003 m³
  baseflow the daily slow sum is 0.009 m³ or 0.011 m³ with 0.002 m³ tile.
  The decoder converts lateral and tile separately to binary32 before
  adding them. The CSV reader reports their combined volume.
- [Timed controls](../../../tests/timed_rain.rs) use a 25 mm pulse on
  day 59 from 23:30 to midnight in an otherwise dry year on Grand Lake
  P1. Slot 24 exports 9.329258 m³ and 0.176040 kg. Day 60 slot 1 exports
  3.908636 m³ and 0.202334 kg with no new rainfall. All other slots
  have zero export. Connected controls recover terminal loads using
  10 m and 4 m receiving widths. The Cedar partial-length control gives
  196.22722 m³ using either contributing or whole-plane depth with the
  corresponding area. Leap-year day 366, January 1 and final day 365
  retain their own fluxes and outstanding stocks. Common-year slot 366
  copies closing state with zero fluxes. The network skips that slot.

### Precision and physical checks

PS02 rounds SI volumes to 10⁻⁹ m³ and gross masses to 10⁻⁹ kg. The
writer classifies the stored fields. Below half a volume increment it
reports omitted volume by component and any associated five-class kg on
stderr per hill. It carries nothing into a later slot. Tests bracket the
half-increment in binary64 and at the nearest binary32 inputs. If rounding
changes inlet REAL volume, the writer rescales the water bins, peak and
source components together and computes concentrations on stored volume.
The receiving date, hourly mass, duration and class masses are preserved.
Paired duration is volume divided by the maximum hourly rate. A dry tail
can use discharge duration for concentration time. SRC3 retains separate
return weights and storm time. Parser and paired mass checks are unchanged.

Independent [area and width checks](replay.py) use eight binary32
epsilons for products and CSV conversions plus the half-increment,
propagated through concentration for kg. All [source-to-reader comparisons](readback.csv)
pass, including the three original histories. The table gives source and reader full totals
and the largest absolute daily difference after correction.

| Quantity | Source | Reader | Largest absolute difference and date |
| --- | ---: | ---: | --- |
| McCall surface m³ | 178195.329246 | 178195.320408 | 0.002524 on 5/85 |
| Road surface m³ | 10106.152201 | 10106.151705 | 0.0000445 on 2012/324 |
| Road lateral m³ | 46290.911062 | 46290.908664 | 0.00000558 on 2007/357 |
| Grand Lake surface m³ | 54.608410658 | 54.608409882 | 0.000000776 on 1/1 |
| Grand Lake sediment kg | 0.530169143246 | 0.530169143250 | 3.96 × 10⁻¹² on 1/1 |

### Five histories

The [boundary comparison](histories.csv) gives parent and revised totals,
first changes and extrema from the retained histories. Daily, element
and outlet CSVs matched byte for byte over 25,567 OFE-days. The
decompressed HBP state fields also matched on every slot. The
[original settings](../20261216_mr02_winter/package.md#verified-winter-arrivals)
include daily two-OFE SI and hourly P2 rotation and sprinkler controls.
The [additional readbacks](compatibility.py) check their complete calendars
and the contour controls against independent OFE quantities.

| History | Newly delivered quantities | First receiving date and slot | Full increase at boundary |
| --- | --- | --- | ---: |
| McCall P25 | 6 surface dates | 5/97 slot 16 | 713.781622 m³ |
| Road P1 | 7 surface dates, including 2008/366 | 2002/26 slot 7 | 5.406779 m³ |
| Road P1 | 8 lateral dates | 2006/153, daily | 0.03851846 m³ |
| SI P1 | No change, including binary pass | — | 0 |
| Rotation P2 | 11 surface dates | 1/19 slot 23 | 548.168013 m³ |
| Rotation P2 | 2 sediment dates | 6/43 slot 1 | 4.243081 kg |
| Both sprinkler schedules P2 | 1 surface date | 1/347 slot 11 | 111.605930 m³ |

Other changed records were common-year padding with previously repeated
groundwater fluxes (8 McCall, 12 road, 2 rotation, 1 sprinkler).
All formerly admitted surface records matched. The rotation's first
baseflow below storage precision was 4.946221 × 10⁻¹⁰ m³ on 3/183.
The 1,644 omitted values total 1.2365554 × 10⁻⁸ m³. No surface,
lateral, tile or class amount was omitted in these histories.

The archived contour-dated P2 (hourly 7778, PMET and groundwater)
produces no runoff during active days 60–180. Extending only the active
dates to 1–365 exercises the same storms on graded rows. First and
largest restored volume is 70.731125 m³ on 1/19. The boundary rises
from 4041.95244 to 4212.85073 m³. Day 314 delivers 40.483154 m³ and
the year's 1.492668 kg, formerly zero. The reader recovers 4212.850740 m³
against 4212.850881 m³ from OFE area. The largest difference is
0.000087 m³ on day 8.

### Tile histories

[Reproduction](tile.sh) uses the pinned Forest tree with the optional
binary host and WEPP-WQ `f2a99bf7906db066763f27a8f0bbb65ce84750c3`.
It retains all schedules after the first native comparison failure and
returns a failing status for unresolved parity. The [independent importer
test](../../../tests/tile_pass.rs) passes on both Rust revisions. The
three-OFE P11 control from the WQ fixtures at Forest `4c46152c` over 2000–2002 supplies 365.642443, 509.357943
and 456.151048 m³ from the respective OFEs. Their daily sum enters
once. Daily output also matched between Rust builds for the disabled
and spray controls.

Native parity remains open. For the 2014–2018 Hoytville P2 fixture
(2006.2 soil, KSFLAG 1, 98.4 management, 90,000 m², hourly UI marker
only in hourly mode), ordinary `tools/replay_tile.py` fails the existing
0.00501 mm comparison. The first daily difference is already present
in water balance on 2014/78, Forest 0 versus Rust 0.038173202 mm.
The separate 0.0001 m³ HBP gate fails identically on both Rust builds.
The native and Rust volumes below use that fixture and those revisions.
Keep the [earlier study](../20261213_hourly_tile/package.md) separate.

| Mode | First difference, Forest → Rust m³ | Largest, Forest → Rust m³ | Full totals, Forest → Rust m³ |
| --- | --- | --- | --- |
| Daily | 2014/78, 0 → 3.435588 | 2017/127, 0 → 142.245163 | 35762.771241 → 34513.570105 |
| Hourly | 2014/166, 0 → 5.780636 | 2017/194, 0 → 232.902283 | 227.116304 → 23491.497051 |
| Rotation | 2014/78, 0 → 3.435588 | 2018/184, 74.765831 → 142.245163 | 21952.506290 → 21040.485727 |

### Routing and compatibility

The 30 mm Grand Lake control reaches element 2 in slot 1 with
54.608410 m³, 135.596191 m³ daily lateral flow and zero baseflow.
Paired HBP 2.1 and Forest-source 2.1 each deliver 0.530169 kg.
The first three class shares are 0.14896052, 0.52120962 and 0.32982986.
The last two are zero. The daily 2.0 solve produces the same surface
volume, zero lateral and 0.978013 kg. Each matches its own OFE result.
Direct and batch passes agree byte for byte. With identical revised
passes the two binaries agree on channel water, channel output and
outlet loss tables in all three layouts. SRC3 uses `--forest-sources`.
Only paired hourly runs enable interval sediment reports.

With the original paired pass, hill input and outlet sediment are zero.
With the revised pass, 0.500053 kg exits and 0.030116 kg deposits.
Day 1 water residual changes from +0.000047 to −4.550673 m³ and the
annual residual from −0.516363 to −5.067112 m³. Both executables
produce identical interval, bed and budget CSVs on the same pass.
The separate MR-19 80 mm midnight replay still matches dated observations
and parent routing on the same pass. The early day 59 outlet at 23:20
and −20.716832 m³ annual residual remain.

MR-10–14 must address downstream timing and balances. HBP carries one
mixture per date and paired hourly total kg. Legacy daily and SRC3
routing infer timing, and downstream `distribute_storm` still skips
storm volumes at or below 10⁻⁶ m³. Detachment dating, routing, native
Forest and the physical tile calculation were left unchanged.
