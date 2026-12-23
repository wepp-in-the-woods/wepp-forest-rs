# Keep the mesh open and separate hydraulic accuracy from sediment accuracy

**Bounded study complete, 21 December 2026.** Retain W06 fixed 32 as the
engineering control. Limited reconstruction is worth pursuing on dry
fronts. It cannot yet support a choice of solver, spacing or physical
delivery law. All changes ran in scratch. Production and the default
selection are unchanged.

[Offline comparison](study.html) · [Frozen protocol](package.md) ·
[Equations, columns and replay](methods.md) · [Original study arc](../20261221_wave_propagation/study-arc.md)

## Which part of the wave matters?

The short 1641 inflow lets the trailing rarefaction catch the dry front
0.9203 m downslope, 10.990 s after onset. We separated the leading shock,
the cutoff of a wet reach and the combined pulse. These are controlled
inflows on a plane with known solutions. Each value is the mean of 20
station errors in interval volumes divided by the water supplied to that
test, at 640 cells and Courant number 0.375.

| Test | W06 upwind | Minmod MUSCL–Hancock |
|---|---:|---:|
| Sustained leading shock | 0.0672% | 0.0350% |
| Uniformly wet cutoff | 0.5473% | 0.0994% |
| Short pulse | 6.7398% | 1.6658% |
| Pulse contribution through the meeting | 0.9548% | 0.3606% |
| Pulse contribution after the meeting | 5.7851% | 1.3052% |

About 86% of the upwind pulse error accrues in intervals ending after
the meeting. This split locates the error in time. The three tests have
different water totals and observation times, so subtraction cannot
identify a pure interaction term. Aligning the cutoff with a clock edge
gave 6.7185% and 1.6418%. Halving the time step at fixed spacing raised
the unshifted errors to 7.5761% and 1.8480%. More frequent updates alone
will not recover the lost crest. [All clocks and grids](totals.csv)

The corrected openWEPP TVD–MacCormack equations in our constant-material
screen ran on all 18 wet cutoffs. Every one of the [90 dry starts](failures.csv)
requested an outgoing first-face transfer before that strip had opening
water. Positive final depth alone is insufficient for the existing
erosion and constituent update. This rejects that coupling under W06
arrival semantics. It does not establish a defect in openWEPP.

## Where water errors change erosion

The following quantities are unrestricted rill detachment potential in
kg. Compare the independent integral with the exact interval water at
each strip face, then replace only the water with the two routing
calculations. Same 640 cells and C = 0.375 throughout.

| Prescribed pulse | Continuous | Exact faces | Upwind | MUSCL | Sum of absolute section errors, upwind / MUSCL |
|---|---:|---:|---:|---:|---:|
| 1641 short | 0.336023 | 0.333948 | 0.297655 | 0.321742 | 0.038368 / 0.014281 |
| 925 one transit | 0.245946 | 0.245859 | 0.238203 | 0.244122 | 0.007743 / 0.001825 |
| 1143 one minute | 745.120 | 744.989 | 745.803 | 744.950 | 3.055 / 0.750 |

- **1641.** The ninth section, from 40 to 45% of the length, has
  16.16 mg of continuous potential and 12.36 mg sampled. Both numerical
  routes give zero. The more consequential error is the mass lost in
  the already active sections. Resolving one switch cannot fix the total.
