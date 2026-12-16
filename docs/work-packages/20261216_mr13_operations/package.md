# MR-13 · Operations, chemistry and thaw across midnight

**Ready · 16 December 2026** · [Campaign](../20261216_midnight_rollover/package.md) · [Requirements](../../requirements/midnight-rollover.md#follow-the-same-event-through-the-calculation) · [Verified arrival times](../20261216_mr10_mr12_channel/package.md#verified-channel-routing)

**Next action** — Reproduce the early dissolved transfer from OFE 1 to
OFE 2. Add a failing regression at the receiving interval and follow
each species through dry recovery. Verify management and thaw separately.
Keep report dating under MR-14 and the [wepppyo3 reader](../20261216_midnight_rollover/package.md#wepppyo3-before-campaign-closure)
as a separate campaign requirement. Leave native Forest unchanged.

## Reproduce the parent

Rust `18c95e835304036b92655ffdeabf2f3587c3253a` passed 528 workspace
tests with four ignored. All 19 ordinary water-quality histories and
invalid-input checks passed. From the clean scaffold on `midnight-rollover`,
retain the parent release before editing. Use Python with PyArrow.

```sh
pkg=docs/work-packages/20261216_mr13_operations
work=$(mktemp -d)
py=/workdir/wepppy/.venv/bin/python
forest=/workdir/wepp-forest
git rev-parse HEAD > "$work/parent-revision"
cargo build --release --locked
cp target/release/wepp-forest-rs "$work/before"
"$py" -B "$pkg/replay.py" "$work/parent" --binary "$work/before" --forest "$forest"
```

The [replay](replay.py) stages [water-quality fixtures](../../../tools/replay_wq.py)
from Forest `4c46152ccd91a7de8a55fc417b9dbc20814c527e` in scratch.
It preserves the original weather history, adds timed pulses on otherwise
dry dates and saves input decks, daily CSVs, traces, species ledgers and
HBP 2.2 files. Inspect the ledgers for chemistry. HBP provides the water
and mineral carrier checks. Each output directory must be new.

## Early dissolved delivery

Use the three-OFE P11 control, 2000–02, hourly, slope lengths 7.2, 3.6
and 3.6 m, width 33.8 m, soil 9002, KSFLAG 0, management 98.4, PMET,
groundwater and the staged upstream tracer. Add 72 mm from 23:00 to
midnight on day 180 of leap year 2000. Day 181 is dry. The link opens
empty and clears on day 181. All 9,864 species rows balance locally
within 2.28 × 10⁻¹³ kg/ha.

| OFE 2 receives from OFE 1 | June 28 · day 180 | June 29 · day 181 |
| --- | ---: | ---: |
| Accepted surface water, m³ | 0.000005998290 | 0.037663610400 |
| Dissolved pesticide credited, kg | 2.238692712 × 10⁻⁶ | 0 |
| Maximum at 1 mg/L, kg | 5.998289825 × 10⁻⁹ | 3.766361040 × 10⁻⁵ |

Day 180 implies **373.22 mg/L**. Convert receiver `surface_in` from
kg/ha to kg using 0.012168 ha and `surface_runon_mm` to m³ over
121.68 m². The fixture's [solubility](../../../src/continuous/wq/input.rs)
bounds kg by m³ × mg/L ÷ 1,000. This upper bound is independent of the
mixing rule. It does not determine the exact first-day load. The trace
in `cases/multi/late/daily.csv.log` shows 0.000003093095 m³ direct and
0.037660513638 m³ return water still in transit at midnight.
`recovery.csv.log` shows both clear the next day.

[Routing::route](../../../src/continuous/wq/transport.rs) credits the
upstream daily dissolved export to the next OFE and clears the shared
loads at the outlet. [Timed water](../../../src/continuous/mod.rs) uses
accepted arrivals. [Attached chemistry](../20261216_mr09_sediment/package.md#verified-hourly-transport)
already distinguishes source and suspension. The ordinary audit assumes
same-date equality across each link. Retain that control where applicable.
On a timed link compare opening pending + departures with accepted mass
+ closing pending. Require two-day recovery of the supplied mass here.

## Management and thaw controls

- **Annual P1, 2005–07.** One OFE, hourly, soil 9003, KSFLAG 0, management
  98.4, PMET and groundwater. Add 80 mm in one hour starting at 23:30 on
  day 236 of 2005. Move the three staged February 2007 applications to
  the August 25 grain harvest, then delay only those applications one day.
  Two distinct fertilizer records give 4 kg N/ha and 1 kg P/ha in total.
  One spray gives 1 kg/ha. Grain harvest is 0.02842667 kg/m² once on
  day 237. The two 40 mm portions reproduce the single event's daily,
  harvest and chemistry CSVs byte for byte. Delaying application preserves
  the earlier history. Check actual stock debits and subsequent exports.
- **Rotation P2, seven years.** Hourly 7778, KSFLAG 1, management 98.4,
  PMET and groundwater. Keep the archived control and add 6 mm from
  day 4 at 23:00 to day 5 at 01:00. Each date receives 3 mm. Parquet
  frozen soil water falls from 7.930776 to 6.250619 mm as SWE rises
  from 3 to 6 mm. Day 6 releases 8.600001 mm including 2.6 mm of new
  precipitation. The unmodified history has 0.244559 mm frozen on day 5.
  Verify opening and closing ice, liquid, snow and thaw storage through
  the hourly transition. This control runs without chemistry.

## Implementation and acceptance

1. Follow [persistent event ownership](../../requirements/midnight-rollover.md#ownership-and-lifetime).
   Give each undelivered transfer one owner, source, destination, arrival
   interval and mass in kg per species. Follow actual direct and return
   water. Track lateral and tile pathways separately. Preserve sediment
   source concentrations across deposition, suspension and export.
   Check unequal areas, partial reinfiltration, no receiver water, a new
   shower, a terminal tail and year end. Compare a fixed-grid uninterrupted
   solve with a read-only report inserted at midnight. Require the same
   first receiving interval, final stocks and completion time.
2. Trace [host operations](../../../src/continuous/mod.rs) and
   [chemistry order](../../../src/continuous/wq/mod.rs) before changing
   sequencing. Distinguish dated operations from subdaily arrivals.
   Verify harvest or tillage, crop and residue updates, stress, uptake,
   each scheduled dose, reactions and exchanges occur once at their
   documented times. Include a pulse just before, at and after midnight.
   Check a dry tail against a new dose and a thawing column. Preserve
   [MR-17](../../requirements/midnight-rollover.md#protect-existing-corrections).
3. Rebuild independent balances for water, residue, N, P and each pesticide
   using the [WQ ledger](../20261212_wq/package.md). Include atmospheric
   inputs, transformations, removals, gas, decay, leaching, plant, snow,
   mobile and bound pools and pending loads. Distinguish internal transfers
   from external losses. Check donor limits and solubility on the accepted
   carrier. Reject solutions that discard mass, clamp the reported value
   or charge the receiver before arrival. Preserve ordinary WQ-disabled
   behavior and verify that selecting other outputs leaves state unchanged.
4. Search pinned openWEPP `ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2`
   before translating. Compare matched inputs with Forest
   `b96bfced25b7388e930100693f5549df93375a99` and WEPP-WQ
   `f2a99bf7906db066763f27a8f0bbb65ce84750c3` in scratch. Start from
   the [process inventory](../20261212_wq/package.md#source-and-process-inventory).
   Document differences in temporal resolution and justify departures
   with independent controls. Keep instrumentation in scratch.

## Verification and handoff

```sh
cargo fmt --all -- --check
cargo test --locked --lib wq
cargo test --locked --lib frost
cargo test --workspace --locked
cargo build --release --locked
"$py" -B "$pkg/replay.py" "$work/revised" --verify --forest "$forest"
python3 -B tools/replay_wq.py "$forest" "$work/ordinary" --baseline "$work/before"
python3 -B docs/work-packages/20261216_mr10_mr12_channel/grand_lake.py "$work/routed" --check-onset
bash docs/work-packages/20261216_midnight_rollover/compare-ownership.sh "$work/before" "$PWD/target/release/wepp-forest-rs" "$work/histories"
```

The parent fails `--verify` at the receiving solubility bound. Add permanent
interval and inventory regressions beyond that check. Compare all 25,567
ordinary OFE-days, preserve regenerated 2.2 timing and investigate unexpected
failures on the parent. Record revisions, settings, first divergent interval,
largest daily differences, totals, units and precision under the
[closure rules](../../requirements/midnight-rollover.md#how-to-close-an-item).
Update this package, requirements, campaign, index and roadmap. Keep the
downstream reader task visible. Commit and push to `midnight-rollover`.
