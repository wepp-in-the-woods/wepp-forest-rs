# Stage 2A · Distributed hydrology performance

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

Limit changes in the [transient update](../../src/continuous/erosion/timed.rs)
to applying those relationships over the accepted water intervals and
wetted area, carrying stocks between intervals and transferring mass
with the water exactly once. Document the specific incompatibility if
an existing relationship cannot be used. Treat any new sediment process
assumption as [separate scientific work](../backlog/20261222-sediment-recovery.md).
Mesh and runtime qualification do not depend on choosing a recovery law.

## Runtime

Use the [2 m development model](../work-packages/20261222_functional_hydrology/package.md)
for functional work now. Apply the following targets during later optimization
and qualification. Missing a runtime target alone does not block development.

**Target 2× native WEPP Forest wall time or less. The limit is 4×.**
Use the native hourly hillslope executable as the production denominator.
Also report ratios to unselected Rust and speedup over the frozen Stage 1
trial. The historical 91.7× median used Rust as denominator and concurrent
jobs. It cannot establish the native ratio.

Proposed scoring for the first baseline is the median paired candidate/native
ratio for each comparable deck. Report every deck, the median and p95 across
decks, the slowest pair and the ratio of summed times. Flag every deck above
4× for review. Freeze the scored workloads and aggregation rule before
comparing changes. No averaging away a timed-out or incomplete history.

- Use the same host, one worker per execution, identical history and sidecars,
  equivalent hourly water, erosion and output work. Run release binaries from
  staged scratch. Exclude compilation, conversion and staging. Include model
  initialization, computation and normal output. Disable tracing for timing.
- Alternate execution order after warm-up. Keep raw repetitions and variation.
  Batch very short runs equally. Record CPU model, OS, thread limits, binary
  hashes, input hashes, options, elapsed and CPU seconds, peak RSS and exit.
  Separate throughput under concurrent jobs from single-deck cost.
- Publish output and feature differences. Where native Forest lacks an
  equivalent consumer, measure the common workload and report incremental
  Rust cost separately. Keep full consumer checks. A water-only profile
  cannot satisfy the end-to-end budget.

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
