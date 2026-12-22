# Stage 1 — Establish conservative distributed hydrology

**Implemented · Partial qualification · 21 December 2026** · `feature/distributed-hillslope-hydrology`

[Investigation and replay results](investigation.md) ·
[Calculation and acceptance requirements](../../requirements/distributed-hydrology.md) ·
[Campaign board](../../../ROADMAP.md)

**Decision** — Keep formal qualification open. Use the partially verified
upwind reference for [Stage 2A architecture work](../20261221_hydrology_architecture/package.md).
H2637 and P181 stopped for runtime after the target events. Reserve
their full histories for final verification. The remaining 423 archive
trials and the P11 and agricultural trials completed.
The [historical qualification](qualification.md) used an environment
selector. For the current model use the [hillslope run file](../../run-files/v1/hillslope.md#distributed-hourly-model).

## Scope and decision

Give each OFE its own local water balance and move conserved volumes
through time across the entire hillslope. Retain Forest friction, Green–Ampt
runon reinfiltration, the existing upwind solver and hourly soil return
at the producing outlet. This is a development trial. No new management
parameters, production default change, release or deployment. The
[full Lane D experiment](../../backlog/20261215-lane-d-multi-ofe-surface-routing.md)
and the choice of higher-order solver remain open.

## Reproduce the baselines

Run from this repository's root. The historical scripts use Bash, Git,
GNU Make, gfortran, Python 3.10+, Cargo and Linux x86-64 for the Forest
binary. Adjacent clones need the pinned objects. The openWEPP probe
uses Cargo's offline cache. Each script prints a new scratch directory
and reads Git objects without checking out the adjacent trees.

```bash
pkg=docs/work-packages/20261221_distributed_hydrology
review=docs/backlog/20261215-lane-d-multi-ofe-surface-routing
cargo test --locked --lib -- continuous::wave::tests continuous::hourly::tests::mr08
cargo test --locked --test timed_rain
bash "$pkg/h2637.sh" ../wepp-forest
bash "$review/p11.sh" ../wepp-forest
bash "$review/probe.sh" ../openWEPP
```

**Executed before Stage 1** on Rust `48717f988c549783bcebf2228211cbac59541f3f`.
The H2637 replay uses the historical source, archived deck and later
Forest pin specified in [the script](h2637.sh). For an exact repeat
run these scripts with the Rust model sources at that revision. The
commands build whatever Rust source is in the working tree.

| Control | Observation |
| --- | --- |
| Rust wave and receiver tests | 7 focused unit tests and 14 timed-rain integration tests passed. |
| H2637 full history | 235,961 OFE-days matched in each engine. The [event and period comparison](investigation.md#full-histories-on-the-same-input) distinguishes the old negative-FIN failure from later prediction differences. |
| [P11](../../backlog/20261215-lane-d-multi-ofe-surface-routing/p11.sh) | Forest 261207 and Rust, hourly, 2000–2015, 17,532 OFE-days. On 2014/290 OFE 2 received 1.139633 and 1.0820209 mm respectively, both with zero outflow. Largest local outlet QOFE gap on OFE 3 was 0 vs 170.5128 mm on 2012/075. Period sums were 1110.439513 vs 5416.419924 mm. Preserve the earlier December study at its own revision. |
| [openWEPP probe](../../backlog/20261215-lane-d-multi-ofe-surface-routing/probe.sh) | 49 routing tests passed, then 87 in the complete module including those 49. Legacy management had no extra coefficients. Native fixtures carried them. The late pulse left 0.308437 m³ on the mesh with zero clamp. |

These checks establish the starting point. See the [qualification decision](qualification.md) for the new evidence.

## Implementation sequence

| Status | Task and dependencies | Completion evidence |
| --- | --- | --- |
| Implemented | **DH-01** Add trial selection and a regression that distinguishes actual routing from the existing connected-plane path in [the driver](../../../src/continuous/mod.rs). | Preserve the current control. Trace source, arrival, withdrawal and outlet for the two-OFE case. Record unsupported inputs explicitly. |
| Implemented | **DH-02** After DH-01, supply local rain and winter release through [precipitation](../../../src/continuous/precipitation.rs) and [hourly routing](../../../src/continuous/hourly.rs). | Each local supply integrates to its net depth. Dry receivers and recession stay connected. No time compression or second admission of melt. |
| Implemented | **DH-03** Exercise [Wave](../../../src/continuous/wave.rs) and volume handoff independently, then integrate with DH-02. | Exact shared transfer bookkeeping, nonnegative committed storage, bounded CFL and refinement evidence. |
| Implemented | **DH-04** After DH-02 and DH-03, reconcile [soil entry](../../../src/event/ponding.rs), hourly layer updates, lateral transfers and toe return. | Hourly incoming surface return appears once. Terminal return and new overflow close even without rain. Trace H2637 through 1987/044 early. |
| Partial qualification | **DH-05** Develop an independent balance reconstruction alongside DH-01. Apply to DH-04 before expanding the replay set. | Report residuals, derived error bounds and first failing inputs for surfaces, soils, links, transit and whole slopes. |
| Partial qualification | **DH-06** After DH-05, check [timed erosion](../../../src/continuous/erosion/timed.rs), [constituents](../../../src/continuous/wq/runon.rs) and [HBP 2.3](../20261219_hbp23/package.md) through actual readers. | Deliver the matrix below, changed predictions, costs, unresolved limits and a Stage 2 readiness decision. |

## Reuse from openWEPP

Use [the pinned routing module][routing] at
`ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2`. The probe extracts the
complete module into scratch. Prefer intact modules when compatible,
record adaptations and preserve [attribution](../../attribution.md)
and [notices](../../../third_party/openwepp/NOTICE).

- Adapt the width-change, partial-bin, dry-front and 19-OFE checks from
  `cascade.rs` and `d10b_reconciliation_tests.rs`. Compare integrated
  flux to independent storage changes. Keep Rust's finer arrival times.
- Use [the active adapter][adapter] for the independent comparison of
  release to accepted volume. Add the soil sink for reinfiltration and
  persistent cross-day stocks to the Rust balance. Do not also call
  donor infiltration or import the six-hour drainage cutoff.
- Keep `iwagaki_oracle.rs`, `dval.rs`, `profile.rs` and the corrected
  `kinematic_wave.rs` available to Stage 2. Keep the prescribed flume law
  separate from Forest friction. Record any inability to reproduce the
  [historical benchmark](investigation.md#what-to-borrow-from-openwepp).

## Acceptance matrix

| Case | Independent evidence required |
| --- | --- |
| One impermeable OFE and then 1, 2, 5, 10, 20 and 40 subdivisions | Fix total length, width, slope, local resistance and forcing. Match physical cell size where possible. Check analytical constant-supply discharge, recession, conserved volume and convergence under refinement. Separate changes in cell size from changes in OFE count. |
| Two unequal widths, partial last interval, dry receiver | Prescribe a pulse in m³. Check zero receipt before arrival, donor removal equal to receipt plus transit, absorption on permeable soil and transmission on impermeable soil. |
| Signed supply and return | Vary net input immediately below, at and above the zero crossing with a fixed upstream return. Reconstruct soil change independently. Check saturated zero-rain return, a receiver that absorbs it and one that passes it through. |
| Midnight, year end and final day | Compare uninterrupted and split storms, overlapping recession, frozen and thawing layers, melt gaps and a final undelivered pulse. Read back passes on both sides of the applicable admission boundary. Keep [rollover](../../requirements/midnight-rollover.md) controls. |
| Production histories | Run H2637 through 2020 including 1995/048 and 1996/037, P11, P45 and [P395 on 2025/352](../20261214_hourly_event/package.md#sediment-transfer-and-the-large-p395-response). Include single-OFE, agricultural, irrigation and contour controls. Check sensitivity of erosion to return flow and dry deposition. |
| Broader qualification | Use the [inventory](../../../diagnostics/hillslopes/README.md) and [December results](../20261214_hourly_event/verified.csv) to identify the 424 previously completed hourly multi-OFE cases. Reconcile missing decks and unsupported combinations explicitly. Preserve daily and unselected control outputs. |

For each trial record commits, inputs and overrides, soil version,
management, mode, step and mesh policy, output precision and wall time.
Replay the entire preceding history. Match OFE, calendar year and Julian
day. Save both values at the largest daily difference and full-period
totals with units. Separate local depths from terminal exports.
For unexplained differences compare entering stocks and forcing, then
isolate the first divergent update with identical inputs in scratch.
Do not tune to match a historical runoff coefficient.

Before closing, run `cargo test --workspace --locked`, rebuild with
`cargo build --release --locked` and replay the affected decks. Attach
the evidence and remaining actions here. Keep every failing case visible.

## Stage 2 handoff

Freeze the qualified upwind reference, controls and cost measurements
before comparing the corrected openWEPP TVD–MacCormack solver and any
MUSCL candidate. Hold friction, forcing, infiltration, return policy and
consumer definitions fixed. Compare matched physical resolution and
matched runtime separately. Report volume, arrival, peak, peak timing,
shape, shear, infiltration and sediment under refinement. Require
independent observations for field claims. Solver choice, dynamic
resistance, distributed exfiltration and default adoption are separate
decisions.

[routing]: https://github.com/rogerlew/openWEPP/tree/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/crates/openwepp-hillslope-orchestrator/src/ofe_routing
[adapter]: https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/crates/openwepp-hillslope-orchestrator/src/direct_runtime/laned_active.rs
