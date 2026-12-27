# Proposed roadmap for surface and soil coupling

27 December 2026 UTC · [D6 handoff](package.md#current-handoff) · [Paired timing evidence](d6_group/README.md) · [Interactive replay](d6/lateral-flow.html#paired) · [Fixed controls](controls.md#development-panel)

**Start with the winter discontinuity as a test of the exchange contract.** Use the distributed calculation as the reference for new work. Keep historical standard as a paired comparator and the experimental whole-day iteration as a diagnostic. The proposal changes no defaults. D6 stays open. The operator waived D7 and D8. U1–U8 are proposed engineering and investigation stages, with a review before production changes.

## What must stay fixed

The snowpack determines when local liquid becomes available. Upstream water can affect ponding, infiltration and export. It cannot change the timing of the local supply. Test these quantities separately. A test requiring identical infiltration in the presence of real runon would reject a physically legitimate response.

At Blackwood 101 on January 2, 1997, the [cell 17 trace](d6_group/connection.csv) shows 97.290 mm of daily local input in both standard runs. A change in upstream connection shifted first-hour local intake from 4.162 to 17.906 mm even though no direct storm water crossed the face. The connected path used the local hourly winter release. The isolated path fitted a storm shape. A controlled local schedule reduced the difference between fallback peaks from 2.563 to 0.064 mm/h. The [one-day test](d6_group/clock.csv) produced an 8.791 mm/h peak with all eligible faces integrated. The [full-history experiment](d6_group/storm.csv) produced 5.445 mm/h and still had cycles. These values reproduce the problem. None is a calibration target.

There are three independent questions.

1. Does the forcing delivered to a surface cell depend on connectivity?
2. Can a newly calculated return change an interval that has already closed?
3. How much does the time between surface and soil exchanges affect storage, runoff and cost?

Answer them in that order. Do not change the winter schedule, soil clock and frost ordering in one comparison.

## Proposed stages

| Stage | Work | Evidence required to advance |
| --- | --- | --- |
| U1 · Record ownership and clocks | Trace one local release through interception, intake, soil, return, transit and export. Specify the geometry and ledgers below. Pin the two reference families. | Reproduce the D6 January 2 switch, the Cedar warm and winter controls, and a midnight handoff. Locate the first changed input, state or flux. |
| U2 · Separate local supply | Build a scratch replay that prepares one immutable local supply history for both connection states. Test the zero-flow limit below. Keep the historical standard output available. | Local supply and its energy tags agree bin by bin under changing upstream inputs. Explain any remaining jump in actual intake or export. Review the timing rule before extracting a solver. |
| U3 · Resume the distributed wave | Expose an interval operation over the existing surface state, hydraulic history and ordered arrivals. Use recorded soil replies. Keep current accepted surface steps. | Splitting and resuming at an existing hour boundary reproduces uninterrupted departures, interception, storage, intake and transit. A rejected trial changes no state or downstream output. |
| U4 · Connect integrated drainage | Use the D6 synchronized discharge calculation at the hourly exchange. Retain 1 m target soil spacing, eight 450 s analytical steps per hour and the current surface grid. Map accepted volumes between physical cells. | Close layer, cell, link, transit and hill ledgers. Test unequal areas and depths, ice, no room, direct flow, return alone and mixed arrivals. No completed-day iteration or duplicate debit. |
| U5 · Establish hourly parity | Compare the surface extraction against the shipped distributed calculation with its original soil law. Compare the integrated path against the archived distributed D6 experiment with the same soil law and timing. | Reproduce each respective reference, including event timing, ET, output attribution and deterministic repeats. Explain any precision changes with an independent calculation. Review cost before long profiles. |
| U6 · Measure exchange error | Compare 3,600, 1,800, 900 and 450 s exchanges with identical forcing, physical grids, 450 s drainage and unchanged daily processes. | Bound differences in event volumes, peaks, arrival time, storage, water partition and runtime. Retain hourly exchange unless its error changes an application decision. No user-facing interval selector. |
| U7 · Test frost ordering separately | At the selected exchange, compare the day-prepared frost calculation with hourly updates using the actual entering liquid and ice. Keep the accepted surface-only thaw assumption fixed. | Reconcile energy, phase changes, storage and timing. Repeat the Cedar thaw and rain-on-snow events and a warm negative control. Review before changing thermal feedback. |
| U8 · Decide the compatibility boundary | Review historical standard replay, the distributed candidate, supported decks, costs and downstream consumers. | Decide whether to keep standard for reproduction only or fund an interval-based equivalent-plane implementation with a demonstrated use case. Any production migration needs its own approval, compatibility tests and documentation. |

### U1–U2 · First experiment

Use the [D6 build and replay identities](d6_group/methods.md) at ef7d1509. Recover the full preceding history, retain the prepared morning state and save the exact local input, snow and frost state, canopy stores, upstream arrival bins and adjacent soil openings. Record gross winter release, interception, net local input, accepted infiltration, lateral transfer, exfiltration and direct export separately. The previous trace recorded local intake. It cannot by itself certify the new forcing contract.

- Replay Blackwood 101 cells 16–18 with fixed entering states. Vary direct inflow and upstream soil return independently. Start at zero, then use representable positive inputs and a decreasing sequence of pulses from the archived event scale. Check the actual value after volume-to-depth conversion. Include a positive pulse confined to the last hour. Check the upstream connection decision, the exact release vector and every preceding accepted flux.
- Include bare rain, rain on snow, melt alone, a dry release of canopy carry, retained surface water, saturated and frozen receivers, and simultaneous direct and return arrivals. Run pulses just before, on and just after a boundary, including midnight. A future pulse cannot change any earlier result. A zero-volume event must have no effect. Shrinking a pulse must not reschedule a finite amount of local water.
- Compare a prescribed local supply on the same state, a coupled one-day replay and a run from 1980 as separate experiments. Trace any difference back to the first affected hour. A hard-coded exception for exactly zero direct flow would leave the positive side of the switch untested.
- Keep the existing standard implementation available to demonstrate the failure. The new scheduler must pass by construction without accepting a mismatched return vector, increasing an iteration cap or disabling reconstruction across the hill. A persistent historical cycle is evidence to report. It need not be solved before U3.

### U3–U5 · Interval contract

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

### U6–U8 · Decision controls

Use [fixed development controls](controls.md#development-panel), including Cedar Kcb 0.80, Blackwood Kcb 0.95, Blackwood precipitation ×1.20, hourly Harder–Pomeroy at zero offset, single-layer snow and common thaw. Preserve the 28 fixed-grid reporting tests, 18 field layouts, real material changes and two unequal-depth controls. Apply the 0.1% ET screen only to equivalent regrouping.

Begin with Blackwood 101 January 1–2, 1997 and the wet 80 m Cedar plane. Include Cedar October 1994, March 2, 1997, February 24 and November 25, 1999, plus the January 25, 2002 high-cost plane case. Use the five paired field profiles and both planes before expanding coverage. Reproduce full histories through 2003 at Cedar and 2025 at Blackwood. Evaluate 1982–2002 and 1982–2025 respectively. Include a long-profile memory and CPU pilot before the rest of the development panel. Retain paired spatial refinement for flood and groundwater claims.

For U6, distribute the fixed hourly winter input by overlap and preserve intrahour rain timestamps. Clip active wave steps at exchange edges, including the half-minute offset of a 450 s exchange. Run an hourly-exchange control with the same extra surface cuts to distinguish wave stepping from coupling. Distinguish intake averaging, refresh of available room and timing of excess redistribution and return. If necessary, vary each separately using recorded fluxes. Compare common output windows, time to first return and volume centroid. The finer exchange estimates numerical sensitivity. Observational accuracy requires a separate test.

The [current driver](../../../src/continuous/driver.rs) calls hourly frost inside snow preparation and finishes the soil frost update before routing the day. Hourly forcing alone does not establish synchronized soil and thermal state. U5 preserves that ordering for comparison. U7 must test whether an hour can use information from a later thermal update. Keep that question separate from U2’s upstream connectivity test.

Retain strict conservation, nonnegative stocks, deterministic behavior and causality. Derive arithmetic bounds from the relevant scale, precision and operation count. Document timing errors, systematic pathway changes, sensitivity to spacing, runtime and peak memory independently. Stop at an unexplained ledger failure or a change in already accepted history. Hold calibration, disturbance, sediment qualification, watershed runs and production adoption for operator review.
