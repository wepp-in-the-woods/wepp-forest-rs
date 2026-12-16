# MR-09 · Sediment continuity across midnight

**Timing failure reproduced · 16 December 2026** · [Campaign](../20261216_midnight_rollover/package.md) · [MR-19](../20261216_mr19_event_state/package.md) · [Requirements](../../requirements/midnight-rollover.md#follow-the-same-event-through-the-calculation)

**Next action** — Make a regression fail on the 60-minute storm below.
On day 59, OFE 2 must receive zero upstream water in its erosion calculation.
On day 60, hour 1, it must process the 2.356771 m³ accepted by hydrology
even with no rain. Then follow the five sediment classes on the shorter
storm. Keep MR-08 water routing fixed while diagnosing the handoff.

## Reproduce the first failure

Run the [probe](probe.sh) from the repository root. It exports Rust
[9662e48](https://github.com/wepp-in-the-woods/wepp-forest-rs/commit/9662e481bfc7fadb0c5ffa53e74d57c9ad645009)
to scratch and adds trace output to the existing connected test. The
original water assertions pass while the erosion timing mismatch is
visible. Keep this historical probe pinned. Add corrected assertions in
the production test suite.

```sh
bash docs/work-packages/20261216_mr09_sediment/probe.sh
```

The [McKenzie Bridge runs](../20261216_mr08_recession/package.md#connected-replays)
use the complete 2020–21 history, two OFEs 20 and 10 m long, both 10 m
wide, hourly balance, soil 7777, KSFLAG 1, management 98.4 and no sidecars.
Both receive 80 mm ending at midnight on February 28, 2020. February 29
is dry. Only hour 24 and the next hour have outlet flow on these dates.

| Storm | Day / hour | OFE 2 accepted (m³) | Upstream volume used by erosion (m³) | OFE 2 outlet (mm) | OFE 2 sediment out (kg) |
| --- | --- | ---: | ---: | ---: | ---: |
| 60 min | 59 / 24 | 0 | 2.3567713 | 11.783857 | 0 |
| 60 min | 60 / 1 | 2.3567715 | Skipped | 22.892792 | 0 |
| 30 min | 59 / 24 | 1.9386736 | 1.9621099 | 25.976698 | 7.104645 |
| 30 min | 60 / 1 | 0.4626694 | Skipped | 9.421401 | 0 |

Accepted volume uses the printed REAL runon depth times 100 m². The
erosion trace integrates entering m²/s over 3,600 s and 10 m width.
Sediment uses binary64 kg/m times field width. Values above are rounded.

- **60 minutes.** All donor water is saturation return timestamped at
  midnight. The receiver has its own return in hour 24. The entire
  upstream 2.3567714 m³ remains in transit. The donor exported zero
  sediment, so this case establishes premature hydraulic input.
- **30 minutes.** The link still holds 0.0234361 m³ at midnight, yet the
  erosion chain passes all 4.929312 kg to OFE 2 in hour 24. The donor
  exports 0.210642, 2.846133, 1.366574, 0.296373 and 0.209590 kg in
  [class order](../../../third_party/openwepp/erosion/erosion_operands.rs)
  (clay, silt, small aggregates, large aggregates, sand). The probe
  cannot resolve how much mass belongs to the last crossing. Determine
  that from the transport history. Do not infer constant concentration
  from the hourly totals.
- **Dry hour.** Both runs report `routed=true` and `irs=false`. Neither
  invokes hourly erosion. Zero reported sediment leaves the physical
  yield unresolved. Evaluate transport capacity, shear and available
  supply before deciding whether additional detachment occurs.

## Implementation and acceptance

1. Trace [the driver](../../../src/continuous/mod.rs) from `irs_active`
   through `HourlyChain::route`. Water routing already handles dry dates.
   On the hourly timed path let accepted inflow, local flow and unfinished
   sediment work drive the erosion calculation independently of the weather
   gate. Preserve interception, management, tillage resets and the ordinary
   untimed and daily paths.
2. Use the [MR-08 crossings](../../../src/continuous/wave.rs) and
   [receiving clock](../../../src/continuous/hourly.rs). Direct water
   crosses at substep close and return water at hour close. Admit mass
   once with its water. Resolve each source before aggregating to an hour.
   Document any approximation in distributing an hourly load. Do not copy
   all 24 donor slots across midnight or delay the whole last hour.
3. Give each unfinished quantity one persistent owner under
   [EventState](../../../src/continuous/precipitation.rs). Track mobile
   and in-transit kg by source, class and arrival time, plus the donor
   composition and hydraulic information needed at acceptance. Preserve
   rill width and top width through reports. Convert kg/m to kg at donor
   width and back at receiver width. Keep deposited mass separate.
4. In [erosion](../../../src/continuous/erosion.rs) distinguish interrill
   supply from flow-driven rill detachment. With no local rainfall excess,
   require zero rainfall-driven supply. Check local shear below, at and
   above adjusted critical shear, with and without incoming load. Follow
   deposition through partial and complete reinfiltration. Water entering
   soil cannot silently remove mineral sediment. Require zero export
   without carrier water.
5. For each interval, OFE and class, reconcile opening mobile mass +
   accepted arrivals + detachment + remobilization with deposition +
   export + closing mobile mass. Balance bed changes separately. On each
   link, opening transit + departures = acceptances + closing transit.
   Keep gross detachment and deposition distinct. Bound roundoff from
   numerical operations, mass scale, width conversions and output precision.

### Independent receiving test

Use the [MR-08 0.4 m³ transfer](../20261216_mr08_recession/package.md#recession-results)
with a prescribed, distinguishable five-class load of [0.02, 0.04, 0.06,
0.08, 0.20] kg. This synthetic input tests transport bookkeeping. At a
midnight crossing, all 0.40 kg is pending and none has arrived on D.
The receiver accepts the vector once on D+1. With 10 m and 4 m widths,
the same mass is 0.04 and 0.10 kg/m respectively. Repeat one second
before and after midnight. Check a second pulse with a different mixture,
zero incoming mass, full infiltration, a dry bed and a simultaneous shower.

Run identical forcing and steps with and without a report. Compare state
exactly before and after the read, then the first receiving interval,
all subsequent fluxes, widths, deposits and event completion. Include
year end, day 366 and a final report with mass in transit. Preserve any
outstanding water and sediment separately from unfallen rain. Reconcile
the daily CSV, gross cell balances, Parquet and admitted pass totals.
Keep attached loads with their source when enabled.

## Evidence and closeout

Consult pinned [openWEPP hourly intake](https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/crates/openwepp-hillslope-orchestrator/src/direct_runtime/erosion.rs#L748-L802),
Forest [PARAM](https://github.com/wepp-in-the-woods/wepp-forest/blob/b96bfced25b7388e930100693f5549df93375a99/src/param.for#L526-L557),
[ROUTE](https://github.com/wepp-in-the-woods/wepp-forest/blob/b96bfced25b7388e930100693f5549df93375a99/src/route.for)
and [ENRICH](https://github.com/wepp-in-the-woods/wepp-forest/blob/b96bfced25b7388e930100693f5549df93375a99/src/enrich.for).
Compare matched hydraulic and sediment inputs where routines overlap.
Use the independent arrival and mass checks for cross-date behavior.
Native Forest changes remain deferred.

Save the 9662e48 release executable as an absolute path in `before`.
Run the new focused regressions and the following checks from the root.

```sh
cargo fmt --all -- --check
cargo test --locked --lib mr08_
cargo test --locked --test timed_rain --test breakpoint
cargo test --workspace --locked
cargo build --release --locked
python3 docs/work-packages/20261216_mr19_event_state/replay.py "$before"
bash docs/work-packages/20261216_midnight_rollover/compare-ownership.sh "$before" "$PWD/target/release/wepp-forest-rs"
```

The baseline passed 486 workspace tests with three ignored. Grand Lake's
two rain representations matched through 52,560 outlet intervals. Annual
runoff was 33.5502117 mm and HBP sediment was 13,205.253 kg. Preserve
[MR-08 balances](../20261216_mr08_recession/package.md#connected-replays)
and compare the five ordinary histories over 25,567 OFE-days. For both
storms record revisions, configuration, first differing interval by OFE,
class budgets, units, precision, daily maxima and full-period totals.
Explain any change to water or an existing within-day result.

Keep pass admission under MR-05–06 and downstream class timing, early
channel sediment and the [water residual](../20261216_mr08_recession/package.md#grand-lake)
under MR-10–12. Update the requirements, board and linked packages. Review
[MR-19 acceptance](../../requirements/midnight-rollover.md#acceptance-test-for-mr-19)
explicitly, including the dry-day furrow tail. Leave any unmet criteria open.