- **925.** At 160 cells even the exact water misses all 12.55 mg of
  potential in section 18. At 640 its sampled potential is 11.65 mg.
  Here a change to the water solver alone cannot resolve the coarse
  sampling error. In the [historical event](../20261221_spatial_convergence/decision.md#consequential-cases)
  the grade changed the decision by 1.519 kg. That event has local
  generation. The imposed laboratory rate isolates sensitivity.
- **1143.** The small signed difference between continuous and upwind
  hides over 3 kg of absolute section differences. The receiver gets the
  same 13.387247 m³ over an assumed minute. This experiment cannot
  establish how long the actual return took.

[Continuous integrals](reference.csv) · [Section values, first wet
intervals, peaks, detachment and deposition](sections.csv)

### Transport reverses part of the ranking

At 160 cells on 1641, MUSCL gives 6.5845% hydrograph error, comparable
with upwind at 640. Its potential is still 281.899 g, below upwind's
297.655 g at 640. At 160 cells the paired clear and loaded calculations
took medians of 2.554 s for MUSCL and 2.530 s for upwind. These
[component measurements](component.csv) include the same erosion work.
A fourfold grid reduction based on hydrograph error alone would give
the wrong answer about erosion.

| Loaded 1641, 160 cells | Detached (g) | Deposited (g) | Exported (g) | Mobile at 600 s (g) |
|---|---:|---:|---:|---:|
| Exact faces | 321.256 | 39.107 | 936.690 | 4.361 |
| Upwind | 217.649 | 26.818 | 843.930 | 5.802 |
| MUSCL | 276.156 | 47.313 | 882.823 | 4.922 |

All receive 658.902 g. On clear water MUSCL deposited 10.288 g against
4.963 g with exact faces and 4.172 g with upwind. Even with exact faces,
loaded deposition at 20, 40, 80 and 160 cells was 12.72, 71.00, 57.64
and 39.11 g. The exact-face comparison isolates water propagation at
one resolution. Its deposition is still a discrete calculation.

Four [MUSCL runs](transport_failures.csv) uncovered an arithmetic limit.
The first failure on 1641, 40 cells, strip 16, at 9.550487411575487 s,
sent about 10⁻³²³ m³/s per rill to the depth iteration. Division by the
Chezy coefficient underflowed before the two-thirds power. A scratch
reordering, used only when the positive-flow expression rounded to
zero, recovered all four. All earlier successful class rows and water
results were unchanged. [Class balances](classes.csv) include these
reruns. The maximum relative class or total residual was 1.16 × 10⁻¹⁴
or less. The arithmetic change has no production approval.

## Does the same mechanism survive physical breaks?

The independent [Iwagaki calculation](cascade.csv) gave a Manning crest
of 0.00829137 m²/s over the quarter second ending at 24.75 s. The
[openWEPP characteristic calculation](https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/docs/work-packages/20260706-mofefid-d10b-gap005-source-authority-reconciliation-001/artifacts/iwagaki-case4-evidence.md)
reported 0.00829174 m²/s at 24.52 s on a different clock. The independent
Manning volume computation rose from 0.00658944 to 0.00816288 m²/s
from 20 to 640 cells per reach, C ≤ 0.75.

With the specified bare Forest resistance the plateau is much later and
flatter. The limiting peak is 0.000738329 m²/s, sustained approximately
217–265.5 s. A maximum timestamp inside this interval has little meaning.
On its own 3/2 reference the W06 hydrograph error fell from 9.141% to
0.225% over the same grids. The independent volume check gave 0.235%
at 640. A matched exponent **and** resistance are essential. Neither
calculation was calibrated against measured flume discharge. [Hydrographs](hydrographs.csv)

### Soil and cover interact with routing

In [1,800 cases](patches.csv) the largest relative water residual was
4.61 × 10⁻¹⁴. On sealed uniform 3.5% slopes at 16 cells per reach, the
vegetated outlet centroid lagged the bare one by 2.710 min at 15 L/min
and 1.881 min at 45 L/min. At 14% the differences fell to 1.704 and
1.174 min. The rectangular input can give nearly identical plateau
peaks despite meaningful travel differences. With dry soil, 3.5%
uniform grade and bare–rough–vegetated order, all 180 L of low runon
entered soil by the end. At 45 L/min about 170 of 540 L exited.

Changing from 8 to 16 cells per reach changed **0 of 600** runoff
presence decisions, 39 first wet minutes and 237 peak minutes including
floating-point differences on plateaus. The largest order effect on
volume was 5.03 L for dry, downslope-steepening 3.5% relief at 45 L/min.
The reversed order itself moved by 4.47 L on grid doubling. Treat the
ordering cautiously. [Matched contrasts](contrasts.csv)

Of 1,350 cases with mobile water, all passed the inertia screen and 63
fell below the conservative gravity screen of 5. The remaining 450 had
no mobile water for this comparison. A failed screen calls for checking
ponding and backwater before treating the kinematic approximation as
reliable. These tests do not simulate backwater.

## What the measurements can decide

The [USDA release](https://doi.org/10.15482/USDA.ADC/1504518) and
[Williams et al. methods](https://essd.copernicus.org/articles/12/1347/2020/essd-12-1347-2020.html)
supply an independent check on runon and sediment response. Of 209
eligible development plot-years, 176 cover eight common minutes. We
used all 209, including reported zero responses. Medians below are of
within-plot rates over the shortest common recorded window up to eight
minutes. Columns run in release order.

| Site | Plot-years | Runoff at 15 / 30 / 45 L/min (L/min) | Sediment at the same rates (g/min) |
|---|---:|---:|---:|
| Marking Corral | 89 | 1.99 / 14.20 / 27.96 | 1.75 / 21.64 / 56.34 |
| Onaqui | 120 | 2.74 / 12.77 / 27.82 | 10.67 / 69.20 / 143.28 |

Runoff increased strictly on 187 plots and sediment on 172. The
consecutive releases confound flow rate and prior wetting. At the
highest rate the two site medians for runoff nearly coincide while
sediment differs by about 2.5 times. Calibrating only on runoff would
leave a substantial ambiguity. [Observed integrations](paired.csv)

On the 48 and 45 plot-years with positive velocity and depth at both
15 and 45 L/min, the median ratio of high to low velocity divided by
the square root of the corresponding depth ratio was 1.696 and 1.697.
It exceeded one on 44 and 42 plots. A uniform fixed-alpha 3/2 sheet
would give one for colocated velocity and depth. Here the tracer
samples a 2 m path and rill depth samples a single cross-section.
Flow paths, width and rill count can also change. This identifies a
useful resistance test. It cannot identify new friction coefficients.

[Cross-sections and rain links](observations.csv) include 108 exact
bordered links to preceding large rain plots. Only 71 of those report
antecedent gravimetric moisture. The 101 unbordered cases lack this
rainfall treatment. Keep those strata separate. The [inventory](inventory.csv)
has 853 rill release groups versus the article's 838 and 30 unmatched
small-plot keys at Marking Corral. We did not infer missing identities.
Castlehead remains an inventory-only holdout. No field efficiency,
calibrated coefficient or independent forest validation is claimed.

**P11 remains unidentified.** The [known 35.145 L return](../20261221_front_exposure/decision.md#toe-return-has-no-identified-delivery-time)
admits 2.358 Pa at 3.663 s or 3.507 Pa at 1.832 s against 3 Pa.
Neither concentrated point releases nor [seepage observations on a
different hillslope](https://doi.org/10.1029/2020WR028959) give the
missing delivery history for that synthetic profile. Retain the
hour-close posting. Treat this erosion decision as unresolved.

## Can the control run within budget?

Two scratch changes skipped empty sediment work and reused identical
shear calculations. [Scored results](scores.csv) are paired wall-time
ratios against native hourly Forest. Repetitions and memory are in
[full workload](serial.csv) and [shared workload](common.csv).

| Deck | Plain Rust | Fixed 32 | With reuse |
|---|---:|---:|---:|
| 1 | 0.50× | 2.56× | 2.36× |
| 925 | 0.17× | 1.46× | 1.37× |
| 1641 | 0.74× | 3.25× | 3.16× |
| 1617 | 1.99× | 53.77× | 42.72× |
| 1660 | 1.87× | 57.97× | 47.58× |
| Median | 0.74× | 3.25× | 3.16× |
| Nearest-rank p95 | 1.99× | 57.97× | 47.58× |
| Worst pair | 2.00× | 60.16× | 47.64× |
| Pooled | 0.59× | 7.55× | 6.47× |

The 2× median goal and 4× deck limit both fail. Even without water
quality the two P11 ratios are 36.10× and 37.79× with reuse. Deck 1641
ranged from 3.10× to 4.75×. Its median paired speedup was 0.991×, so
the small difference in ratios is not evidence of a reliable speedup.
Median [reuse cost versus plain Rust](baseline.csv) was 8.03×.
Median speedup over the separate frozen Stage 1 series was 1.54×.
Peak reuse RSS was 92,536 KiB. Deck 1660 would still need an additional
11.90-fold speedup. The [earlier static comparison](../20261221_spatial_convergence/decision.md)
puts both P11 medians under 4× at 2 m, but takes 6.80× on deck 1 and
changes erosion decisions. Resolving the profile alone cost 16.88×
and 12.27× on P11. Neither is a defensible fallback.

Across 25,934 hill-days, selected and unselected clean products and
daily outputs matched their respective controls byte for byte. Observed
and clean selected reports also matched. All 13 [cuttings](harvest.csv)
matched. The [independent reconstruction](budgets.csv) reproduced the
W06 fixed-grid results exactly for 3,708 consecutive weeks including
partial weeks, 12 focal windows and eight full unions, for each of
seven balances. Maximum relative errors were 3.81 × 10⁻¹³ water,
4.75 × 10⁻¹⁵ by class and 1.28 × 10⁻¹⁵ total sediment or less. The
largest absolute [species residual](chemistry.csv) was 1.214 × 10⁻¹⁴ kg.
The bounds still flag 363 nonzero weeks per sediment quantity where
roundoff limits certification by a relative criterion alone. Retain
both the measured residual and the derived bound.

## Next decisions

1. **Prioritize contact and settling.** Use exact face water on 1641
   while splitting the erosion integration at wetting, critical shear
   and capacity changes. Measure deposited, suspended and exported mass
   independently. Require identical source budgets and retain the
   accepted water clock. Only then repeat with MUSCL, including the
   925 grade break, before considering a coupled solver change.
2. **Treat timing as a measurement problem.** To distinguish 1.832
   from 3.663 s, record synchronized direct runon, return discharge,
   saturation and tile or lateral drainage at subsecond resolution on a
   controlled donor and receiver. A new measured experiment can test
   a delivery law. It cannot reconstruct the unique history of P11.
3. **Reopen the cost design.** Profile active strip and source counts
   across the P11 recession. Test how much work can be shared by
   contiguous zero-flux cells and identical physical operands without
   changing one transfer. Any changed update frequency or numerical
   scheme needs its own accuracy and timing comparison.
4. Keep Castlehead and independent forest events reserved until the
   inputs and candidate are frozen. Require the existing [A06 gate](../20261221_hydrology_architecture/package.md#a06--final-verification-and-stop-held)
   before the full archive, H2637 or P181. The [scope exclusions](../20261221_distributed_hydrology/qualification.md)
   and default adoption remain separate.
