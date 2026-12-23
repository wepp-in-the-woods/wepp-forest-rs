# S9–S12 · Blackwood flood performance and discharge attribution

**S12 handoff · December 23, 2026.** Start with the [three calibrated models](calibrated/three.html)
to compare observed and simulated streamflow. The [November–December report](drainage/drainage.html)
shows how 194 shallow hills supply much of the lateral flow.
The [conductivity comparison](drainage/conductivity/README.md)
separates the vertical and lateral effects of the 200 mm soil step.
Snow equations remain fixed. Continue with the [S13 snow investigation](../20261223_blackwood_snow/package.md).

## Interactive studies

| Question | Report | Methods and evidence |
| --- | --- | --- |
| How well do the three calibrated models fit daily flow? | [S12 · Discharge and sediment](calibrated/three.html) | [Run settings](calibrated/methods.md) · [Scores](calibrated/scores.csv) |
| Which profiles supply the winter excess? | [S12 · Lateral flow](drainage/drainage.html) | [Layer checks](drainage/methods.md) · [Donor volumes](drainage/donors.csv) |
| Which conductivity controls the response at 200 mm? | [S12 · Conductivity](drainage/conductivity/conductivity.html) | [Findings](drainage/conductivity/README.md) · [Controls](drainage/conductivity/methods.md) · [Outlet scores](drainage/conductivity/scores.csv) |
| How much does channel routing delay a flood? | [S9.1–2 · Routing](mc4/routing.html) | [Fixed inputs](mc4/README.md) · [Five floods](mc4/floods.csv) |
| How sensitive are flood crests to storm timing? | [S9.3 · Storm schedules](storm/storm.html) | [Experiment](storm/methods.md) · [All 60 cases](storm/metrics.csv) |
| Can the experimental resistance law give two solutions? | [S10 · Reynolds transition](reynolds/reynolds.html) | [Root checks](reynolds/README.md) · [Roots](reynolds/roots.csv) |
| Where did the original spring fit change? | [Spring discharge](spring/spring.html) | [Original inputs](spring/README.md) · [Scores](spring/summary.csv) |
| What changed with winter storm placement? | [Storm placement](winter-placement/placement.html) | [Controlled change](winter-placement/README.md) · [Scores](winter-placement/scores.csv) |
| What changed with the donor rule and anisotropy? | [Lateral sensitivity](lateral/lateral.html) | [Soil experiments](lateral/README.md) · [Scores](lateral/scores.csv) |
| How does the hourly correction affect storage? | [Hourly percolation](lateral/availability/availability.html) | [Methods](lateral/availability/methods.md) · [H572](lateral/availability/event.md) |
| How did the hourly trial compare with Fortran? | [Earlier calibrated pair](lateral/availability/calibrated.html) | [Calibration](lateral/availability/calibration.md) · [Scores](lateral/availability/calibrated-scores.csv) |

## Study sequence

The [April–July comparison](spring/README.md),
[winter storm placement trial](winter-placement/README.md) and
[lateral flow experiments](lateral/README.md) precede S9. The historical
donor rule explains about a quarter of the April–July NSE gap between
260430 and standard Rust. Both Rust modes conserve water across the
May 19, 2005 OFE transfers. Preserve the donor correction and original
calibration for attribution. Both Rust modes now use the
[hourly interior transfer correction](lateral/availability/adoption.md).
Keep the archived three-way comparison pinned to its original revisions.

The [S9 routing](mc4/README.md), [storm timing](storm/README.md) and
[S10 resistance](reynolds/README.md) studies are complete. Retain production
MC4 and Forest resistance. S11 restored the standard control. The
[three calibrated runs](calibrated/README.md) and [lateral flow study](drainage/README.md)
use the corrected model. The earlier two-model trial and original-weather
runs remain available for historical comparison.

**Decision.** Keep the existing conductivity and soil-file anisotropy.
The [internal adjustment](../../backlog/20261223-internal-anisotropy.md)
remains experimental. Review the earlier openWEPP snow studies before
defining any changes to seasonal water delivery.

## Comparison controls

Use the [11-OFE project](../20261222_s7_wave1/blackwood11.md)
`graceful-ratification` with 601 hills, 2,335 OFEs, 315 corrected-width
channels and outlet 916. Preserve the [S8 input and scoring conventions](../20261222_s8_blackwood/calibration/design.md).
Replay state from January 1980. Score every daily mean at USGS 10336660 in
1982–2025, with separate sensitivity checks for estimates and flagged
native dates. Keep full histories manual and diagnostic changes in scratch.

The original S11 and spring S12 comparison used `p100_t0`, hourly water balance,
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

### Reproducing the model revisions

