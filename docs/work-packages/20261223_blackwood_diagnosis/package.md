# S9–S12 · Blackwood flood performance and discharge attribution

**Active · December 23, 2026.** The [April–July comparison](spring/README.md),
[winter storm placement trial](winter-placement/README.md) and
[lateral flow experiments](lateral/README.md) precede S9. The historical
donor rule explains about a quarter of the April–July NSE gap between
260430 and standard Rust. Both Rust modes conserve water across the
May 19, 2005 OFE transfers. Preserve the donor correction and original
calibration for attribution. Both Rust modes now use the
[hourly interior transfer correction](lateral/availability/adoption.md).
Keep the archived three-way comparison pinned to its original revisions.

Start S9 with isolated reach 759 and fixed inflow. Separate routing delay
from storm duration. Then resolve the S10 Reynolds ambiguity in scratch
or document the hold. Keep Forest resistance in S7. Continue S12 with
the original three routes and assess sediment after discharge attribution.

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

One corrected Rust executable runs both S7 modes. Only the hillslope
run-file switch changes. Each mode regenerates and routes its own passes
with identical channel inputs in a separate directory. Keep 1.3.3 unchanged.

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
from the Yalin sediment calculation.

## S11 · Restore the standard Rust control

The [pilot](standard-pilot.csv) compared the [released 1.3.3 hill binary](../../../release/records/wepp_forest_rs_261222.json)
with the S8 build at `260dc20c`. Both stopped on the same 11 hills at
the same year, Julian day, hour and OFE with sediment export without
flow. The largest difference in reported export was 1.51 × 10⁻¹³ kg/m.
The [correction and regression](spring/repair.md) at `535a3bf2` preserve
the full dry reach length in the standard XINFLO ratio. The [11 traces](spring/dry.csv)
all close with zero export. All 590 previously successful histories have
identical water and sediment delivery to 1.3.3. Only gross exchange
fields change on [16 hill-days](spring/changed.csv).

Both runs cover all 601 hills and outlet 916. See [run checks](spring/runs.csv),
[standard pass hashes](spring/standard-passes.csv) and [distributed pass hashes](spring/distributed-passes.csv).
The [H180 experimental cancellation case](../20261222_s8_blackwood/calibration/enhanced/h180.md)
remains separate.

## S12 · Explain the uncalibrated fit gap

**Seasonal attribution complete.** Standard Rust accounts for 94.5% of
the April–July increase in daily squared error against Fortran. The
[full comparison](spring/README.md) separates actual outlet results, water
delivered to channels and entering stocks. Follow up on the first
unexplained updates before recommending a model change.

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

The [winter comparison](winter-placement/placement.html) isolates the
defect correction for generated storms. Keeping the generated start
accounts for 30.47 mm of the 33.79 mm March 31 snow water difference
and 0.87 day of the 2.64-day April–July center shift from Fortran to
standard Rust. Keep the correction. The [release-note evidence](winter-placement/README.md#winter-storm-history-for-release-notes)
traces the rule to archived WEPP 2010.1 and separates the measured
Blackwood effect from the unknown original intent.
The [three-part review](winter-placement/review.md)
confirmed a separate temperature history leak in Forest. Both Rust modes
passed the matched controls. Keep Forest findings in its defect ledger.

- Use the [common daily calendar](spring/outlet.csv) to follow up on
  favorable and unfavorable events, including the October 2021 reversal.
- Investigate November–December peaks. In the [matched ratio-25 runs](lateral/availability/calibration.md)
  seasonal volume bias was +103.65% for Rust and +114.68% for 260430.
  Separate that volume error from daily and subdaily peak errors. Check
  the December 2005 and January 1997 floods against the fixed-weather
  histories at the same routing settings. Compare precipitation timing,
  opening snow water, rain and melt delivery, soil stocks and recession.
  Snow is a hypothesis. Keep the snow routines fixed during attribution.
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

## Release notes · How to interpret changes in model fit

The release notes must explain to end users how observed streamflow
extends parity testing. Running two model versions with identical inputs
shows where their predictions diverge. Comparing each with the same gauge
record helps identify which events, seasons and processes to investigate.
Unexpected gains and losses in NSE or KGE both warrant investigation.
Neither score alone establishes whether a process is represented correctly.

Use the [Blackwood winter timing experiment](winter-placement/README.md#winter-storm-history-for-release-notes)
to illustrate how errors can offset one another. Shifting storms earlier
partly masked a seasonal delay. Preserving the generated start reduced
April–July daily NSE from 0.4151 to 0.3693 while improving volume bias
from −31.4% to −29.7%. Explain how the receiving-hour check verified the
correction independently of the scores. Advise users to recheck parameters
calibrated on earlier versions because those values may have compensated
for a defect. Distinguish fixed-input comparisons from results after
recalibration.

## Deferred work

Revisit snow only after reviewing the discharge findings and the earlier
openWEPP snow work. Leave the scope undecided. Retain the [channel
storage and release question](../20261222_s8_blackwood/calibration/README.md#sediment-after-discharge-selection)
and the South Fork Bull Run and Cedar observation inventories for later
work. Keep [new sediment processes](../../backlog/20261222-sediment-recovery.md)
separate. A06, the archive sweep and P181 remain held.
