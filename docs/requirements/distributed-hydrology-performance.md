# Distributed hydrology performance

[Work package](../work-packages/20261221_hydrology_architecture/package.md) ·
[Stage 1 physics](distributed-hydrology.md) ·
[Stage 1 measurements](../work-packages/20261221_distributed_hydrology/qualification.md)

Find the least expensive conservative architecture that supports the decisions
made with WEPP Forest. Keep the upwind flux law fixed for the first experiments.
Stage 1 is a partially qualified numerical reference. Its outputs are useful
for detecting changes. They do not establish field accuracy.

## Erosion coupling

Preserve WEPP’s established erosion relationships wherever possible. Keep
the [Forest equations for shear, interrill detachment, Yalin capacity,
particle fractions and settling velocities](../../third_party/openwepp/erosion/erosion_operands.rs).
Preserve the dependence of [rill detachment](../../third_party/openwepp/erosion/erosion_continuity.rs)
on excess shear and the remaining transport capacity.

Use [Wave-1](../../src/continuous/erosion/timed/distributed.rs) on the
accepted distributed water intervals. Retain the same water transfer
times across OFEs. Carry in-flight material across interval and day
boundaries and admit it exactly once. Keep positive and negative
station changes separate from source, class and bed accounting.
[The integrated qualification](../work-packages/20261222_s7_wave1/package.md)
covers hourly rainfed hillslopes. Document the specific incompatibility if
an existing relationship cannot be used. Treat any new sediment process
assumption as [separate scientific work](../backlog/20261222-sediment-recovery.md).
Mesh and runtime qualification do not depend on choosing a recovery law.

## Runtime

[S0](../work-packages/20261222_s0_water/package.md) gates further
work on the distributed water model alone. Use the integrated 2 m
mesh, adaptive 60 s ceiling and unchanged hourly exchange. The five
development scores (1, 925, 1641, 1617, 1660) must have median **≤2×**
native wall time. Each of the eight scores, also including 459, 485
and 1143, must be **≤4×**. Require complete runs, exact water histories
and the conservation checks below. A hold blocks S1.

Use serial single-worker release runs on one logical CPU. Pair each
build with fresh native runs of the same archived histories. Keep
native hourly Forest intact, including erosion and its requested
output. Rust retains normal water output and excludes sediment and
chemistry in an isolated diagnostic build. Include startup, parsing,
full simulation and output. Exclude staging, builds, tracing, profiling
and checking. Warm up once, then alternate order over three measured
rounds per deck. Score medians of within-round ratios. Report p95,
worst pair, summed times ratio, spread, CPU, RSS, host, versions,
hashes and all observations including failures. Repeat affected
series when contention leaves the decision uncertain.

### Coupled development

Use the [S5 baseline](../work-packages/20261222_s5_coupled/package.md)
and [S6 comparison](../work-packages/20261222_s6_station/package.md)
with the same paired procedure. Include sediment, source tracking,
P11 chemistry, requested budgets, reports and passes. Native keeps its
original outputs and lacks equivalent P11 chemistry. The accepted
engineering targets are **≤2× native for the five-deck median** and
**≤8× for each of the eight histories**. Keep typical development
turnaround within the existing median budget. On demanding histories
allow the coupled work an additional four native runtimes, equal to
the water ceiling. Score whole runs. The independent S0 limits remain.

For [S7](../work-packages/20261222_s7_wave1/package.md#paired-wall-times),
treat the small water-only excursions around 4× on 485 as timing noise.
Keep the measured values and the 4× target. Proceed to watershed evaluation.

These targets guide optimization. They confer no release approval.
Keep standard Rust, Stage 1 and earlier coupled timings as historical
context. Require complete histories and verify the physical ledgers
and all consumers. Preserve outputs for changes intended to be exact.

## Conservation

Target **at most 10⁻⁷ relative error per event** independently for water
in m³ and sediment in kg. Keep the Stage 1 [absolute error checks](distributed-hydrology.md#dh-05--independent-conservation-checks)
at step, OFE, link, day and run scales. Test the event target on the frozen
reference first, including f32 soil updates. Report any precision conflict.

For every fixture specify the same half-open event window for all variants
before running. Include recession. Merge overlapping pulses and carry every
opening and closing stock across midnight. For persistent flow, use adjacent
fixed reporting windows and check their union too. Count transfers on the
existing arrival clock and retain water and sediment still in transit.

Reconstruct the residual from independent committed endpoints and recorded
boundary fluxes. For each control volume use

```text
residual = inputs + generation − exports − sinks − (closing − opening)
scale    = max(inputs + generation, exports + sinks, abs(closing − opening))
```

This proposed scale avoids normalizing a small event by the entire resident
soil stock. Cancel internal transfers at the hill boundary. Count detachment
as generation and deposition as a sink for suspended sediment. Reconcile
deposition independently to the bed change. Check the five classes separately
and in total. Keep solute and pollutant ledgers separate.

Report signed residual, scale, relative error when defined, derived absolute
roundoff bound and accumulated drift. For zero scale use the absolute bound.
Where the derived roundoff bound exceeds 10⁻⁷ times positive scale, identify
the precision limitation and retain the observed relative error. A missed
target remains visible even when roundoff explains it. Reject unexplained
imbalance, double admission, negative stocks or missing transfers. Preserve
subnormal and zero-input tests. Never drain a tail with a numerical cutoff.

## Sediment stability

The 10⁻⁷ target applies to mass balance within each run. For comparisons
between runs, prioritize numerical stability and the scale of the decision.
Keep inputs and WEPP relationships fixed. Check that small timing changes
and mesh or time refinement give bounded results without growing spikes,
oscillations or drift. Compare event and full-period outlet loads, including
the sum of absolute daily changes so opposing errors remain visible.

Report changes in mass alongside the load affected. Near zero, use absolute
mass. Local threshold crossings and changes in internal deposition warrant
follow-up when they expose numerical failure, accumulate, affect downstream
outputs or change a decision. A small difference alone does not hold a mesh.
Calibration uncertainty provides context only. It sets no solver tolerance.

## Prediction and compatibility

Set prediction tolerances from the intended decision and data uncertainty
before selecting a mesh. No blanket 1% criterion has been adopted. Record
both values, units, dates, timing and physical consequences at thresholds.
Use absolute differences for dry outlets. Include runoff volume, entry,
recession storage, arrival, hourly peak and its timing, hydrograph shape,
shear relative to critical shear, detachment, deposition and class exports.
Check the actual management and erosion decisions affected by a change.
Compare analytical cases, refinement and available observations separately.

Retain Forest friction and slope inputs, local Green–Ampt entry, hourly
soil exchange, ice, toe return, width changes, pending supply and source
attribution. Preserve management boundaries, agriculture, groundwater,
channel and pass semantics. Keep the same accepted water history for all
consumers. Preserve existing unselected outputs and explicit exclusions.
A faster architecture that drops a consumer or changes the physical
assumptions needs a separate evaluation.
