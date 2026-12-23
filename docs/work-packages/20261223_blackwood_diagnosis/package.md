# S9–S12 · Blackwood flood performance and discharge attribution

**Planned · December 23, 2026.** Start with S9. The [S8 results](../20261222_s8_blackwood/calibration/README.md)
and the [standard solver pilot](standard-pilot.csv) are the starting evidence.
No new model change has been qualified.

**Decision to make** — Which changes improve flood timing at an acceptable
cost, and where did the uncalibrated daily fit diverge from 260430?

## Comparison controls

Use the [11-OFE project](../20261222_s7_wave1/blackwood11.md)
`graceful-ratification` with 601 hills, 2,335 OFEs, 315 corrected-width
channels and outlet 916. Preserve the [S8 input and scoring conventions](../20261222_s8_blackwood/calibration/design.md).
Replay state from January 1980. Score every daily mean at USGS 10336660 in
1982–2025, with separate sensitivity checks for estimates and flagged
native dates. Keep full histories manual and diagnostic changes in scratch.

For S11–S12 freeze the original `p100_t0` inputs, hourly water balance,
Forest resistance, 600 s routing and n = 0.040. Keep any S9 routing or
forcing change and S10 resistance treatment out of this comparison.
Preserve the historical 260430 record, including its [peak warnings](../20261222_s8_blackwood/paired.md#fortran-outlet-peak-warning)
and [H386 water balance finding](../20261222_s8_blackwood/calibration/january.md).

| Run | Purpose |
|---|---|
| WEPP Forest 260430 | Historical Fortran reference |
| S7 standard, `distributed_hydrology = false` | Rust port with the standard solver |
| S7 distributed, `distributed_hydrology = true` | Effect of enabling the distributed model, including its precision, transfer and erosion coupling changes |
| Released Rust 1.3.3, `65990305` | Unmodified verification reference for the standard path on successful hills |

Build one corrected Rust executable for the two S7 runs. Change only the
hillslope run-file switch, regenerate each set of passes and route each
independently with the same channel inputs. Keep output directories separate.
Do not maintain a patched 1.3.3 branch.

## S9 · Flood performance

**First experiment.** Reproduce the [isolated reach tests](../20261222_s8_blackwood/calibration/mc4/isolated/README.md)
for reach 759 at both roughnesses, keeping total length and pulse volume
fixed as the reach is subdivided. Use the 600 s control and 5 s reference
to evaluate an efficient conservative MC4 update. Check centroid lag,
peak, attenuation, channel stock and volume closure before using the gauge.

1. Reuse the [five MC4 windows](../20261222_s8_blackwood/calibration/mc4/README.md)
   with identical external inflows, initial states and requested exchanges.
   Vary only routing. Quantify short-reach delay and sensitivity to n.
2. Separately repeat the [storm timing comparison](../20261222_s8_blackwood/calibration/storm/README.md)
   on floods with adequate subdaily observations. Preserve each hill's
   daily depth. Compare generated and observed timing at fixed routing,
   then cross both schedules with the candidate router. Document gaps,
   clock alignment and proxy stations. Hold snow physics fixed.
3. Report crest magnitude and arrival, overnight flow, equivalent duration,
   subdaily RMSE, seven-day volume, and elapsed time against the same
   control. Show both misses and overpredictions. Distinguish convergence
   toward the fine routing solution from agreement with observations.

**Exit.** Retain or reject the update on numerical stability, conservation,
observed flood performance and measured cost. Before promotion test the
coupled model with both R3 sediment updates on each accepted water interval,
including class, source, substrate and connected-storm checks. Follow the
[existing runtime criteria](../../requirements/distributed-hydrology-performance.md#runtime)
for affected hillslope work and report watershed costs separately.
Keep empirical TOC multipliers and new sediment processes out of scope.

## S10 · Reynolds ambiguity

Reproduce the [two-root case](../20261222_s8_blackwood/calibration/enhanced/README.md#two-discharges-at-one-depth)
on H1 OFE 2 and the H195 startup failure in the isolated Enhanced WEPP
resistance kernel. Check both initial guesses, the independently bracketed
roots, and resistance and discharge just below, at and above Re = 1,000.
Trace the discontinuity to the source equations. Distinguish solver
convergence from a physically justified choice of branch.

**Exit.** Demonstrate a defensible, reproducible discharge and celerity
through the transition, or document why the formulation remains ambiguous
and keep it experimental. Repeat fixed-depth and flood comparisons for
any proposed remedy, including runtime. Retain Forest resistance in S7.
This question concerns the experimental hydraulic skin term, separate
from the Yalin sediment calculation. S11 can proceed even if S10 stays open.

## S11 · Restore the standard Rust control

The [pilot](standard-pilot.csv) compared the [released 1.3.3 hill binary](../../../release/records/wepp_forest_rs_261222.json)
with the S8 build at `260dc20c`. Both stopped on the same 11 hills at
the same year, Julian day, hour and OFE with sediment export without
flow. The largest difference in reported export was 1.51 × 10⁻¹³ kg/m.
H1, H98 and H195 produced byte-identical 46-year passes. Equivalence on
the other successful hills remains to be tested.

To reproduce the pilot, copy the [captured](../20261222_s8_blackwood/calibration/design.md#reproduction)
`final/p100_t0/runs` directory to scratch. Remove the
`distributed_hydrology = true` line from the copied hill controls so both
binaries read the standard deck. Run each binary's `write-pass` on
`p<ID>.run.toml` for each CSV row. Compare the SHA-256 of successful
stdout payloads and the reported operands and date on failure.

1. Start with H474, 1980 day 184, hour 9, OFE 6. Trace the last wet
   interval, water at the toe, routed load and class supply. Reproduce
   the first incorrect update with a bounded regression. Check the other
   ten failures for distinct mechanisms before generalizing the fix.
2. Correct the numerical handoff on the current standard path. Preserve
   WEPP relationships and existing mass checks. Check dry, just-wet
   and receding flow against independent supply and carrier constraints.
   Keep the experimental [H180 cancellation case](../20261222_s8_blackwood/calibration/enhanced/h180.md)
   separate unless the same mechanism is demonstrated.
3. Compare every one of the **590 previously successful hills** against
   unmodified 1.3.3. Compare pass bytes first. Decode any differences,
   identify the first divergent field, and quantify daily maxima and
   full-period totals. Verify distributed results against S8 as well.
   Record revisions, hashes, release builds, regression and workspace tests.

**Exit.** Complete 601 hills and the watershed in both Rust modes. Explain
all material changes from the release and the frozen S8 reference before
using the standard run to attribute the fit gap.

## S12 · Explain the uncalibrated fit gap

[Original inputs and scores](../20261222_s8_blackwood/calibration/scores.csv)
give daily NSE/KGE of 0.5775/0.5923 for 260430 and 0.5227/0.5614 for S7
distributed. The [archived daily series](../20261222_s8_blackwood/calibration/streamflow.html)
place 109.4% of the net increase in squared error in April–July. The
remaining months offset 9.4%. Compute this share by summing daily
squared error for S7 minus that for 260430 over the subset and dividing
by the same difference over all dates. The seasonal volume biases are
similar (−30.7% native, −29.7% distributed), while daily correlation
falls from 0.780 to 0.708. This locates a difference without identifying
its cause.

- Compare 260430 with standard Rust, then standard with distributed,
  then both endpoints. Calculate daily NSE, KGE and its components,
  volume bias and squared error contributions by season, year and event.
  Use one common observed calendar. Include favorable and unfavorable
  events, the April–July recession and the October 2021 reversal.
- Trace entering stores and forcing first. Follow surface and lateral
  delivery, groundwater, storage and recession through the hillslope
  passes, channel exchanges and outlet. Match OFE, year and Julian day.
  For the first unexplained divergence, replay identical inputs through
  the responsible routine and check conservation independently.
- Separate historical defects, compensating errors and changes to Rust
  behavior. Assess sediment through September 29, 1992 after discharge
  attribution. Keep the existing event windows and erosion laws.

**Exit.** Deliver a self-contained three-way comparison and a ranked
account of where skill was lost or gained, with reproducible dates,
units and both values for each contrast. Identify which corrections
are justified and which questions remain unresolved before recalibration.

## Deferred work

Revisit snow only after reviewing the discharge findings and the earlier
openWEPP snow work. Leave the scope undecided. Retain the [channel
storage and release question](../20261222_s8_blackwood/calibration/README.md#sediment-after-discharge-selection)
and the South Fork Bull Run and Cedar observation inventories for later
work. Keep [new sediment processes](../../backlog/20261222-sediment-recovery.md)
separate. A06, the archive sweep and P181 remain held.
