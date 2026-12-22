# Rectangular admission and propagation

Started 21 December 2026 at 41c1c933ea8d32832b0755044d054232cc6d2175
on feature/distributed-hillslope-hydrology. Follow the
[analytical front handoff](../20261221_front_exposure/decision.md#next-action).
Manual scratch only on the W06 f64 pin. Keep production, hourly toe return,
2A.4, A06 and the historical studies unchanged.

## Frozen design

Use the same 1641 dry profiles, day-one inputs and 600 s windows.
Cross 20, 40, 80, 160, 320 and 640 receiver strips with two nominal
Courant numbers, 3/4 and 3/8, based on plateau celerity. Leave stability
headroom below unity and halve the step for an independent clock check.
Split at release end and cutoff. Keep the short rectangle with sediment
and clear water, the quarter-duration challenge and long control.

1. Compare the prior right-end installments to imposing the integrated
   face flux in the upwind balance. With no first-cell loss, supplying
   the closing stock or the next opening may be algebraically identical.
   Check every step on all 20 section outlets and all terminal ledgers.
   Retain historical 64 Hz clocks and the separate instantaneous pulse
   as controls. A pulse has no finite plateau celerity.
2. To isolate propagation, impose the exact analytical outflow through
   the first strip, then the whole first physical section, then all
   strips. Keep the same local sediment update, admission, clock and
   mineral sources. These are diagnostic substitutions with known dry
   inflow. No production solver change.
3. Integrate section hydrograph errors over every accepted interval
   against the dry shock and recession. Check outlet history, front,
   exposure, potential, realized losses, class transport and stocks.
   Require relative water and source-class closure within 10⁻⁷, exact
   empty paths and unchanged history products. Check both clocks,
   changes upon doubling and every section's critical-shear switch.
   No field tolerance. Report unresolved tails. No freeze on unsupported
   timing or erosive decisions. Publish a single-file local comparison.