The reports retain the actual study revisions. S9.3 used `41cb7ccf`,
S10 used `6fd8b4e6` and the calibrated S12 runs used `fd748085` before
the documentation branch was rebased. All three have the same Rust
sources, Cargo files, vendored code and examples as
[4587bff7](https://github.com/wepp-in-the-woods/wepp-forest-rs/tree/4587bff76786f90c2289cb1a80aa50fc3dafd5de).
Replay scripts use that shared commit so fresh checkouts can reproduce
the builds. Use the experimental harnesses linked above for the study-specific
changes.

## S9 · Flood performance

**S9.1 and S9.2 complete.** The [fixed pulse and five-flood replay](mc4/README.md)
reproduced the delay and recovered most of the roughness response.
The [offline comparison](mc4/routing.html) shows why routing alone cannot
resolve the flood errors. Keep the 60 s trial in scratch.

**S9.3 complete.** The [storm schedule replay](storm/README.md) crossed
three schedules and four routing choices on corrected R25 histories.
Station timing reduced pooled 48-hour RMSE from 27.38 to 20.30 m³/s
with production MC4. December 2005 accounted for 93% of the reduction
in squared error. The [interactive report](storm/storm.html) shows
why crest agreement can coexist with large weekly volume errors.

**Exit decision.** Keep production forcing and routing unchanged.
The 60 s volume calculation conserved water, cost about 4.4 times as
much in isolated replay and worsened pooled error on generated storms.
Before any future promotion test the
coupled model with both R3 sediment updates on each accepted water interval,
including class, source, substrate and connected-storm checks. Follow the
[existing runtime criteria](../../requirements/distributed-hydrology-performance.md#runtime)
for affected hillslope work and report watershed costs separately.
Keep empirical TOC multipliers and new sediment processes out of scope.

## S10 · Reynolds ambiguity

**Complete · experimental hold.** The [independent root checks](reynolds/README.md)
reproduced the H195 startup failure and both H1 OFE 2 solutions. H195
exhausted the clipped Newton steps. The existing cold retry recovers the
unique discharge. On H1 the jump in skin resistance admits two equilibria
between 4.380 and 5.457 mm. The [depth sweep](reynolds/reynolds.html)
shows why history selects different discharge and celerity at equal depth.
The original two starting guesses miss some cases with a second root.

Retain Forest resistance in S7. A defensible transition law requires
independent physical evidence and repeated fixed-depth, flood and runtime
comparisons. This finding concerns experimental skin resistance only.
The Yalin sediment calculation is separate.

## S11 · Restore the standard Rust control

**Complete.** The [pilot](standard-pilot.csv) compared the [released 1.3.3 hill binary](../../../release/records/wepp_forest_rs_261222.json)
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

## S12 · Discharge attribution

**Calibrated three-way comparison complete.** Use the [current report](calibrated/three.html)
and [run settings](calibrated/methods.md) for the November–December
investigation. All three use precipitation ×1.20, rain–snow threshold
−1.5 °C, Kcb 0.95 and the 10 → 25 anisotropy replacement. Rust at
`fd748085` includes the hourly correction in both modes. Keep the
earlier uncalibrated comparisons pinned for historical attribution.

### Original fit gap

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
- [November–December lateral flow](drainage/drainage.html) ·
  [Methods](drainage/methods.md) · [Volume partitions](drainage/volumes.csv) ·
  [Donor checks](drainage/donors.csv) ·
  [Anisotropy literature and depth calculation](drainage/literature.md).
  On dates outside the 20 largest
  observed weeks, 93–94% of net excess occurs within two days of
  modeled liquid input, counting the input day. The 194 shallow hills
  supply 62–65% of lateral delivery on those outside dates.
- The [200 mm controls](drainage/conductivity/README.md) isolate the
  lateral response. Lower vertical conductivity alone had little effect
  on winter excess. Reducing lateral conductivity improved daily NSE
  but worsened KGE and flood volumes. The [surface-referenced curve](drainage/conductivity/curve.md)
  remains a two-hill experiment.
- **Next.** Use the [openWEPP review and S13 controls](../20261223_blackwood_snow/package.md)
  to distinguish accumulation, depletion and liquid release from soil
  response. The conductivity tests do not establish that snow explains
  either seasonal discrepancy.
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

Keep [precipitation adjustment](../20261223_blackwood_snow/package.md#s15-precipitation-adjustment)
after fixed-input diagnosis. Retain the [channel
storage and release question](../20261222_s8_blackwood/calibration/README.md#sediment-after-discharge-selection)
and the South Fork Bull Run and Cedar observation inventories for later
work. Keep [new sediment processes](../../backlog/20261222-sediment-recovery.md)
separate. A06, the archive sweep and P181 remain held.
