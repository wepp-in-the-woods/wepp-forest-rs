# Stage 2A.1 · Distributed hydrology hardening

**H01–H08 complete · 21 December 2026** on `feature/distributed-hillslope-hydrology` at
`1e46cfef6f34fdf647c9843325461f7985be1eae`. A06 stays held.

[H08 decision and next investigations](decision.md) · [Manual reproduction](methods.md)

The model at `5cc78753` preserves same-mesh products. Water precision,
resolution and P11 cost remain open. No spacing was selected.

Keep the [upwind physics](../../requirements/distributed-hydrology.md),
hourly order, state and source clocks, supported consumers, exclusions,
independent peak and furrow grids and ordinary 32-strip trial fixed.
Keep controls and instrumentation in scratch. Separate precision,
structure and resolution decisions. No archive, H2637, P181, solver
comparison, default selection or deployment here.

## Sequence

| ID | Dependency and question | Evidence |
|---|---|---|
| H01 | Start from [A05 pins](../20261221_hydrology_architecture/package.md). Who owns each update? | Map clocks, units, allocations, controls and baseline costs. |
| H02 | After H01, isolate 1641 year 11 days 66–72. | Matched layers, last hour, 485 drift, precision experiment and decision. |
| H03 | After H01, separate coupling from history retention. | Full and sparse consumer and driver checks. |
| H04 | After H03, reduce measured replay and allocation work. | Clean pairs, counters, P11 chemistry and writer costs. |
| H05 | After H04, decide whether further skips are safe. | Inactivity, arrival, recession, CFL and reporting counts. |
| H06 | After H02, assess physical resolution separately. | Analytical, subdivision, refinement and event decisions. |
| H07 | Throughout, stabilize manual diagnostics and small tests. | Repeatable procedure without shipped controls. |
| H08 | After H01–H07, review the committed candidate. | Bounded rerun, Cargo and Python gates, open risks and handoff. |

## Frozen validation

Follow the [A05 protocol](../20261221_hydrology_architecture/protocol.md)
and [requirements](../../requirements/distributed-hydrology-performance.md).
Score 1, 925, 1641, 1617 and 1660 from day one with all reports, one
pinned worker, warm-up then three alternating repetitions. Pair with
native, unselected Rust and A04 on matching meshes. Report deck medians,
nearest-rank p95, worst pair, pooled wall ratio and failures. Target 2×,
limit 4× per deck. Diagnose 459, 485 and 1143 separately. Verify actual
cell counts. Require byte equality for structural changes and controls.
Keep dry retention, management, detachment and critical shear decisions
and focal peak hours. No adopted prediction tolerance.

Independently check water and each class and total mineral mass to
10⁻⁷ of max(supply, expenditure, absolute inventory change) over A05
pulses, weeks and unions. Keep daily and local absolute bounds, zero
scale, drift, pending inventory, transit, bed and species reconciliation.
A roundoff explanation leaves a miss open. Keep historical pins intact.

## Implementation and evidence

[H01 ownership and initial reproduction](ownership.md).

[H02 precision decision](precision.md) retains the water failure.

H03 separates geometry, melt slots, drainage, hourly links and replay
policy. The coupled full and sparse fixture passed in under 0.01 s.
All 400 library, 16 timed rain and 16 Parquet tests passed. At 5 and 20 m
all ten release product sets matched A04, including P11 ledgers.

H04a [20 m pairs](buffers.csv) isolate reusable strip and mixing scratch
against H03. All 15 scored product comparisons and 27 wave and hourly
tests passed. Scratch lives for one OFE solve and has no state across
days. Room size is fixed at construction and checked in debug builds.

[H04 cost and retention decision](cost.md). H05 retains only the intercepted minute optimization.

H06 analytical supply, matched and independent refinement, neighboring
spacing multiples, 19 unequal widths, slope sampling and return pulse
passed (6 tests in 1.11 s). Keep all mesh choices experimental.

H07 found that the opt-in subhourly patch missed three contexts on
`1e46cfef` (writer panel, mesh size, outlet depth) and additionally
the area binding after H03. Updated its scratch-only call sites and
borrowed step observation. Four clock tests and all seven explicit
Python checks passed on model `5cc78753`. The diagnostic still has
one rainfed OFE and its original independent reporting grid.

[Manual procedure and evidence definitions](methods.md). H07 replaces
live source substitutions with standalone archived builds and explicit
patches. The old harness remains tied to its historical revisions.

| Local increment | Revision |
|---|---|
| Charter | `e60e89bc` |
| H01 baseline | `9889c475` |
| H02 numerical experiment | `ef442fac` |
| H03 ownership | `503225e2` |
| H04 scratch and retained storage | `69750f38`, `71df2120` |
| H05 scheduling | `928d79a4` |
| H06 model pin | `5cc78753` |
| H07 adapter and diagnostics | `535efb53`, `afbc39a1` |
