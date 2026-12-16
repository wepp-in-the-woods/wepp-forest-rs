# MR-02 · Winter precipitation across midnight

**Ready · 16 December 2026** · [Campaign](../20261216_midnight_rollover/package.md) · [Requirements](../../requirements/midnight-rollover.md#first-corrections) · [State ownership](../../requirements/midnight-rollover.md#persistent-event-state)

**Next action** — Add failing tests for the first receiving hour in
[Snow::step](../../../src/continuous/winter.rs), the [hillslope](../../../src/continuous/mod.rs)
and [channel preparation](../../../src/continuous/channel_water.rs).
Preserve the selected start, carry unfallen precipitation and decide rain
or snow at arrival. Keep MR-05–06 pass admission, MR-10–14 routing and
[furrow validation](../../backlog/20261216-furrow-sediment-validation.md) separate.
Native Forest changes remain deferred.

## Reproduce the parent

Rust `e387b0249cec75b52715fd63e5f863bf98c1ffeb` on `midnight-rollover`
passed 501 workspace tests with three ignored. From the clean scaffold
before editing, save the release executable and keep this shell open.

```sh
pkg=docs/work-packages/20261216_mr02_winter
work=$(mktemp -d)
git rev-parse HEAD > "$work/parent-revision"
cargo build --release --locked
cp target/release/wepp-forest-rs "$work/before"
python3 "$pkg/replay.py" "$work/parent" --binary "$work/before"
bash "$pkg/channel-parent.sh"
```

The [replay](replay.py) saves the generated inputs, full daily CSVs,
hourly traces and unmodified McCall history. Six of seven generated
storms disagree with the overlap check. Add `--verify` with a new output
directory to see the failing exit status. The [channel probe](channel-parent.sh)
runs the pinned production preparation in a scratch archive. It prints
observations for two days without advancing reach hydraulics.

### Measured reversal

Use [Grand Lake P1](../../../examples/run-files/p1.run.toml), hourly,
one OFE, soil 9003, KSFLAG 0, management 98.4, original slope and PMET,
no groundwater sidecar. Replace weather for the full synthetic year.
Use RST −1 °C, fresh density 100 and settling density 250 kg/m³.
A 2 mm snowfall on day 23 creates the pack control. The bare control
starts dry. Constant −0.5 °C gives rain and −2 °C gives snow. Both keep
the daily mean below the melt gate, isolating phase from melt.

On day 24 the [generator](../../../src/continuous/solar.rs) selects
one-based slot 23. For 3 mm in three hours the interval is 22:00–01:00.
The parent uses slots 21–23. Each intended slot receives 1 mm.
Both production paths give the following results rounded to whole mm.
SWE means snow water equivalent. Changes are relative to the initial pack.

| Weather on days 24 → 25 | Parent liquid by date | Required liquid by date | Parent final SWE change | Required final SWE change |
| --- | --- | --- | ---: | ---: |
| −0.5 → −2 °C | 3, 0 | 2, 0 | 0 | +1 |
| −2 → −0.5 °C | 0, 0 | 0, 1 | +3 | +2 |

At midnight **1 mm is still unfallen** in all four cases. Closing SWE
increases by 0 or 2 mm respectively. In the 2 mm, two-hour control the
parent wets slots 22 and 23. Require 23 and 24 with zero pending water.

The cold 0.16 mm control in one hour adds 0.16 mm SWE. The same depth
over four hours currently adds it all on day 24. Require 0.08 mm on
each date. This is one accepted source. Two independent wet CLIGEN
records cannot establish that a storm crossed midnight. The separate
23:00 timed input is currently rejected by the [snow-free weather check](../../../src/continuous/precipitation.rs)
on day 24. The replay reports this capability separately.

## Implementation and acceptance

1. Check pinned [openWEPP](https://github.com/rogerlew/openWEPP/tree/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/crates/openwepp-hillslope-orchestrator/src/hydrology)
   before translating. Compare matched inputs with Forest
   [WINTER](https://github.com/wepp-in-the-woods/wepp-forest/blob/b96bfced25b7388e930100693f5549df93375a99/src/winter.for#L226-L235)
   and [STMTIM](https://github.com/wepp-in-the-woods/wepp-forest/blob/b96bfced25b7388e930100693f5549df93375a99/src/stmtim.for#L43-L74)
   in scratch. Isolate start selection from the backward shift. Preserve
   the generated whole-hour duration convention and full-day control.
   Use exact overlap for supplied clocks. Document support for timed
   inputs and breakpoints. Keep explicit rejection before state advances
   for unsupported combinations. Never silently reinterpret daily totals.
2. Give each OFE and channel one owner for pending depth, source, interval
   and progress. Keep temperature history and snow and frost stocks with
   their existing owners. Advance a due tail even if the new day is warm
   and dry. Merge it once with new inputs. Test two OFEs and channels
   with different opening packs and thresholds in both preparation orders.
   Check channel weather planning and WSHIRS eligibility after preparation.
3. Apply the winter trace rule once per source. Check adjacent binary32
   values around 0.1 mm and RST, including equality. Inspect downstream
   trace and melt gates for repeated loss. Test a varying temperature
   profile through first-hour smoothing, rain on snow, melt, refreezing
   where modeled and a frozen column. Preserve hourly frost exchange order.
   Trace temperature, radiation, wind, rain heat and melt terms against an
   uninterrupted calculation. Guard against restoring the full bare-ground
   storm after a partial release.
4. For each interval reconcile opening pending + new source with arrivals,
   omitted trace and closing pending. Reconcile opening SWE + arrivals
   with closing SWE and liquid release, then follow liquid through
   interception, soil, ice, runoff and losses. Count precipitation once.
   Inspect hourly phase separately from melt. Compare with and without
   reporting on the same grid through recovery. Check dry and overlapping
   days, a contained storm, either side of midnight, leap day, year end
   and a terminal pending tail. Follow the [closure rules](../../requirements/midnight-rollover.md#how-to-close-an-item)
   for precision, restart and reporting.

## Full histories and handoff

```sh
cargo fmt --all -- --check
cargo test --locked --lib winter
cargo test --locked --lib channel_water
cargo test --locked --test timed_rain --test breakpoint
cargo test --workspace --locked
cargo build --release --locked
python3 "$pkg/replay.py" "$work/revised" --verify
python3 docs/work-packages/20261216_mr19_event_state/replay.py "$work/before"
bash docs/work-packages/20261216_midnight_rollover/compare-ownership.sh "$work/before" "$PWD/target/release/wepp-forest-rs"
```

Add permanent channel assertions for the table. The pinned probe always
runs the parent. The generated checks require exact wet slots and allow
binary32 roundoff in depths. Verify terminal state and report fields
separately. Include an executable routed winter case alongside the
snow-free Grand Lake comparison.

Replay [McCall P25](../20261215_winter_rain/package.md#mccall-p25)
from initialization with its archived parameters and groundwater file.
Year 1 day 17 has 5.1 mm in 14.86 h. With slot 16 and 15 rounded hours,
3.06 mm falls today and 2.04 mm overlaps the next date, which has a new
5.7 mm input. Parent day 17 liquid and closing SWE are 8.444823 and
111.94291 mm. Also protect the year 4 day 143–144 single-release check
and all [MR-17 controls](../../requirements/midnight-rollover.md#protect-existing-corrections).
Separate changes in entering state from same-input differences.

The five-history comparison stops at the first byte difference. If winter
timing changes a history, retain both outputs in scratch and finish all
five comparisons. Record revisions, settings, first changed hour, largest
daily differences and period totals by OFE or reach with units and precision.
Explain changed histories with an independent balance. Update this package,
the requirements, index, campaign and board with verified scope and
remaining limitations. Commit and push to `midnight-rollover`.
