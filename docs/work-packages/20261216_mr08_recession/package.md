# MR-08 · Surface recession and runon across midnight

**Baseline measured · 16 December 2026** · [Campaign](../20261216_midnight_rollover/package.md) · [MR-19](../20261216_mr19_event_state/package.md) · [Requirements](../../requirements/midnight-rollover.md#follow-the-same-event-through-the-calculation)

**Next action** — Turn the [last wet minute](#last-wet-minute) into a failing
regression for hourly timed rain. First account for the water still moving
on one overland flow element (OFE) at midnight. Verify its first dry release
before wiring arrival and reinfiltration on the next OFE. This package
records the baseline. The routing correction remains open.

## Last wet minute

Run the [probe](probe.sh) from the repository root. It exports Rust
[9eac80c](https://github.com/wepp-in-the-woods/wepp-forest-rs/commit/9eac80c3409841bf3df7df490dc53419686615f8)
to scratch, calls the production hourly solver and replays two connected
histories. A successful probe means the observations ran. Keep it pinned
when adding the corrected regressions to the working tree.

```sh
bash docs/work-packages/20261216_mr08_recession/probe.sh
```

Start with a dry, impermeable, uniform plane of length 20 m, no inflow,
interception or depression storage, and discharge per unit width
`q = α h^(3/2)` with α = 1 m½/s. Apply 80 mm/h for 60 s starting at
23:59. The depth H supplied to the solver is 1.333333319 mm after REAL
conversion. The [hourly solver](../../../src/continuous/hourly.rs) exports
the whole depth in hour 24. The next hour receives zero.

For an independent check, let T = 60 s and use metres. While the upstream
boundary has yet to influence the outlet, depth there increases linearly
to H during rain and stays at H for the first dry minute. The characteristic
travels `α √H (T + 1.5 T)` over both minutes, about 5.48 m, short of the
20 m outlet. Integrate q and divide by length L to obtain equivalent depths.

| Checkpoint | Uniform-plane result | Depth (mm) |
| --- | --- | ---: |
| Export from 23:59 to midnight | α H^(3/2) T / (2.5 L) | 0.058423739 |
| Mobile at midnight | H minus wet export | 1.274909581 |
| Export from midnight to 00:01 | α H^(3/2) T / L | 0.146059346 |

Use unrounded inputs in tests. Compare the first minute separately from
the hourly sum. Check convergence under refinement for a numerical routing
scheme. The analytical case tests elapsed travel and storage independently
of soil entry. It prescribes no fixed lag for a real hillslope.

## Recession infiltration

Reproduce the [MR-07 comparison](../20261216_mr07_ponding/package.md#recession-limit)
with the same unit geometry, 10 mm suction, 10⁻⁶ m/s conductivity and
80 mm over 3,600 s. At 9eac80c, Rust gives 68.982950 mm excess and
68.805734 mm runoff. Native Forest gives 68.982959 and 68.896167 mm.
The 0.090433 mm runoff difference persists without a reporting break.

[Ponding::step](../../../src/event/ponding.rs) bounds each discharge
increment by current excess. It assigns the remainder to soil immediately.
That cumulative soil credit reaches 0.177216 mm before midnight. The
[terminal QINF estimate](https://github.com/wepp-in-the-woods/wepp-forest/blob/b96bfced25b7388e930100693f5549df93375a99/src/qinf.for#L74-L96)
implies about 0.0868 mm loss at the end. It gives an event volume without
an arrival schedule. Trace soil entry, discharge and mobile water through
drainage. Explain the remaining difference against the
[uniform-plane contract](https://github.com/wepp-in-the-woods/wepp-forest/blob/b96bfced25b7388e930100693f5549df93375a99/docs/contracts/hillslope-recession-geometry-contract.md#recession-contract).
Never withdraw previously infiltrated water or tune a cutoff to match it.

## Connected controls

The second probe uses the [McKenzie Bridge test deck](../../../tests/timed_rain.rs)
from initialization through 2020–21, 731 days per OFE. Use soil 7777,
KSFLAG 1, management 98.4, no sidecars, hourly balance and the existing
day 1–2 showers. Both OFEs receive 80 mm ending at midnight on February 28,
2020. February 29 is dry. The width is 10 m and the lengths are 20 and
10 m. Multiply `qofe_mm` and `surface_runon_mm` by their own areas and
divide by 1,000. The reported profile `runoff_mm` uses a different area.

| Duration | Julian day | OFE 1 out (m³) | OFE 2 in (m³) | OFE 2 out (m³) | OFE 1 outlet / return (mm) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 60 min | 59 | 2.3567714 | 2.3567715 | 3.4860573 | 11.783857 / 11.783857 |
| 60 min | 60 | 0 | 0 | 0 | 0 / 0 |
| 30 min | 59 | 2.2477596 | 2.2477596 | 3.3390568 | 11.238798 / 0 |
| 30 min | 60 | 0.0322320 | 0.0322320 | 0.0755064 | 0.161160 / 0.161160 |

Volumes use printed daily REAL depths, rounded here to seven decimals.
The hourly trace identifies the entire 60-minute donor export as saturation
return. The shorter pulse produces direct flow on day 59. Both OFEs' day 60
exports in that case are entirely return flow at trace precision. A positive
dry-day outlet alone cannot demonstrate that a mobile storm tail survived.

## Implementation and acceptance

1. Give mobile water an explicit owner alongside the [MR-19 state](../../../src/continuous/precipitation.rs).
   Separate retained depression water, moving surface water, soil entry,
   saturation return and transfers in transit. A dry interval that retires
   the MR-07 wetting front may still have a mobile tail. Advance it on dry
   steps and report any remainder at simulation end.
2. For each interval reconcile opening mobile water + new spill + surface
   arrivals + local return with recession infiltration + departures +
   closing mobile water. Reconcile opening transit + departures with
   accepted arrivals + closing transit in m³ per connection. Credit soil
   entry once within available capacity. Check the complete OFE water
   balance separately, including depression and soil storage.
3. Run identical steps with and without reporting. Require exact state
   equality across the read, then compare release times, first receiving
   intervals, fluxes and stocks through drainage. Repeat with rain ending
   one second before, at and after midnight, a new shower during recession,
   a dry date, leap day, year end and a final report with water in transit.
   Derive numerical bounds from discretization, precision and conversion.
4. In the [driver](../../../src/continuous/mod.rs), trace the dry-day solve
   gate, ROCHEK, `Partition::connected`, and WATBAL's upstream return debit.
   Keep Forest's connected-plane reinfiltration. Do not rescale arriving
   water into earlier hours or count it again as local rain or lateral input.
   Test zero, partial and complete reinfiltration, unequal contributing
   areas and unequal widths at the transfer boundary. Document how the
   physical travel time was derived and account for it once. The
   [Lane D comparison](../../backlog/20261215-lane-d-multi-ofe-surface-routing.md)
   remains separate.
5. Preserve the single-OFE ponding, storage and dry recovery tests. Check
   daily and ordinary untimed runs independently. Record changes in hourly
   outlet water delivered to erosion. Keep MR-19 open for MR-09 sediment.
   Track pass thresholds under MR-05–06 and channel residuals under MR-10–12.
   The [hourly contour discrepancy](../20261216_mr07_ponding/package.md#verification)
   predates this work. Keep that control separate. Native Forest work is deferred.

## Verification and handoff

```sh
cargo test --locked --lib midnight_ponding -- --nocapture
PATH=/usr/bin:/bin:$PATH bash docs/work-packages/20261216_mr07_ponding/check-grna.sh /workdir/wepp-forest
cargo test --workspace --locked
cargo build --release --locked
python3 docs/work-packages/20261216_mr19_event_state/replay.py
```

At 9eac80c, both scratch probes ran, the locked suite passed 476 tests
with three ignored, and native GRNA reproduced the terminal comparison.
The two Grand Lake rain representations matched through 365 days and
52,560 outlet intervals. Year 1 runoff was 34.651869 mm. The channel water
residual was −20.717072 m³. See the [prior replay](../20261216_mr07_ponding/package.md#full-histories)
for the early sediment and the baseline daily values.

Before changing code, save the 9eac80c release executable as `before`
with an absolute path. After implementation rerun the checks above, the
new regressions, both connected histories and the [five full-history
controls](../20261216_midnight_rollover/package.md#first-increment--mr-19).

```sh
bash docs/work-packages/20261216_midnight_rollover/compare-ownership.sh "$before" "$PWD/target/release/wepp-forest-rs"
```

Record revisions, inputs, the first differing interval by OFE and date,
both values, units, precision, largest daily differences and period totals.
Explain departures from Forest with the independent balances and timing
checks. Update the campaign board, requirements and MR-19 handoff.
