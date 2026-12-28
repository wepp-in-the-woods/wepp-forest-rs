# Surface and soil coupling roadmap

28 December 2026 UTC · [D6 handoff](package.md#current-handoff) · [Paired timing evidence](d6_group/README.md) · [Interactive replay](d6/lateral-flow.html#paired) · [Fixed controls](controls.md#development-panel)

**[Compact D6](d6_speed/README.md) met the performance requirement on source OFEs. [Internal soil volumes](d6_volumes/README.md) exceeded the time budget. U6–U8 remain blocked.** Follow the [execution sequence](#execution-sequence) on `feature/distributed-hillslope-hydrology`. Use the distributed calculation as the foundation. Retain historical standard for paired checks and the experimental whole-day iteration for diagnosis. The operator waived D7 and D8. This roadmap leaves production defaults unchanged.

## What must stay fixed

The snowpack determines when local liquid becomes available. Upstream water can affect ponding, infiltration and export. It cannot change the timing of the local supply. Test these quantities separately. A test requiring identical infiltration in the presence of real runon would reject a physically legitimate response.

At Blackwood 101 on January 2, 1997, the [cell 17 trace](d6_group/connection.csv) shows 97.290 mm of daily local input in both standard runs. A change in upstream connection shifted first-hour local intake from 4.162 to 17.906 mm even though no direct storm water crossed the face. The connected path used the local hourly winter release. The isolated path fitted a storm shape. A controlled local schedule reduced the difference between fallback peaks from 2.563 to 0.064 mm/h. The [one-day test](d6_group/clock.csv) produced an 8.791 mm/h peak with all eligible faces integrated. The [full-history experiment](d6_group/storm.csv) produced 5.445 mm/h and still had cycles. These values reproduce the problem. None is a calibration target.

There are three independent questions.

1. Does the forcing delivered to a surface cell depend on connectivity?
2. Can a newly calculated return change an interval that has already closed?
3. How much does the time between surface and soil exchanges affect storage, runoff and cost?

Answer them in that order. Do not change the winter schedule, soil clock and frost ordering in one comparison.

## Execution sequence

**Retain the source domains.** The [U5 matched histories](u5/README.md) and [methods](u5/methods.md) establish replay parity. On [source OFEs](d6_speed/README.md), the compact original driver beat the compact scheduler on 74 of 75 hills. Retain the resumable scheduler for timing research. Revisit finer exchanges only if a timing error could affect a practical decision and the operator reopens U6.

**Conditional timing study.** The [live interface](u4/README.md) retains the original timing rule for replay. For U6 I recommend the fixed forcing window at every exchange interval. Include an hourly run with that same window and preserve controls with matched wave step boundaries. Keep day-prepared frost until U7. The [first assignment](#first-assignment) records the U1–U2 controls. U6–U8 have not started.

| Stage | Start when | Deliver | Decision to advance |
| --- | --- | --- | --- |
| U1 · Trace the existing clocks | [Reproduced](u12/README.md#what-changed-first) | Reference manifest, ownership and units table, and an hourly water ledger from release through export. | Reproduce Blackwood 101, a warm and a winter Cedar control, and midnight carry. Identify the first input, state or flux that changes. |
| U2 · Isolate winter supply | [Reproduced](u12/README.md) | Paired zero and positive inflow tests, a fixed-state replay and a full-history comparison. | Review whether local supply is independent of upstream flow and earlier fluxes are final. Resolve unexplained jumps before U3. |
| U3 · Resume surface routing | [Reproduced](u3/README.md) | A resumable distributed wave in scratch, driven first by recorded soil replies. | Splitting at existing hour boundaries preserves accepted steps, storage, intake, departures and transit. Retrying a rejected step leaves no committed changes. |
| U4 · Connect soil and surface | [Reproduced](u4/README.md) | A causal hourly scheduler with the D6 synchronized soil sweep and one volume ledger per interface. | Close every ledger under unequal areas and depths, ice, full receivers and mixed arrivals. No completed-day iteration or duplicate debit. |
| U5 · Reproduce hourly histories | [Parity passed, cost unacceptable](u5/README.md) | Two matched reference comparisons, deterministic repeats, event budgets and a resource profile. | Explain the first difference in each comparison. Review hourly parity and long-profile feasibility before refining time. |
| U6 · Select exchange spacing | Performance requirement met and operator authorizes timing study | A controlled 3,600, 1,800, 900 and 450 s comparison with soil drainage fixed at 450 s. | Retain hourly exchange unless the error changes an application decision. Record the selected interval and cost. |
| U7 · Test frost ordering | U6 selects an interval | Paired day-prepared and hourly frost runs with identical surface and soil clocks. | Reconcile energy, phase changes, water and timing. If thermal feedback changes the interval decision, repeat the affected U6 cases. |
| U8 · Decide migration | U7 resolves thermal ordering and D6 coverage is documented | A supported-deck matrix, remaining limitations, compatibility plan and adoption recommendation. | Operator decides whether to adopt, revise or retain the candidate in scratch. Production migration is separate work. |

### First assignment

1. **U1a · Pin the controls.** Verify the [archived field identities](d6_coupled/records.csv) and [paired replay inputs](d6_group/methods.md) before rebuilding. Record the production source revision, D6 scratch source and executable identities, decks, clock settings and output hashes separately. Keep historical standard and the experimental iterative standard run distinct.
2. **U1b · Reproduce the switch.** Start with the archived January 1–2, 1997 hydrograph. Replay from 1980 to recover the entering state for January 2. Follow the first change through cells 16–18 to the toe. Locate the branch that changes local input allocation and reconcile the daily amount with all 24 bins.
3. **U2a · Test a single local supply history.** Use the same captured state on both sides of the connection decision. Vary incoming direct water and return independently, including a last-hour pulse. Run the [winter test matrix](#winter-test-matrix) before changing the scheduler.
4. **U2b · Measure accumulated effects.** Repeat the coupled day, then compare full histories on the five D6 hills and both 80 m planes. Reuse matching archived controls. Separate effects of the day’s clock from changes in entering storage. Report balances, changes in timing and peaks, and the disposition of every remaining cycle.
5. **First review.** Bring the contract, first differing hour, a graph of local release versus accepted intake, the toe hydrograph and the full-history comparison. Decide which local timing rule U3 must preserve. If the distributed path already satisfies it, preserve that path and keep the historical failure as a regression case.

### Parallel work and dependencies

- **From U1 through U3** map slope, soil, vegetation and management properties onto fixed physical cells. Keep reporting overlap separately. Test the [18 field layouts](d6_group/terrain.csv), real changes in management and material, and [both directions of the depth transition](d6_group/interface.csv). U4 needs demonstrated volume-conserving maps. A geometry change in the winter replay would confound attribution, so keep that replay on its original cells.
- **During U3 and U4** prepare independent balance and timing checks using recorded arrivals, room, infiltration, departures and transit. Pin the final-hour ET order and consumer timestamps. Include a surface-only test with no soil feedback and a soil-only test with prescribed intake before connecting them.
- **At U5** first pair the extracted surface with the original soil law against the shipped distributed driver. Then pair the integrated path with the archived D6 distributed calculation on matching decks. Keep changes to forcing, geometry and precision separate. Compare each to its own reference. Standard remains a paired diagnostic throughout.
- **Before migration** confirm the final geometry and chosen driver on the [75-hill D6 development panel](controls.md#development-panel). Record failures, unsupported decks and untested cases explicitly. The [matched comparison](d6_speed/README.md) qualifies runtime on the source geometry with the earlier face rule. A change to geometry or reconstruction requires its own evidence.

For each stage, link the script and exact replay command, input and output identities, first discrepancy, worst residual, signed drift, wall time, CPU time and peak memory. Keep quantitative comparisons in the package. Update the live board with the next unblocked action.

### Winter test matrix

Use the [D6 build and replay identities](d6_group/methods.md) at ef7d1509. Recover the full preceding history, retain the prepared morning state and save the exact local input, snow and frost state, canopy stores, upstream arrival bins and adjacent soil openings. Record gross winter release, interception, net local input, accepted infiltration, lateral transfer, exfiltration and direct export separately. The previous trace recorded local intake. It cannot by itself certify the new forcing contract.

- Replay Blackwood 101 cells 16–18 with fixed entering states. Vary direct inflow and upstream soil return independently. Start at zero, then use representable positive inputs and a decreasing sequence of pulses from the archived event scale. Check the actual value after volume-to-depth conversion. Include a positive pulse confined to the last hour. Check the upstream connection decision, the exact release vector and every preceding accepted flux.
- Include bare rain, rain on snow, melt alone, a dry release of canopy carry, retained surface water, saturated and frozen receivers, and simultaneous direct and return arrivals. Run pulses just before, on and just after a boundary, including midnight. A future pulse cannot change any earlier result. A zero-volume event must have no effect. Shrinking a pulse must not reschedule a finite amount of local water.
- Compare a prescribed local supply on the same state, a coupled one-day replay and a run from 1980 as separate experiments. Trace any difference back to the first affected hour. A hard-coded exception for exactly zero direct flow would leave the positive side of the switch untested.
- Keep the existing standard implementation available to demonstrate the failure. The new scheduler must pass by construction without accepting a mismatched return vector, increasing an iteration cap or disabling reconstruction across the hill. A persistent historical cycle is evidence to report. It need not be solved before U3.

## Interval contract

The [existing distributed wave](../../../src/continuous/hourly.rs) already posts intake at hour close and retains midnight transit. The [synchronized D5 driver](d5_sync/integration.md) adds the common soil snapshot and timestamped return. Preserve the [D6 variable-grade discharge correction](d6_coupled/README.md) in the candidate. Keep the cascade for locally incompatible faces. These are distinct from the experimental standard fallback used to break a cycle.

| Owner | State and exchange |
| --- | --- |
| Scheduler | Absolute start and end times, ordered events, cell and face identities, pending transfers and commit order. Physical surface strips and soil columns intersect through area weights. A reporting split cannot move physical boundaries. |
| Local weather, canopy and snow | Time-resolved local water in m over its stated area, with explicit source and interception accounting. Rain passing through a pack appears once in release. Keep rainfall energy in J/m² separate from water, including energy attribution for later consumers. |
| Soil and frost | Publish ice-adjusted pore space in m, conductivity in m/s and suction in m at the existing update times. Specify the represented layers. The surface tracks remaining published room between updates. It cannot independently recompute pore space or count future drainage. |
| Surface | Own wetting history, detention, mobile water and direct routing. Commit nonnegative infiltration and timestamped departures in m³. Preserve direct and returned water attribution and opening and closing storage. Explicitly account for any justified withdrawal that historical negative FIN combined with infiltration. |
| Soil | Accept infiltration once. Retain depth for lateral volumes, credit by overlap and convert by receiver area. Record basal drainage, evaporation, root extraction, ice change and return separately. The scheduler owns queued water after transfer. Exchanges use m³ in double precision. |
| Groundwater and consumers | Basal drainage credits groundwater once. Groundwater discharge is the export. Erosion, constituents and reporting use only accepted fluxes and timestamps. Preserve the existing reporting bins while evaluating changes in numerical time. |

For each interval use double-precision volume ledgers. Make any conversion required for a historical comparison explicit at the ownership boundary.

- Surface supply plus arrivals equals infiltration plus surface departures plus change in retained and mobile storage.
- Infiltration plus incoming lateral water equals outgoing lateral water, basal drainage, surface return, soil evaporation, transpiration and change in liquid plus ice storage. Include other enabled sources or sinks explicitly. Freeze and thaw are internal exchanges when both phases are counted.
- Opening transit plus dispatched transfers equals received transfers plus toe exports through that queue plus closing transit. Count toe exports once. Cancel internal transfers when aggregating. Reconcile canopy, snow, groundwater and atmosphere separately at hill scale.

Process events in half-open intervals. A return calculated at the end of an interval enters the receiving queue at that timestamp. It is available at the opening of the next interval without an extra interval of delay. Preserve the D6 downstream destination, direct-before-return tie order, distinct toe export and midnight carry. In-interval surface departures retain their actual arrival times. Keep the final-hour evaporation, redistribution, uptake and daily closure order pinned for hourly parity.

## Decision controls

Use [fixed development controls](controls.md#development-panel), including Cedar Kcb 0.80, Blackwood Kcb 0.95, Blackwood precipitation ×1.20, hourly Harder–Pomeroy at zero offset, single-layer snow and common thaw. Preserve the 28 fixed-grid reporting tests, 18 field layouts, real material changes and two unequal-depth controls. Apply the 0.1% ET screen only to equivalent regrouping.

Begin with Blackwood 101 January 1–2, 1997 and the wet 80 m Cedar plane. Include Cedar October 1994, March 2, 1997, February 24 and November 25, 1999, plus the January 25, 2002 high-cost plane case. Use the five paired field profiles and both planes before expanding coverage. Reproduce full histories through 2003 at Cedar and 2025 at Blackwood. Evaluate 1982–2002 and 1982–2025 respectively. Include a long-profile memory and CPU pilot before the rest of the development panel. Retain paired spatial refinement for flood and groundwater claims.

For U6, distribute the fixed hourly winter input by overlap and preserve intrahour rain timestamps. Clip active wave steps at exchange edges, including the half-minute offset of a 450 s exchange. Run an hourly-exchange control with the same extra surface cuts to distinguish wave stepping from coupling. Distinguish intake averaging, refresh of available room and timing of excess redistribution and return. If necessary, vary each separately using recorded fluxes. Compare common output windows, time to first return and volume centroid. The finer exchange estimates numerical sensitivity. Observational accuracy requires a separate test.

The [current driver](../../../src/continuous/driver.rs) calls hourly frost inside snow preparation and finishes the soil frost update before routing the day. Hourly forcing alone does not establish synchronized soil and thermal state. U5 preserves that ordering for comparison. U7 must test whether an hour can use information from a later thermal update. Keep that question separate from U2’s upstream connectivity test.

At U8, assess whether historical standard can remain a replay path. Require a demonstrated use case before funding a second causal surface implementation. Document support for reporting, erosion and constituent consumers, known deck exclusions and compatibility implications. Keep solver selection and exchange frequency out of calibration.

Retain strict conservation, nonnegative stocks, deterministic behavior and causality. Derive arithmetic bounds from the relevant scale, precision and operation count. Document timing errors, systematic pathway changes, sensitivity to spacing, runtime and peak memory independently. Stop at an unexplained ledger failure or a change in already accepted history. Hold calibration, disturbance, sediment qualification, watershed runs and production adoption for operator review.
