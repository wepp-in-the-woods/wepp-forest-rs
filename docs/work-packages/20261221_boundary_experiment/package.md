# Controlled boundary experiment

Started 21 December 2026 on feature/distributed-hillslope-hydrology
at c8e6db9d3a1898d9459396870d9cfc0a11b5d473. Follow the
[2A.3 handoff](../20261221_spatial_convergence/decision.md#next-discriminating-experiment).
Use the same W06 f64 pin, A05 inputs and physical budgets. Manual scratch
experiment only. Keep production, mesh selection, 2A.4 and A06 on hold.

## Protocol

1. Replay 1641 profile and 1617 fixed from day one. Capture each receiver
   just before the recorded peak arrival and reproduce its first step.
   Check reports against uninstrumented runs. No antecedent recomputation
   on the comparison meshes.
2. Give both volumes the same dry, impermeable receiving reach. Repeat
   with each real opening, room, cover, rain and friction. Duplicate
   piecewise constant opening depths and split suspended masses by area
   on each receiver doubling. Hold the sampled slope field and rill
   widths fixed. Isolate one arrival, keeping simultaneous background.
   Measure the background separately. Exclude subsequent upstream inputs.
3. Compare instantaneous admission to prescribed rectangular inflows over
   the direct packet's measured release interval and half and twice that
   interval. The return has no measured duration. All finite return
   treatments are laboratory inputs. Separately route a known inventory
   from a uniformly wet impermeable donor with zero head inflow. Cross
   donor and receiver doubling at fixed clock, then halve the clock.
   Compare donor recession with the analytical kinematic wave.
4. Preserve earliest contact. Credit finite inputs at right endpoints.
   Account for water and five mineral classes by source through transit,
   deposition, receiver storage and toe export, including a midnight
   crossing. Check budgets to 10⁻⁷ relative on nonzero physical scales
   and require exact zero on empty paths. Keep loads in flight at cutoff.
5. Compare the first minute on all grids. Test dry pulse depth proportional
   to N and Q proportional to N^(3/2). Check first-strip peaks, duration
   above local critical shear, exposed wetted area integrated over time,
   rill and interrill detachment, class deposition and export. Report
   exact switches, successive differences and reversals. Shrinking gaps
   support a trend only. No empirical materiality threshold or field
   timing is available. A threshold reversal or unsupported return
   timing precludes freezing a mesh.

Next action is to verify the two captures and run the crossed fixtures.
