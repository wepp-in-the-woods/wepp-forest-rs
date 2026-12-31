# Synchronized openings and time of receipt

27 December 2026 UTC · [D5 plan](plan.md) · [Flux derivation](../d5_integrated/derivation.md)

## One spatial snapshot per soil interval

The D5c cascade can finish a day on one column before starting its neighbor. Reconstructing the lateral face also needs the next column’s opening liquid. That value depends on the water received at every preceding interval, including surface return.

[Generate a distributed-only driver](sync_build.py) from the half-metre D5c source. Keep the standard runner for paired checks. The driver specializes the two rainfed planes. It requires distributed hourly routing and excludes contour retries, irrigation, tile and nutrient feedback. The surface target, substeps per hour and treatment come from a scratch file beside the copied input. No production reader is involved.

1. Prepare every column with the existing daily routine. Start one suspended computation per column in the [day loop](schedule.rs). Run them on one thread, from divide to toe. Each advances the existing surface wave for one hour, copying new upstream departures into the next inlet queue. Preserve minute forcing, all accepted surface advances and their histories, continuous canopy bookkeeping and the interday transit.
2. At the [hour boundary](driver.rs), submit the wave intake and opening column. Wait for all columns. Build the same area, ice-adjusted limits, layer conductivities, geometry and split intake as D5c. Keep the liquid opening used by the frozen-receiver safeguard. Source rates are in m/h.
3. In the [soil sweep](sweep.rs), read the old left stock from a saved vector, the current stock from the column and the old right stock from the next column. Save the current opening before replacing it. This is equivalent to reading an immutable array at the start of each interval. Only the accepted lateral **inflow** from the left and downward inflow from above use current-interval results. Credit the actual m³ by depth overlap and receiver area. The last receiver layer gets unmatched depth. The toe exports the last donor volume.
4. Compute the original bottom-up throughflow allowance. Use the integrated correction only where geometry, area and layer laws agree on the full stencil. Use the cascade at edges and changes of properties. Check nominal kh Δt ≤ 1/2. Integrate one competing loss pair and accumulate the net change with compensation. Every column finishes this interval before the next starts.
5. On resuming, settle lateral draws and basal loss, redistribute excess and update the surface room. At the same timestamp queue direct discharge first, then soil return. The last hour still applies evaporation before redistribution. Its endpoint flows enter downstream transit at midnight. Close out the ordinary daily transfers and ledger in slope order. Standard retains its existing daily sequence and REAL handoffs.

An immediate face credit removes two round trips from D5c. The old code scaled the interval volumes to a rounded hourly total after solving the donor and subtracted incoming volume from combined supply to recover intake. Here the wave gives intake directly and the receiver takes each actual face volume. The [tests](tests.rs) compare the in-place sweep with separately stored openings for both methods at 8, 16, 32 and 120/h. A 200 m² donor also feeds a 100 m² receiver at 400, 970, 1600 and 1800 mm depth. Check dry receipt and [32 nearly full cases](receiver.csv) with and without ice below, at and above the D5c 10⁻⁶ m redistribution threshold. New credit cannot enlarge inherited excess.

## What is lost by averaging arrivals?

On each active branch D4 integrates constant total input through activation and outlet caps. Sending the integrated volume as a uniform rate can advance the first arrival during wetting and delay it in recession. This need not change the amount leaving the donor.

[Compare two columns](arrivals.rs) in mm with both coefficients 1/h, no binding caps and the receiver at field capacity. The wetting donor starts 0.5 mm below field capacity and receives 8 mm/h. At one hour, put A = 1 − 0.5/8 in hours. Donor and receiver mobile depths are 4(1 − exp(−2A)) and 2[1 − (1 + 2A) exp(−2A)] mm. In recession the donor starts with 4 mm and receives nothing. Its depth is 4 exp(−2t) and the receiver has 4t exp(−2t), with t in hours. Each column divides its total loss equally between the two outlets. These solutions give independent outlet and vertical totals.

The [alternative](halves.rs) estimates the same corrected lateral coefficient from the total arrival over the interval. Hold that coefficient fixed while integrating each half separately with its actual incoming volume. Each accepted half pays its own vertical and lateral losses. Only the two accepted departures pass downstream. This separates the timing of arrival from refreshing the stencil. Both tests have flat reconstruction, so this also checks ordinary time refinement.

| At 8/h | Uniform delivery | Two deliveries |
| --- | ---: | ---: |
| Wetting toe error, mm | +0.001498 | +0.000375 |
| Recession toe error, mm | −0.001413 | −0.000353 |
| Pulse centroid error, h at 0.5 m | +0.1843 | +0.1585 |
| Pulse variance, h² at 0.5 m | 6.226 | 5.983 |

[Pair errors](timing.csv) · [Pulse and fronts](shapes.csv) · [Uniform delivery baseline](../d5_integrated/transport.csv). Integrate pulse moments over each output bin, including its internal variance. For the split case the moments resolve the two halves while L1, cumulative differences and peak use whole bins.

**Reject the fixed-coefficient split.** With a ramp, one plateau requires two self-consistent inlet volumes. Solve both by iteration and check the residual. Repeat the [2,520 competition cases](halves.csv) with the original precision budget. All [18 inversions](violations.csv) occur at 8/h with vertical coefficient 20/h and vertical ceiling 100 mm/h. With a rising 1 mm contrast, 8 mm/h recharge and a deficit of 0.875 mm at the low end, the largest reversal is 0.000309 mm. Mass still closes. The bound on the original correction compared two trajectories under the same constant input. Two arrivals with the same total can differ in how much is available during early vertical drainage. That comparison no longer controls ordering. Full synchronized half-steps at 16/h pass the same ramp family. Retain the original bounded method with a fresh snapshot at every step.

## Recheck

From the repository root with the [project environment](../../../python.md), set `z=docs/work-packages/20261227_subsurface_hydrology/d5_sync` and use a fresh scratch directory. Run `.venv/bin/python -B "$z/timing.py" "$work"` to regenerate the two-delivery cases under `timing/`. The [builder](timing.py) uses the preceding integrated fixtures. For the actual driver run `.venv/bin/python -B "$z/sync_build.py" "$work" >"$work/build.log" 2>&1` then `bash "$z/tests.sh" "$work"`. The two tests exercise a private copy. Both passed. The tests and the four timing CSVs reproduced on repeat.
