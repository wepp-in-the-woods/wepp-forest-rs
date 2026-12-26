# A single liquid store for Forest snow

25 December 2026 · Design review against Forest `07ff1e40` · Proposed experiment only

[Blackwood package](../package.md) · [Matched spring experiments](README.md) · [Interactive dry spells](retention.html) · [Earlier openWEPP evidence](../evidence.md)

**Test one bulk pack with a persistent liquid store.** Keep the Forest
hourly clock, phase split and melt calculation. Give the model one way
to drain water at every density. Compare it with both the inherited rule
and an otherwise identical zero-storage control before adding refreezing
or changing compaction. This isolates the effect of retaining liquid.

## What transfers from openWEPP

Two independent reviews examined the earlier field experiments, the
separate benchmark and the Forest coupling points. The following links
pin the reviewed source and distinguish the experiments.

| Source | What to take | What to leave behind |
|---|---|---|
| [10.3.8 capacity experiment](https://github.com/rogerlew/openWEPP/blob/9a640496cc37feec3a2f3ca8e6b50f9ef5c566cb/docs/work-packages/20260627-snowdensity-10-3-8-liquid-holding-capacity-001/artifacts/closeout.md) | Explicit retained liquid reduced insufficient depth-loss windows from 132 to 94. Coupled snow-control failures fell from 1,147 to 761 of 1,415. | The [runtime](https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/crates/openwepp-hillslope-orchestrator/src/hydrology/support_helpers_mod/infiltration_reconciliation.rs#L1660-L1801) still switches at 350 kg/m³ and uses the low-density capacity path only for positive melt. |
| [Single-layer snowbench](https://github.com/rogerlew/openWEPP/blob/9a640496cc37feec3a2f3ca8e6b50f9ef5c566cb/crates/openwepp-runner/src/hillslope/snowbench_physics_bulk.rs#L550-L687) | Separate ice, liquid and cold content. Limit phase changes to available mass and energy. | Its solar cutoff, degree-day and rain heating would change the forcing. Its ambient cold addition repeats under constant cold air without relaxing toward the pack temperature. |
| [September bulk enthalpy experiment](https://github.com/rogerlew/openWEPP/blob/9a640496cc37feec3a2f3ca8e6b50f9ef5c566cb/docs/work-packages/20260910-stage3-snow-accuracy-runtime-001/artifacts/bulk_enthalpy.rs#L52-L68) | A closed-form phase calculation if refreezing becomes necessary. | Its advance requires existing ice and exports all liquid. Forest also needs bare starts, retained water and final depletion. |
| [Later density bundle](https://github.com/rogerlew/openWEPP/blob/9a640496cc37feec3a2f3ca8e6b50f9ef5c566cb/docs/work-packages/20260627-snowdensity-10-3-15-default-activation-active-cap-001/package.md) | Paired depth failures fell to 498 with compaction and capacity together. | This score cannot isolate compaction or establish Blackwood SWE and streamflow skill. Keep density evolution as a separate comparison. |

The [multilayer study and computational evidence](../evidence.md) give
little reason to start with layers or an adaptive surface solver. The
[December component accounting](https://github.com/rogerlew/openWEPP/blob/7e59ce7d4b24d8911acd7490fbdf3e148e129166/docs/work-packages/20261208-snow-regime-production-cost-accounting-001/package.md)
reported 0.67, 24.30 and 79.56 CPU ms/day for synthetic bare, persistent
cold and transition regimes. Those component timings cannot predict
Forest runtime. The proposed update requires one additional water
quantity per pack, constant work per hour, no iteration and no new
weather fields. Benchmark it with the same Forest decks and output settings.

## What changes at the threshold

The [existing routine](../../../../src/continuous/winter.rs#L255-L332)
combines geometry and storage. The dry partial-melt response already
approaches full release continuously at 350 kg/m³. Its slope changes
there. The daily temperature midpoint gate has a true jump at zero.
The [branch probes](brackets.csv) show both effects. Removing the density
switch alone would leave the daily temperature gate in place.

For an existing pack at fixed depth D in metres with SWE W in mm,
the inherited room for additional rain on the warm branch with zero melt
is `max(0, 350 D − W)` mm. For a design comparison, assume all W initially
frozen, with ice mass I in kg/m² numerically equal to W in mm. Take
[openWEPP's reference fraction](https://github.com/rogerlew/openWEPP/blob/9a640496cc37feec3a2f3ca8e6b50f9ef5c566cb/crates/openwepp-hillslope-orchestrator/src/hydrology/03_kernel_support_00_support_helpers.rs)
of 0.01 of the pore volume, with ice density 917 kg/m³. The proposed
storage capacity in mm is `0.01 × 1000 × (D − I / 917)`. It uses ice
volume explicitly. The [offline benchmark](https://github.com/rogerlew/openWEPP/blob/9a640496cc37feec3a2f3ca8e6b50f9ef5c566cb/crates/openwepp-runner/src/hillslope/snowbench_physics_bulk.rs#L754-L781)
uses a different expression in terms of wet bulk density. Do not mix
the two conventions or count retained water as ice.

| Initial geometry | Inherited rain room (mm) | Proposed empty-store capacity (mm) |
|---|---:|---:|
| 1 m at 349 kg/m³ | 1.00 | 6.19 |
| 1 m at 350 kg/m³ | 0.00 | 6.18 |
| 1 m at 351 kg/m³ | 0.00 | 6.17 |
| Ward RST daily, 1.436 m at 337.4 kg/m³ | 18.09 | 9.08 |
| Ward H–P daily, 6.014 m at 250.5 kg/m³ | 598.26 | 43.71 |

Ward uses the [continuous distributed opening rows](ward.csv) for
April 23, 2022. The inherited pack has no observed liquid inventory.
These are static calculations. That dry spell had no rain. The 598 mm
is neither stored liquid nor a prediction of melt. The example shows
why the change can increase drainage in deep, light snow and decrease
it in dense snow. A simulated 6 m pack already has too much pore volume
relative to the reported 1.372 m depth. Recheck depth alongside release.

## Smallest testable update

1. Keep the [receiving-hour clock](../../../../src/continuous/winter.rs#L85-L160),
   phase rule, age and [opening frost callback](../../../../src/continuous/winter.rs#L180-L208).
   Internally store ice I, liquid L and structural depth D. Derive total
   SWE as I + L and bulk density as (I + L) / D on snow. Convert to
   metres at the existing release boundary. Avoid a second mutable SWE.
2. Add fresh ice and its volume using the configured new-snow density.
   Preserve cold settling as a geometry change at fixed mass. For the first
   comparison shorten the ice skeleton in proportion to ice melted, using
   the same geometry rule in both experimental arms. Rain adds no ice
   volume. With ice present, constrain depth to physical ice volume and
   report any interaction with the inherited 522 kg/m³ bulk bound.
3. Use Forest's existing melt potential and rain heat once. Limit melt
   to ice. Transfer that amount to L and add rain. On a bare hour with
   no snow, forward rain once. On exhaustion, drain all liquid once,
   zero the snow geometry and preserve pending storm arrivals.
4. Otherwise compute capacity C from closing geometry. Release
   `max(0, L − C)` and keep the remainder. Apply this rule every hour,
   including rain without melt and shrinking capacity during settling.
   Saturation gives a continuous change with a kink. No density switch
   at 350 or smoothing parameter is needed. For the comparison retaining
   the inherited 522 bulk cap, bound C by `max(0, 522 D − I)` mm.
   Report any extra drainage this causes separately. This second bound
   is inactive in the five examples above.
5. Send a single hourly liquid series to the [hillslope](../../../../src/continuous/driver.rs#L864-L913)
   and [channel](../../../../src/continuous/channel_water.rs#L512-L571).
   Preserve bare-rain routing, storm tails and hourly gaps. For the
   rain flag, allocate capacity to existing liquid and melt before
   current rain, as in [the donor](https://github.com/rogerlew/openWEPP/blob/9a640496cc37feec3a2f3ca8e6b50f9ef5c566cb/crates/openwepp-hillslope-orchestrator/src/hydrology/support_helpers_mod/infiltration_reconciliation.rs#L1828-L1848).
   This bookkeeping cannot establish water age. Preserve the [HBP depth
   and bulk density](../../../../src/continuous/hbp.rs#L18-L19) product.
   A restart must also preserve liquid. Depth and bulk density alone
   cannot reconstruct it.

## Decision tests

Start from the complete 1980 histories. Hold S12 and precipitation
×1.20 fixed. Cross each phase rule with the inherited control, zero
capacity and the donor 1% reference. Zero capacity isolates the geometry
and accounting change. The difference between the two new arms isolates
storage. The earlier [350-start test](README.md) reset each dry spell
and cannot substitute for the zero-capacity history.

Verify hourly water closure, no negative stores, complete depletion,
rain coincident with exhaustion, capacity contraction, overnight tails
and continuous versus restarted records. Test both sides of saturation,
the existing 250, 350 and 522 kg/m³ boundaries, and the midpoint gate.
Compare March, April and May separately on both fixed dates and complete
seasons, including disappearance, peak SWE, depth and rain-on-snow days
in 1996, 2005, 2017 and 2018. Check both hydrology modes and measure
cost before considering basin runs.

The first experiment has no refreezing and cannot qualify winter energy
physics. If March loses water too readily while May improves, inspect
cold rain and thaw sequences before adding a thermal state. A later
one-layer option stores total water and signed enthalpy relative to ice
at 0 °C. Derive liquid from enthalpy divided by latent heat, bounded by
total water. Negative enthalpy measures cold content. Close signed heat
in J/m², including precipitation, exported water, excess heat at
depletion and any exchange with frost. Establish cooling independently.
The negative part of Forest's empirical melt expression has no demonstrated
validity as that cooling flux. Avoid adding the benchmark's heat terms
on top of Forest's or charging the same soil exchange twice.

**Follow-up completed in scratch.** The [full station comparison](../storage/README.md)
tested both capacities against the inherited rule. Review the remaining
settling discontinuity and depth bias before changing the model. This
design review introduced no production changes.
