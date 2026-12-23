# Lane D surface routing across multiple OFEs

**State** `concept` · Deferred 2026-12-15. Current Forest routing remains the default.

**21 December update** — [Stage 1](../work-packages/20261221_distributed_hydrology/package.md)
extends the Rust timed wave with Forest friction and runon reinfiltration.
The proposed full Lane D resistance and surface-only runon comparison
below remains deferred.

## Question

Does keeping upstream runoff on the surface improve predictions at a gauged
watershed outlet? How much additional benefit comes from modeling travel time
with the Papanicolaou kinematic wave? Separate these effects before changing
infiltration, peak discharge or erosion in continuous runs.

Both models pass water to the next overland flow element (OFE). Forest combines
connected OFEs into an equivalent plane for storm runoff. A downstream OFE can
absorb all incoming surface flow. Upstream saturation return can also enter its
hourly soil balance. Lane D computes local runoff separately and routes incoming
surface water past the soil. Both transfer subsurface lateral flow between soils.
Whether downstream soils should absorb runon is a physical question, especially
where burned ground drains onto an unburned strip.

## Evidence and starting points

The [investigation record](20261215-lane-d-multi-ofe-surface-routing/evidence.md)
includes the source map, management examples, scratch probes, P11 replay
results and limits of the openWEPP watershed tests.

- Forest `b96bfced25b7388e930100693f5549df93375a99` uses `src/irs.for`,
  `rochek.for` and `watbal_hourly.for`. Rust `76ad74f49b61a13c52efc6d0408770bc8c57ad4f`
  uses [the continuous driver](../../src/continuous/mod.rs) and
  [hourly partition](../../src/continuous/hourly.rs). See the
  [hourly event study](../work-packages/20261214_hourly_event/package.md).
- Reproduce the P11 example with the [water replay](20261215-lane-d-multi-ofe-surface-routing/p11.sh)
  at the Rust revision above. Use the entire 2000–2015 hourly history of
  `tests/fixtures/mofe_coefficient_ownership/default/p11.run` (soil 9002,
  KSFlag 0, management 98.4). On 2014 day 290, OFE 2 received 1.139633 mm
  in Forest and 1.0820209 mm in Rust over its 121.68 m² area. Both reported
  zero surface outflow there. Compare `UpStrmQ` and `QOFE` against
  `surface_runon_mm` and `qofe_mm`. Both values are simulated.
- Pinned [openWEPP routing modules](https://github.com/rogerlew/openWEPP/tree/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/crates/openwepp-hillslope-orchestrator/src/ofe_routing)
  separate `friction`, `kinematic_wave`, `cascade` and `profile` from infiltration.
  The [active adapter](https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/crates/openwepp-hillslope-orchestrator/src/direct_runtime/laned_active.rs)
  passes hourly forcing boundaries to `route_single_ofe_with_step_trace`.
  Review [SC-OFEROUTE-001](https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/docs/specifications/science-contracts/contracts/SC-OFEROUTE-001.md)
  alongside `SC-RUNOFFPART-001` and `SC-SED-001`.
- The [openWEPP integrated campaign](https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/docs/work-packages/20260713-integrated-validation-campaign-001/artifacts/scenario-matrix.md)
  checked conservation and downstream consumers. The [watershed review](../work-packages/20261215_watershed_hourly_review/package.md)
  documents why continuous validation against gauged discharge and sediment remains open.

## Proposed comparison

Keep calibration, weather, management, soil, channel routing and sediment settings
fixed across three runs. Start each history from the same initial state.

1. **Control.** Replay current hourly Forest Rust with connected-plane runoff.
2. **Local runoff.** Run Forest infiltration, depression storage and QINF once
   on each OFE's local supply. Add local saturation return to direct runoff.
   Pass surface volume downstream in the same hour without reinfiltration.
   Transfer lateral flow alone to the next soil column. This experiment needs
   no new friction inputs.
3. **Travel time.** Use the same local water accounting with Lane D hydraulics.
   Supply rainfall intensity separately from runoff, plus geometry, post-growth
   leaf area index and canopy height. Use explicit management coefficients
   `k_o`, `form_c_d`, `d_r_m` (m), `lambda` and `vegetation_c_d` with provenance
   for every scheduled OFE. Check the [native management contract](https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/docs/contracts/openwepp-management-lanuse-authority-contract.md).
   Keep missing coefficients visible. Do not infer them from legacy roughness.

For each OFE and interval, the proposed surface balance in m³ is

`outflow = upstream inflow + area × (local direct depth + local return depth) − change in surface storage`.

Depths are metres over the local OFE. The second run assumes zero storage
change. In the third, integrate outlet flux over time and multiply by the
producing width before comparing volumes across a width change. Internal
transfers cancel in the hillslope balance. Count only the terminal outflow
as surface export. Keep lateral water, tile drainage and baseflow separate.

## Validation and promotion

1. Check a single OFE, a dry receiver with upstream flow, complete Forest
   reinfiltration, unequal widths, saturation return and a pulse crossing
   midnight. Independently close soil and surface budgets within precision
   bounds. Check that water reaches the next OFE exactly once and that a
   locally dry receiver can carry water and sediment. Verify mesh and timestep
   convergence for the wave treatment.
2. Replay the 424 completed hourly multi-OFE controls from the hourly event
   study. Start with the [P395 trace](../work-packages/20261214_hourly_event/extreme.csv)
   on 2025/352. OFE 5 received substantial return flow on a day with zero
   GRNA storm runoff. Keep P11 as a separate control. Trace actual volumes
   through erosion, the binary hillslope pass and the channel inlet.
   Account separately for water excluded by the pass event threshold. Check
   sediment class mass and report runtime alongside water and sediment changes.
3. Use the held-out [Cedar Creek](../work-packages/20261214_cedar_calibration/package.md)
   and [Blackwood](../work-packages/20261214_blackwood_hydrology/package.md)
   periods. Report multi-OFE coverage, daily KGE and NSE, seasonal and annual
   volume bias, flood magnitude and timing, and [Blackwood sediment event errors](../work-packages/20261214_blackwood_sediment/package.md).
   Distinguish measured suspended load from modeled total sediment.

If prioritized, open a dated work package and define acceptance criteria from
observation uncertainty and baseline variability before running the comparison.
Consider each change separately for adoption only after documenting its science
contract, passing conservation checks and showing held-out benefit without
unacceptable regressions. Retain the existing default if evidence is inconclusive.

## Open questions

- Which field observations distinguish downstream infiltration from surface storage?
- How should water remaining after the donor's six-hour drainage window carry
  into the next day? Folding late discharge into the last erosion hour changes timing.
- How should a dry receiver's routed discharge drive erosion and pass admission
  when its local runoff is zero?
