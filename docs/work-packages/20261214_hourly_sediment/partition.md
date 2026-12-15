# Where to integrate openWEPP hourly sediment

**The clean boundary is an ordered set of hourly erosion inputs.**
Keep the hourly water balance, frost and surface state in Forest Rust.
Use openWEPP's hourly solve and mass aggregation with the existing
Rust continuity calculation. Begin with one rainfed, noncontoured
overland flow element (OFE).

## What ran

The pinned [openWEPP decision](https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/docs/decisions/0036-hydrograph-resolved-sediment-transport-and-routing.md)
describes one steady solve per hydraulically active hour.
[Its implementation](https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/crates/openwepp-hillslope-orchestrator/src/direct_runtime/erosion.rs#L732-L982)
has two separable parts. The planner assembles hourly inputs and
advances rill width. The second part runs the continuity calculation
and combines the results.

The [scratch check](check_fold.py) extracted the second part,
`solve_wave1_hourly_plan_with` (lines 843–982). It replaces the frame
reference with a slice of hour indices and inputs, supplies the
five-class count and removes the audit singleton call. It preserves the
refusal counter and requires zero refusals. For each hour it passes
the actual inputs from the [Rust experiment](study.rs) to the existing
`compute_direct_wave1_continuity_quantum` a second time through the
donor routine. No daily hydrology or soil update is repeated.

* All 60 full histories passed. For each of 129,576 active slope-days
  the check ran both the original hourly and travel-adjusted plans,
  holding the entering state at the daily erosion reference. The
  original plans contained 1,191,808 wet hours.
* Each hourly export in kg and each daily export in kg/m matched
  exactly. The full 60 diagnostic Parquet files matched byte for byte.
  The fixed-state export sums were 100,602.426 and 97,619.817 kg/m
  respectively. No planned hour was refused.
* Detachment, deposition, interrill contribution, and, on exporting
  days, toe concentration, five normalized particle fractions and
  enrichment agreed with independent sums of hourly outputs to
  floating-point roundoff. The limit allows two operations per hour
  times f64 epsilon relative to the larger magnitude.

This establishes compatibility of the aggregation given identical
inputs. The test uses one shared continuity kernel. It does not
establish end-to-end parity with openWEPP's planner, discharge,
frost, routing or sediment predictions.

## Proposed ownership

| Component | Responsibility |
| --- | --- |
| Forest Rust daily driver | Advance interception, soil water, frost, management and consolidation once. Supply 24 concurrent runoff depths, direct excess, net rain, winter state, geometry, cover, erodibilities and initial rill width. |
| Hourly event adapter | Apply the day gate once. For each active hour use depth / 3,600 s, local rain and excess. Recalculate shear, capacity and interrill supply. Feed width forward and return the final width once. |
| Existing [continuity kernel](../../../third_party/openwepp/erosion/erosion_continuity.rs) | Solve each prepared hour with the day gate already applied. Retain Forest-specific [deposition safeguards](../20261213_hillslope_support/supply.md) and enrichment corrections. Propagate any rejected hour as a failure for investigation. |
| openWEPP aggregation | Return 24 masses in kg. Sum kg/m export and kg detached and deposited. Weight class fractions and enrichment by exported mass. Recompute concentration from total mass and water volume. |
| Forest Rust reporting and routing | Accumulate spatial changes from every hour and send consistent mass, composition and water to consumers. Preserve time alignment across OFEs. |

The split in [erosion::route](../../../src/continuous/erosion.rs) is
at construction of `DirectWave1ContinuityInputs`. Separate assembly
from the kernel call and [daily reporting](../../../src/continuous/mod.rs).
The donor's `DirectDayFrame` also owns runoff weights, frost,
consolidation and publication. Importing the frame would create two
owners of those state updates.

## Differences that need explicit tests

1. **Hour selection and forcing.** The donor applies a daily passby
   rule and an hourly trace cutoff, handles incoming flow on locally
   dry hours, sets beta from hourly rain, and marks the hourly
   interval as free of snowmelt. The trial uses Forest IRS activation,
   all positive depths, Forest beta and winter suppression. Compare
   these choices one at a time on matched hydrographs. Preserve the
   existing Forest frost and tillage resets.
2. **Gross spatial loss.** The donor retains one hour's diagnostic
   grid, the hour of largest export. Its daily mass totals already
   include every solved hour. [Rust EventProfile](../../../src/continuous/parquet.rs)
   uses differences of adjacent loads for spatial detachment and
   deposition. On H60 the largest hour exported 6.894 kg/m and the
   day 26.694 kg/m. For each hour first convert each cell's load
   difference to kg/m using that hour's scale. Sum positive and
   negative changes separately by cell. A cell may detach in one
   hour and deposit in the next. Check both gross totals and toe
   closure before using those grids in reports.
3. **Downstream consumers.** Carry hourly water, sediment rate,
   composition and hydraulic boundary data to the receiving OFE.
   Exercise full reinfiltration and inflow with zero local production.
   The current daily boundary and its single set of terminal coefficients
   cannot encode those cases hour by hour. Confirm concentration,
   particle and mass closure in quality, hillslope pass and channel
   consumers before expanding scope. The [current trial](package.md)
   writes a diagnostic ledger and changes width feedback only.

To repeat the extra check, set `OPENWEPP` to the absolute path of
a local checkout containing the pinned commit when invoking
[replay.sh](replay.sh). This builds a second scratch executable.
The executable, working files and production defaults stay separate.
