# MR-10–12 · Channel timing and conservation

**Ready · 16 December 2026** · [Campaign](../20261216_midnight_rollover/package.md) · [Requirements](../../requirements/midnight-rollover.md#follow-the-same-event-through-the-calculation) · [Verified inlet](../20261216_mr05_mr06_pass/package.md#verified-delivery)

**Next action** — Add failing controls for class sorting, first and last
hour placement, and the two Grand Lake water balances. Trace the first
divergence from timed hillslope export to reach inlet, then through the
accepted MC4 discharge and sediment exchange. Keep a fixed parent pass
for routing comparisons and regenerate the pass for end-to-end checks.
Leave native Forest unchanged. Defer management and chemistry to MR-13,
report dating to MR-14 and [native tile parity](../20261216_mr05_mr06_pass/package.md#tile-histories)
to its own investigation.

## Reproduce the parent

Rust `0a4eebb43e1cef980f8bd1630806c362c2eaa514` on `midnight-rollover`
passed 516 workspace tests with four ignored. From the clean scaffold
before editing, save the release and keep this shell open.

```sh
pkg=docs/work-packages/20261216_mr10_mr12_channel
work=$(mktemp -d)
git rev-parse HEAD > "$work/parent-revision"
cargo build --release --locked
cp target/release/wepp-forest-rs "$work/before"
python3 "$pkg/grand_lake.py" "$work/parent" --binary "$work/before"
bash "$pkg/parent.sh" "$work/parent" "$work/traces"
head -7 "$work/traces/midnight/load.csv"
```

The [replay](grand_lake.py) saves both 365-day decks, paired 2.1 passes,
inlet CSVs and 52,560 outlet intervals per run. It runs default point
sampling and `--interval-average` on the same pass. The [probe](parent.sh)
instruments only a temporary archive of the pinned Rust parent. It checks
the default budget and outlet files byte for byte against the release.
`grid.csv` contains one row per reach-day in these single-reach cases.
`load.csv` contains only steps with incoming sediment.

Both use [Grand Lake P1](../../../examples/run-files/p1.run.toml), one
OFE, soil 9003, KSFLAG 0, management 98.4, hourly balance, original PMET,
no groundwater sidecar and [element 2](../../../examples/run-files/pw0.run.toml)
with 7778 channel soil, KSFLAG 1, 98.4 management and 600 s intervals.
`first` changes day 1 rain from 80 to 30 mm on the shared climate.
`midnight` repeats the [MR-19 sequence](../20261216_mr19_event_state/replay.py)
including the earlier rain and shower, dry channel weather and 80 mm
from day 59 at 23:30 through day 60 at 00:30.

## MR-10 · Class and arrival timing

The probe supplies the [decoder](../../../src/pass_day.rs) and
[hourly weights](../../../src/pass_store.rs) with 1 m³ and 1 kg per hour.
The first hour should carry only class 1 and the second only class 5.
With both on one date the reconstruction assigns 0.5 kg of each class
to **both** hours. Across midnight each date gets its intended class.
Both cases conserve total kg. Paired 2.1 retains hourly total kg and one
daily mixture. Its fields cannot recover arbitrary hourly mixtures.

A second loss of timing occurs within the hour. On day 59, slot 24 has
364.822449 m³ and 417.153080 kg. The [interval allocation](../../../src/channel_interval.rs)
spreads that mass over six steps. The first 69.525513 kg arrives in
23:00–23:10 and settles at zero outlet flow. At 23:20 the reach exports
19.378601 kg. **39.669326 kg has exited by the 23:30 storm onset**.
Fresh channel detachment is zero on this date. Both sampling options
give the same premature mass.

Trace [timed exports](../../../src/continuous/erosion/timed.rs) before
hourly aggregation. Preserve actual water and five-class arrival intervals
through the writer, parser, pass store, spill windows and reach. Test
class order reversal, differing concentrations, a dry gap and coincident
sources. Compare the same physical sequence with only the report cut moved.
Require no pulse-derived arrival before its source departs. Track earlier
deposits and local detachment independently. Verify all five classes by
interval, date and whole event. Version any richer encoding and test old
readers, explicit rejection and documented fallback. Preserve 2.1 validation.

## MR-11 · Source clocks and compatibility

In [Hill::distribute](../../../src/channel.rs) a 36 m³ paired pulse in
hour 1 occupies steps 1–6 and in hour 24 occupies steps 139–144.
Forest-source 2.1 (SRC3) return weights in either hour produce steps
1–6. Verify the meaning of those weights against Forest before changing
their use. Repeat through generated passes and a receiving reach. Cover
storm-only, return-only, mixed and slow flow, first day versus carried
opening, head versus sides, each water sampling mode and the daily 2.0
layout. Document or reject timing that a layout cannot represent. Check
zero and adjacent binary32 values around the 10⁻⁶ m³ storm cutoff.
Preserve the [MR-05–06](../20261216_mr05_mr06_pass/package.md) small deliveries.

## MR-12 · Channel water and sediment balances

The [reach balance](../../../src/channel.rs#L697) is inlet + local runoff
− loss − outlet − change in storage. On the default point grid, summing
144 interval amounts and trapezoidally integrating the same 144 rates
with the opening endpoint differ by `300 s × (closing rate − opening rate)`.
The table sums this term at the head and sides. Skipped withdrawal is
the signed lateral contribution on steps where the [dry interior](../../../src/channel.rs#L411-L430)
does not advance. The remainder subtracts both diagnostics from the
reported residual. Values are m³.

| Case | Reported residual | Endpoint term | Skipped withdrawal | Remainder |
| --- | ---: | ---: | ---: | ---: |
| First, day 1 | −4.550673 | −4.550701 | 0 | +0.000028 |
| First, year | −5.067112 | −5.067147 | 0 | +0.000035 |
| Midnight, day 59 | +9.862556 | +30.327454 | −20.464880 | −0.000017 |
| Midnight, day 60 | −30.331581 | −30.331618 | 0 | +0.000036 |
| Midnight, year | −20.716832 | −0.251930 | −20.464880 | −0.000022 |

The 54.608410 m³ first-hour pulse contributes an extra half interval
at initialization. On day 59 the daily loss is 21.432312 m³. MC4 skips
138 dry steps while the daily balance still charges the full loss.
Switching to interval averages leaves annual residuals of −5.021667
and −20.880445 m³. The decomposition diagnoses the parent. Subtracting
these terms from the reported residual would leave the transfers wrong.

1. Reconcile actual source volumes with MC4 input integration. Distinguish
   interval means from inherited upstream endpoint rates. Protect the
   shared midnight ordinate, raw and accepted outlet, changes in grid
   spacing, opening and closing storage and recession. Verify the
   [MC4 regressions](../../../src/channel_confluence_tests.rs), including
   the true midnight-only half interval.
2. Follow [local runoff and loss](../../../src/continuous/channel_water.rs)
   into channel soil and routing. Withdraw only available water when it
   is present. Account for unmet infiltration demand and verify actual soil
   credits, storage, drainage and downstream volume independently. Test
   a losing reach, two tributaries, dry start and a continuing recession.
3. Reconcile each 600 s interval and the full event. For each class track
   incoming load, fresh detachment, deposition, remobilization, export and
   any suspended stock. Check [bed storage and origin](../../../src/channel_storage.rs)
   separately. Measure travel lag with a conservative pulse before adding
   suspended storage. Do not let an early pulse disappear into the bed.
   Repeat through dry recovery and across year end, leap day and terminal
   stocks. Compare split and uninterrupted solves on a fixed grid.

## Verification and handoff

Search pinned [openWEPP interval routing](https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/crates/openwepp-watershed-orchestrator/src/lib_mod/kernel/hourly.rs#L1208)
and the [HBP contract](https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/docs/specifications/science-contracts/contracts/SC-INFILE-HBP-001.md)
before translating. Compare matched inputs with Forest
[CHRQIN](https://github.com/wepp-in-the-woods/wepp-forest/blob/b96bfced25b7388e930100693f5549df93375a99/src/chrqin.for)
and [WSHCHR](https://github.com/wepp-in-the-woods/wepp-forest/blob/b96bfced25b7388e930100693f5549df93375a99/src/wshchr.for)
in scratch. Explain departures with independent checks. Preserve
[MR-15–18](../../requirements/midnight-rollover.md#protect-existing-corrections).

```sh
cargo fmt --all -- --check
cargo test --locked --bin wepp-forest-rs pass_store
cargo test --locked --bin wepp-forest-rs channel::
cargo test --workspace --locked
cargo build --release --locked
python3 "$pkg/grand_lake.py" "$work/same" --passes "$work/parent"
python3 "$pkg/grand_lake.py" "$work/revised" --check-onset
python3 docs/work-packages/20261216_mr05_mr06_pass/replay.py "$work/inlet" --verify
bash docs/work-packages/20261216_midnight_rollover/compare-ownership.sh "$work/before" "$PWD/target/release/wepp-forest-rs" "$work/histories"
```

The onset check fails on both parent sampling modes. It checks only
the first outlet time for the regenerated timed fixture. Add permanent
source, inlet and interval budget tests. Repeat MR-19's equivalent
breakpoint comparison on the revised executable. Its optional parent
argument assumes unchanged routing, so omit that argument here. Compare
all five upstream histories across 25,567 OFE-days and explain pass changes.

Record revisions, configurations, first changed interval, largest daily
differences, full totals, numerical bounds and compatibility decisions
under the [closure rules](../../requirements/midnight-rollover.md#how-to-close-an-item).
Track each ID separately. Update this package, requirements, campaign,
index and board. Commit and push verified changes to `midnight-rollover`.
