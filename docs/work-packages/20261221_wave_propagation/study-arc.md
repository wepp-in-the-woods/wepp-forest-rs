# A study path for conservative hillslope routing and erosion

**Proposed 21 December 2026 at 0c359034.** Keep the
[mesh hold](decision.md) and the [campaign boundaries](../../../ROADMAP.md).
This is a research design. It leaves the selected trial, production defaults
and pending authorizations unchanged.

The best prospect is to **establish what water arrives, verify how it
travels, and measure how much erosive contact it causes**. Keep those
questions independently testable. An outlet hydrograph alone cannot
distinguish errors in inflow duration, infiltration, resistance and numerical
spreading. A small water residual cannot establish any of them.

The working candidate retains local soil and management ownership, one
conservative water history in f64, physical breaks in slope and cover,
and the existing sparse records for sediment and water quality. Separate
physical OFE boundaries from numerical subdivision. For direct flow, test
whether preserving the donor's measured release interval in a controlled
receiver test resolves a consequential timing error. Conserve
volume and source identity on the accepted clock, with no early receipt.
For soil return, the hourly budget alone supplies no such interval.

## What the paper contributes

[Papanicolaou et al. (2018)](https://agupubs.onlinelibrary.wiley.com/doi/10.1002/2017WR021109)
combine a cascade of overland flow elements (OFEs), local rainfall excess,
time-varying resistance and a shock-capturing TVD–MacCormack solution.
Sections 2–3 give us three useful controls.

- **Curvature.** The impermeable Iwagaki flume has three 8 m reaches,
  successively gentler slopes and ten seconds of lateral supply. The
  steep rise near 23 s tests whether faster water catches the front.
  This is a useful check on interfaces, timing and peak attenuation.
- **Heterogeneous resistance.** The 8 August 2010 Iowa storm crossed
  contrasting slopes and three vegetated strips. The two modeled
  hydrographs in Figure 5 differ in several respects at once. The
  reported peak discrepancy cannot tell us how much a new solver,
  different infiltration or variable friction would recover in Forest.
- **Interactions.** Figures 6–10 motivate crossing storm magnitude,
  slope, profile shape and cover. Test where resistance matters most
  and where its influence diminishes. Their stream-power transition
  depends on the setting. It supplies neither a universal mesh rule
  nor a critical shear threshold for erosion.

### A check on the supplied data

I inspected the local PDF and the section 3.1 and 3.2 inputs and workbooks
in the accompanying supplement. Figure 4 contains original and enhanced
model traces. Keep the publication's efficiencies against measurements
separate from any comparison to those traces. Figure 5 has a distinct
observation column. The following numbers are my calculations from
`Figure_5.xlsx`, sheet `Results`, using only the common 0.4800–1.7429 h
window. These are published series, with no new Forest simulations.

| Series | Peak on its own timestamps (L/s/ha) | Peak time (min) | Peak sampled at observation times (L/s/ha) | Window runoff (mm) |
| --- | ---: | ---: | ---: | ---: |
| Observed, 13 points | 105.79 | 42.09 | 105.79 | 16.10 |
| Enhanced WEPP | 111.44 | 41.00 | 110.66 | 16.39 |
| Original WEPP | 43.54 | 37.50 | 43.54 | 15.14 |

Use columns A/B, F/G and K/L in hours and L/s/ha. Interpolate linearly
at the window ends and at the 13 observation times. For window depth use
all original points inside the window and trapezoidal integration in
hours multiplied by 0.36. Neither tail is extrapolated. The original WEPP
peak is about 59% below the observed maximum on these series. The
paper describes a deficit of about 65%. Keep the distinction visible.
The 13 plotted points cannot resolve a seconds-scale arrival. The
[original field study](https://doi.org/10.2134/jeq2011.0473) reports
five-minute stage logging and shows multiple catchments. Confirm the
catchment, rainfall clock, initial moisture and measurement uncertainty
before scoring a reproduction. The section 3.2 profile ends at 251 m,
while the workbook's enhanced discharge conversion implies 250 m.
Use the supplied area-normalized series for this comparison.

## Study sequence and decisions

### 1. Set decision criteria and secure field evidence now

Keep [DH-01 through DH-06](../../requirements/distributed-hydrology.md)
and the [performance requirements](../../requirements/distributed-hydrology-performance.md)
as the acceptance contract. Use corrected W06 `71619520` with fixed 32 as
the reproducible control. Before comparing candidates, specify the physical
section, sampling interval, source, decision and uncertainty for every
metric. Report exact wet/dry, critical shear, detachment, peak-bin and
management switches alongside affected area, duration and mass. A tiny
switch remains visible. An unresolved consequential switch blocks selection.
Where measurements cannot support a tolerance, state what remains unknown.

Start two independent evidence searches alongside the numerical work.

- **Return timing.** Obtain synchronized toe discharge, direct runon,
  water-table or saturation state and tile or lateral drainage through
  rise and fall. A controlled saturated donor draining to a monitored
  receiver would separate surface supply from return. Require temporal
  resolution sufficient to distinguish the competing durations. The
  [P11 reconstruction](../20261221_front_exposure/decision.md#toe-return-has-no-identified-delivery-time)
  permits 2.358 or 3.507 Pa at the same delivered volume against 3 Pa.
  The synthetic profile has no measured release curve. Keep hour-close
  posting and cause-specific transit. If the admissible histories straddle
  onset, report the range and leave that prediction unqualified. A finite
  delivery law would need evidence and a separate physical decision.
- **Runon, resistance and sediment.** Screen the
  [SageSTEP experiments](https://essd.copernicus.org/articles/12/1347/2020/essd-12-1347-2020.html)
  for paired rain and controlled flow, cover, velocity, wetted width,
  runoff and sediment. Preserve prewetting and the consecutive 15, 30
  and 45 L/min releases. Compare at the actual collection intervals and
  respect the point inlet geometry. Use suitable plots to test infiltration
  and integrated sediment response. Their minute-scale samples cannot
  supply a P11 toe clock. Reserve entire sites or treatments and independent
  forest events for confirmation before model choices are made.

### 2. Finish the shock and recession test, then stop refining blindly

Run the [next experiment](decision.md#next-decision) first. Hold the
plateau until the shock exits. In a separate uniformly wet run shut the
inlet off. Finally reunite the two waves in the short 1641 rectangle.
Keep both Courant numbers, six grids, clock-edge and interior cutoffs,
and the 20 physical stations. Add fixed-spacing time refinement. Track
first arrival bounds, early volume, peak, recession and excess shear
before and after the predicted meeting at 0.9203 m. Compare the error of
each isolated wave with the error that first appears after they meet.

Then use Iwagaki to test the same mechanism on a slope cascade. Keep
the [independent openWEPP reference](https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/docs/work-packages/20260706-mofefid-d10b-gap005-source-authority-reconciliation-001/artifacts/iwagaki-case4-evidence.md)
under its Manning exponent 5/3 separate from the Forest 3/2 law.
Build the matching 3/2 reference with characteristics and independently
refined conservative volumes. Test physical slope breaks separately
from subdivision of a uniform surface. Reject negative depths, spurious
waves, double entry or unmatched face volumes.

### 3. Locate the error in the erosion calculation

On each controlled release compare three estimates of unrestricted
detachment potential, integrating Kr times positive excess shear over
wetted area and time.

1. Integrate the analytical solution continuously.
2. Sample exact face volumes on the candidate grid and accepted clock.
3. Feed the same erosion calculation the routed volumes.

The first difference measures sampling, the second propagation. Repeat
with clear and loaded water, then enable transport limits, deposition
and five-class export. On [1641 at 640 cells and C = 0.375](../20261221_boundary_admission/decision.md)
the sequence is **336.023 → 333.948 → 297.655 g**. Propagation dominates
that potential gap. Even exact face water left deposition sensitive to
the clock. Apply this decomposition to the 925 grade break and 1143
return event using prescribed, finite-duration controls on their
geometries. Keep the historical event replays separate. An instantaneous
volume in one dry cell makes its initial discharge grow as Δx^(-3/2).
With that boundary condition, no ordinary mesh refinement can produce a
finite limiting instantaneous discharge. Measure downstream exposure and
integrated loads over fixed physical sections as well as the local extreme.

If sampling dominates, test integration across actual slope segments
and threshold crossings while preserving one accepted flux history.
If propagation dominates at every affordable resolution, document the
failure of fixed-law upwind and seek a **separate solver comparison
decision**. Compare conservative limited reconstruction and the corrected
openWEPP TVD–MacCormack approach at equal error and equal end-to-end
cost. Review [the limiter discrepancy in equation 11c](https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/docs/work-packages/20260706-mofefid-d10b-gap005-source-authority-reconciliation-001/artifacts/limiter-adjudication-evidence.md)
and [boundary flux accounting](../20261221_distributed_hydrology/investigation.md#why-the-numerical-method-matters)
first. The present campaign has no authorization for that comparison.

### 4. Test the physics one change at a time

Keep existing Forest inputs, friction, local Green–Ampt entry, depression
storage, reinfiltration, soil and winter clocks in the qualifying path.
Cross bare, rough and vegetated surfaces with low and high supply,
gentle and steep grades, uniform and curved profiles and contrasting
antecedent moisture. Include disconnected, fully absorbing and transmitting
receivers. Hold total length, relief and cover fractions fixed when
reordering patches. Check the paper's kinematic-wave assumptions for each
regime. Flag evidence for ponding or backwater outside those assumptions.

First prescribe measured inflow or excess and test travel. Then restore
local rainfall, soil exchange and runon losses and test generation.
If independent observations still show a repeatable cover-dependent
timing error larger than numerical and input uncertainty, propose a
separate experiment varying spatial resistance and then depth-dependent
resistance at fixed numerics. Repeat the combined case to test interaction.
Require measured or independently supported coefficients and regime
bounds. Forest's aggregate friction cannot determine the five additional
[Lane D inputs](../../backlog/20261215-lane-d-multi-ofe-surface-routing.md).
Changing runon reinfiltration is a different physical hypothesis.

### 5. Establish a cost path before freezing a mesh

Use the [existing cost and work counts](../20261221_spatial_convergence/decision.md)
to reject strategies that depend on refining every OFE equally. Fixed
32 on the P11 pair would need about **14×** speedup just to reach the
4× limit. Uniform 2 m brought both P11 medians below 4× but cost 6.80×
on the agricultural deck. No tested grid meets all prediction and cost
requirements.

For subsequent authorized engineering, profile CFL cuts, arrival
splits, soil work, mineral and species histories and output separately.
First measure byte-preserving savings with fixed geometry. Retain sparse
histories and reusable storage. Compare the least expensive static
spacing supported by the mechanism tests with a rule that resolves
physical breaks. Require matched face, room and constituent inventories
and check count transitions. Reject coarsening that suppresses a physical
switch. A change of numerical method or mesh architecture needs its own
validation and cannot be counted as a byte-preserving speedup.

### 6. Qualify the complete model

| Gate | Evidence before moving on |
| --- | --- |
| Conservation | Independently reconstruct surface, soil, transit, ice, pending supply, bed, source and species stocks. Require ≤10⁻⁷ event error for water, each of five sediment classes and total sediment. Retain derived absolute bounds at zero, local checks, partial weeks, event windows and full unions. No compensating fluxes or tail cuts. |
| Prediction | Repeat the eight bounded histories from day one. Cover agriculture and harvest on 1, erosion onset on 925, deposition on 1641, P11 tile and water quality on 1617/1660, winter and return on 459/485 and peak location and export on 1143. Check timing, exposure, generation, deposition, source and terminal loads. These decks have already been examined. Confirm on previously reserved data as well. |
| Compatibility | One accepted history drives erosion, solutes, attached loads, hourly peaks, 600 s bins and pass reception. Check 1–40 subdivisions, 19 unequal widths, late packets, midnight and year rollover, dry deposition and final inventory. Require clean versus observed product parity and unchanged unselected outputs, management, groundwater and channel behavior. |
| Runtime | Reuse the five scored decks, one pinned worker, locked release, warm-up and three alternating pairs versus native hourly Forest. Target median ≤2× and each deck ≤4× with all consumers. Keep plain Rust and Stage 1 comparisons, paired variation, p95, pooled, worst, CPU and RSS visible. No incomplete histories. |
| Broader use | Only after a frozen candidate and separate A06 authorization, run the [full matrix](../20261221_hydrology_architecture/package.md#a06--final-verification-and-stop-held) including the archive and complete H2637 and P181 histories. Resolve [explicit exclusions](../20261221_distributed_hydrology/qualification.md) including daily, irrigation, furrow and contour retry before general rollout. Verify gauged runoff and comparable sediment fractions on independent events, separating hillslope, pass and channel effects. Default adoption remains separate. |

**Decision rule.** If known inputs fail on an impermeable plane, fix the
numerical or sampling problem first. If results depend on an unmeasured
source history, seek that evidence before claiming local accuracy.
If known-input routing passes and cover effects persist in held-out
measurements, revisit resistance. If the supported model misses the
runtime budget, keep the physical result and reopen the architecture.
