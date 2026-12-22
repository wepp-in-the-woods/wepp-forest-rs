# RILL1D and the fate of sediment between pulses

**Technical review · 22 December 2026 · WEPP Forest distributed hillslope study**

A. N. Papanicolaou, J. T. Sanford, D. C. Dermisis and G. A. Mancilla
(2010), [A 1-D morphodynamic model for rill erosion](https://doi.org/10.1029/2009WR008486),
*Water Resources Research* 46, W09541. Equation, figure, table and
paragraph numbers below refer to the supplied 26-page article.

## 1. Judgment

**Borrow the active layer and the hydraulic tests. Keep the transient
Forest sediment balance.** RILL1D's strongest contribution is a way to
ask where a rill scours when width and bed relief push shallow flow
through critical depth. Its sediment evidence supports a narrower claim.
A site-specific choice of soil strength can bring several end-of-run
outlet rates close to measurements. The paper leaves the rate at which
resting sediment returns to moving water unresolved.

The distinction matters here. In our short-gap 1641 experiment, four
ways of retaining or releasing sediment produced identical cumulative
outlet histories on all 17,408 steps at 512 strips. Their peak internal
particle-to-water volume ratios ranged from 0.0355 to about 286,000.
Internal stocks separated cases that outlet sampling could not distinguish.
This review recommends **a finite, tagged surface inventory and a
release test under sustained flow before changing hydraulics or choosing
a mesh**. The particle residence problem the authors identify in
paragraph 86 is precisely where a binary wetting rule failed in our trials.

| Question | Assessment | Consequence for Forest |
|---|---|---|
| Can a 1-D model locate abrupt hydraulic transitions? | Credible in the tested steady channels. Performance declines in recirculating pools. | Retain the benchmark shapes for a separate momentum solver study. |
| Is the printed scheme reproducible as written? | Several consequential terms need clarification. | Establish analytical balances before numerical translation. |
| Does the evidence identify a transferable sediment law? | Weak. Strength was selected against observed outlet rates and only two incised rills were used. | Freeze independent soil properties when testing transfer. |
| Does it resolve wetting, drying and remobilization? | No direct test. Hydraulic storage is transient, sediment continuity is steady. | Track finite sediment residence and test sequential pulses. |
| Does it select a production grid? | No. Resolution, geometry, local flow error and soil strength interact. | Keep the mesh hold and the existing cost gates. |

**Scope of verification.** I inspected the equations as rendered in the
PDF, reconstructed hydraulic controls, recomputed errors from the printed
rates and checked the exchange algebra. I compared the formulation with
the pinned Forest laboratory and primary sources cited below. I did not
have the authors' executable, exact input decks or raw observations.
Findings about printed equations therefore establish reproducibility
problems. They cannot establish what the Fortran executed.

## 2. Physical model and scope

The model resolves a *single incised rill*. Its water state consists
of cross-sectional area A and discharge Q. The section can vary with
distance and depth. Its width profile is fixed through time, while bed
elevation and the composition of an exchangeable bed layer evolve.
The routing sequence is hydraulics, sediment exchange, bed update,
then the next time step. This lets bed relief feed back on velocity
and shear. Figure 3 separates moving water, an active layer and an
effectively unlimited parent layer.

Paragraphs 11–21 assume predominantly downstream flow, hydrostatic
pressure, a unit momentum coefficient, dominant bed friction, saturated
soil, weak sediment transport and slow bed evolution. There is no lateral
interrill contribution to water or sediment and no rain splash in the
tests. A saturated-soil assumption alone does not establish negligible
free-surface tension at a thin advancing edge. The equations give no
infiltration, depression capture, soil return or wet-front treatment.
The paper highlights residue, freeze–thaw, seepage, turbulence and
upscaling as open issues in paragraphs 88–92.

**Where momentum is worth testing.** A kinematic flux determined by
local depth and grade cannot carry an upstream pressure signal from a
tailwater control. A momentum equation can distinguish subcritical
backwater, critical controls and supercritical reaches, and connect them
by a jump. That difference matters where a width constriction or pool
changes the duration of shear above threshold. It does not by itself
explain transport of mineral when mobile water vanishes. Even a good
depth average cannot represent a negative near-bed velocity and positive
surface velocity at the same section.

The [2018 hillslope paper](https://doi.org/10.1002/2017WR021109)
addresses a different scale. Its OFE cascade, lateral supply and variable
resistance are useful to the storm-routing problem. The 2010 work
addresses local pressure, inertia and bed change. A shared MacCormack
family name does not make their governing equations interchangeable.

## 3. Hydraulic formulation and numerical audit

### Continuous balance

In equations 1–5, the water flux is Q, the momentum flux is Q²/A + g I₁
and the momentum source is g I₂ + g A(S₀ − S_f). I₁ integrates hydrostatic
pressure across the section. I₂ accounts for longitudinal change of
section width at fixed height above the bed. For a rectangular section
of width B and depth H these reduce to B H²/2 and H² Bₓ/2.
The width terms cancel in the smooth momentum balance, leaving the
pressure gradient g A Hₓ. With S₀ = −zₓ, zero flow and a horizontal
surface H + z are an equilibrium even when B changes. This is an
excellent test of a numerical implementation.

Equations 19–21 use Manning resistance with the sign of discharge in
the momentum sink and Darcy–Weisbach stress magnitude for erosion.
Reading equation 21 as √(8/f) = R^(1/6)/(n√g) makes the stress
ρg n² u²/R^(1/3), consistent with ρg R |S_f| for matching hydraulic
states. R here denotes hydraulic radius. Turning total resistance into
grain stress in a rough vegetated rill still requires a defensible skin
friction partition. A form loss at a step need not detach soil as if
the entire loss acted on grain surfaces.

### Discretization

Equations 6–18 combine forward prediction, backward correction and
averaging with a characteristic dissipation term. Interface speeds
use square-root area weighting of velocity and c = √(g A/σ), where
σ is top width. The two waves propagate at u ± c. An entropy correction
modifies very small eigenvalue magnitudes, and a limited ratio of
neighboring wave amplitudes damps sharp gradients. The use of
water-surface elevation in the dissipation term follows
[Tseng (2003)](https://doi.org/10.1002/fld.605). A bed step beneath
flat water should not look like a free-surface shock.

The nominal Courant bound is Δt (|u| + c)/Δx ≤ 1. Paragraph 34
recognizes that strong source terms can require smaller steps. A
wave-speed bound alone supplies no guarantee of nonnegative depth,
friction stability, exact still water, or accuracy at a jump. Second
order in smooth flow needs an observed order test. The fixed-bed
plots do not establish that order for the coupled problem.

### A counterexample to a literal implementation

Take a unit-width, frictionless, motionless rectangle with depths
1.0, 1.0, 0.9 m from left to right and adjust bed elevations so all
three water surfaces coincide. Let Δx = 1 m and Δt = 0.1 s. With the
cell area in the expanded predictor on page 4 and the forward bed slope
in equation 19a, the middle predictor gives

```text
Q* = (g B Δt / Δx) [Hᵢ ΔH − (Hᵢ₊₁² − Hᵢ²)/2]
   = −g B Δt (ΔH)² / (2 Δx)
   = −0.004905 m³/s
```

The left predictor gives zero. With the interface jump in equation 17
evaluated on the old state and zero jump mapped to zero dissipation,
the averaged area update changes the middle cell by **+0.00024525 m²**
in one step at Courant 0.313. This demonstrates a local equilibrium defect.
A global volume budget would require both boundary fluxes. Using the adjacent mean depth
in the bed term cancels this specific rectangular predictor residual.
Arbitrary geometry needs a matching pressure and geometry discretization
at both stages. Verify the whole update with a still pool and with width
and bed varying together. The paper could have used additional averaging
or different stage states in code.

### Other details needed to reproduce the solver

| Location | Issue | Decisive check |
|---|---|---|
| 8–17 | Equation 17 projects jumps in surface elevation and Hu. These are depth and unit discharge. Equations 8 and 13 update A and Q. With dimensional width the correction is short one length factor unless a conversion is implicit. | Double rectangular width and total Q together. Depth and velocity should be invariant in a frictionless prismatic case. Then test varying width, where constant Q can coexist with changing Hu. |
| 14–18 | Zero wave amplitudes make the limiter ratio undefined. Dry interfaces also make Q/√A, 1/c and friction problematic. | Specify zero-wave limits, positivity, entropy treatment at sonic points and admissible dry states. Never divide by a vanishing depth to assign release. |
| 6–8, 19 | The interface friction averages, the time level of the correction, boundary stencils and the stopping criterion for steady runs are incompletely specified. | Record both stages, numerical boundary fluxes and global residuals, and repeat with smaller time steps. |
| 55–64 | The paper lists imposed boundary values without the characteristic enforcement details. A subcritical inlet normally admits one incoming wave, a supercritical inlet two. A supercritical exit supplies no incoming wave. | Distinguish imposed data from reference depths and initial conditions, especially in tests 2b and 3. Check boundary sensitivity. |

A conservative flux difference can telescope globally while a plotted
cell discharge oscillates locally. The converse also matters. A flat
steady discharge plot cannot certify cumulative mass conservation across
a storm. Report both pointwise steady discharge errors and the integrated
balance using actual boundary fluxes and storage changes.

## 4. What the hydraulic benchmarks establish

I used g = 9.81 m/s², q = Q/B, specific energy E = H + q²/(2gH²)
and critical depth Hc = (q²/g)^(1/3) for the rectangular checks.
I solved the idealized controls independently of the paper's scheme.

| Test | Independent check or reported comparison | Assessment |
|---|---|---|
| 1 · horizontal flume | From Table 1 the five inlet Froude numbers are 6.94, 6.71, 5.71, 4.21 and 2.30. Figure 5 gives 7.00, 6.65, 5.74, 4.23 and 2.30. | The differences are consistent with rounding depths to millimetres. The authors report jump locations within 0.20 m. Endpoint depths span a frictional reach, so a single conjugate-depth calculation cannot verify those positions. |
| 2a · subcritical hump | Equation 42 gives a 0.20 m crest. For q = 4.42 m²/s and 2.00 m tail depth, the subcritical crest depth is 1.70735 m, surface 1.90735 m and Fr 0.633. | Consistent with Figure 6. Its plotted agreement cannot independently substantiate exactly zero numerical error. |
| 2b · transcritical hump | Equation 43 gives a 4.75 m crest. At q = 20 m²/s the critical depth is 3.44189 m. The smooth branches yield 9.69598 m upstream and 1.56253 m downstream. | Matches Figure 7 at plot precision. The printed 1.56 m tail depth is rounded by 2.53 mm, already larger than a 0.01% relative depth tolerance. Exact inputs and error norms are needed. |
| 3 · constriction | Treat the missing coordinate in the cosine of equation 44 as x − 250, consistent with the stated support and Figure 8. The throat is 3.587 m wide. The reconstructed jump is at 331.40 m. | Strong qualitative agreement. The reconstruction below is conditional on critical control. The published maximum surface and discharge discrepancies are below 3% and 1% respectively. |
| 4a · irregular channel | A 1,600 m channel at 8 m spacing is compared with Tseng's numerical example. Reported mean discharge error is below 0.3%. | Useful solver comparison. It provides no direct observed sediment or shallow rill exchange test. |
| 4b · fixed rill | The 1.8 m resin-fixed flume uses measured geometry and approximately 0.001 m³/s. Sections 3.1.5–6 compare 80 with 400 cells. | This is the most relevant hydraulic stress test and the strongest warning against using surface elevation alone. |

For test 3, critical flow in the throat implies total head 2.203268 m.
The printed upstream depth and discharge imply 2.203874 m, a 0.606 mm
difference. I used the throat control, which implies an inlet depth
of 1.99924 m. On the expanding branch I solved for the position where
the local supercritical flow's conjugate depth gives the downstream
head set by 1.87 m at width 5 m. The jump connects 0.90212 and
1.76222 m, conserves specific force at that section and loses 0.10006 m
of head. This reproduces the plotted feature without fitting position.

<!-- JUMP_VIEW -->

For test 4b the two grids give similar surface profiles. At 80 cells
the reported discharge deviations near pool brinks reach 10–40%.
Even at 400 cells the three jump locations average about 13% deviation.
The authors report depth errors up to about 8% over steps and 18% in
pools, with velocity errors of 10–40% in pools. Figure 11 shows measured
velocity reversals where the calculation remains positive. A simple
average of near-bed and surface measurements is also an imperfect
proxy for a section mean in a recirculating pool. Percentage errors
near zero velocity are hard to interpret. Signed velocity and jump
location are more informative there.

Table A1 lists 18 elevations. Eighteen sections at 0.1 m spacing span
17 intervals or 1.7 m between the first and last samples. The position
of the extra 0.1 m in the 1.8 m domain, complete width and section
profiles, interpolation and roughness distribution are needed for a
strict replay. A 400-cell grid has 4.5 mm spacing. Most of those faces
sample inferred geometry.

## 5. Sediment mechanics and conservation

### What is actually coupled

Equations 22–25 use a soil strength, Yalin transport capacity and a
WEPP-style erosion law. Excess shear drives potential detachment.
Existing load reduces realized detachment as it approaches capacity.
Overloaded flow deposits according to fall velocity, unit discharge
and a turbulence coefficient. Hydraulics are unsteady, but equation 24
uses a **steady spatial gradient of sediment flux** with interrill
input set to zero. Updating the bed every hydraulic step does not add
a time derivative for suspended inventory. This approximation is most
defensible when load adjusts rapidly compared with changes in flow and
bed. That scale separation needs testing during short arrivals and
recession.

A changing rill width matters here too. G is given per unit width. In
a steady reach without exchange it is the total mass rate bG that must
remain constant. With a variable width b the equivalent balance is
d(bG)/dx = b Df for consistently defined bed area and no lateral input.
Conserving total class volumes at faces can supply that conversion.
Passing a constant unit-width load across a contraction cannot. A
no-exchange contraction followed by expansion should preserve each
class's total mass rate.

Equations 26–32 convert rates to particle volumes over the cell and
time step. A class can scour only up to the smaller of spare transport
capacity and detachment potential. This is the most useful design
idea in the paper. Equation 26 identifies available material, but
equation 30 does not explicitly cap scour by that amount. The model
allows replenishment from a deep parent. To reproduce the result one
needs the order of exposure, replenishment and class mixing. In a
finite tagged deposit, mass in excess of that deposit must never be
classified as recovered sediment.

### Findings that affect implementation

**1. The printed balance fails both single-process tests.** Equation 32
implies out = in + scour. Equation 35 implies out = in − deposition
when deposition is a positive amount. Equation 37 prints the residual
out − in − deposition + scour. Combining those statements gives
2(scour − deposition), which vanishes only when the net exchange is
zero. This inconsistency exists even in a scour-only case.

| Common volume units | In | Scour | Deposit | Out | Eq. 37 | Balanced residual |
|---|---:|---:|---:|---:|---:|---:|
| Scour alone | 10 | 2 | 0 | 12 | +4 | 0 |
| Deposition alone | 10 | 0 | 2 | 8 | −4 | 0 |

Use **out − in − scour + deposition = 0** for positive amounts in a
steady cell. For transient suspension add closing minus opening mass,
then account for any lateral supply, capture, release and stranding.
A deposited particle must have equal and opposite entries in the
mobile and receiving accounts.

**2. Signed deposition requires a conversion.** The overloaded branch
of equation 25 gives a negative Df. Equations 33–34 carry that sign
into deposition, yet equation 35 subtracts the result. Applying all
three literally increases outflow during deposition. Adopt a single
signed exchange or define a positive deposition amount explicitly.
Bound deposition by the available class mass and check nonnegative
outflow independently.

**3. Test deposition over a finite reach.** With positive constant q,
fixed capacity and effective fall speed, equation 25 gives exponential
decay of excess load with distance. The dimensionless distance is
k = χ Vf Δx/q. A direct rate-times-length update removes k times the
excess and can overshoot when k exceeds one. The analytical fraction
is 1 − exp(−k), bounded for every nonnegative k. For k = 2 the two
fractions are 2 and 0.8647. This is a useful exact control for an
overloaded *steady* cell. It prescribes no dry-storage release rate.

**4. The porosity conventions conflict.** Equation 26 uses the solid
fraction 1 − θ for active solids. Equations 31 and 36 divide particle
volume by plan area to obtain a solids-equivalent thickness. Equation
40 divides the net thickness by θ, defined as porosity. For unchanged
porosity the bulk elevation change should divide by **1 − θ**, consistent
with equation 26 and the [Exner balance](https://www.hec.usace.army.mil/confluence/rasdocs/rassed1d/1d-sediment-transport-technical-reference-manual/sediment-continuity).
Using paragraph 78's θ = 0.005, a 1 mm solids-equivalent deposit gives
200 mm under the printed divisor and 1.005 mm under volume conservation.
The factor of 199 applies only to this conversion. Figures 18–19
cannot tell us which convention the code used. Verify the original porosity definition, units
and implemented conversion before using any bed change quantitatively.

**5. Active-layer closure is incomplete.** Equations 38–41 leave
questions about partial deposition, scour deeper than the active layer,
burial and the update of normalized fractions after mixed scour and
fill. Equation 41 uses a class-indexed fraction in a thickness update
without a clear aggregation rule. Changing bed elevation must also
preserve the water volume or account explicitly for displaced water.
A discriminating test deposits one class and scours an equal *solid
volume* of another. Elevation stays fixed while composition changes.
Equal mass does not imply equal volume at different particle densities.

**6. The capacity formulas differ from Forest.** With the same diameter
and density on both sides, equation 23b reduces to δ = τ/τc − 1. The
paper ties the critical stress to soil strength from equation 22. For sand below
30% it discusses a 3.5 Pa default or a site-specific value.
The printed 23a shows 0.635 times a logarithmic bracket with δ inside
its argument. In the pinned Forest implementation an additional δ
multiplies that bracket. Its class motion threshold comes from a
Shields relation, separate from the adjusted soil strength used for
fresh detachment. These distinctions change near-threshold behavior.
For positive small β, 1 − log(1 + β)/β approaches β/2. With β
proportional to δ the printed factor is first order in δ, while the
extra multiplier gives second order before mixture weighting. Check
both onset and the zero limit. Do not silently change Forest to match
the printed expression.

The paper states support for up to five densities and twenty size
classes. The worked formula uses a median diameter. A faithful
multi-class implementation still needs the allocation of shared
capacity, class exposure, fall speeds, density conversion and evolving
fractions. Giving each class the full bulk capacity would multiply the
available transport. The published field comparisons do not validate
class sorting individually.

## 6. Field evidence and identifiability

### What was observed

Paragraphs 76–84 describe bare Palouse silt loam near Pullman,
Washington. Rills were initiated by incisions, with imposed inflow
for roughly an hour. Geometry and velocity observations were spaced
about 1.5–3 m apart and taken about every 15 minutes. Outlet samples
supported estimates of sediment transport. The paper selects rills
3 and 4 with two flow settings each. The geometries change between
settings. Replication in the source study does not turn these four
tabulated comparisons into independent holdouts.

The most relevant limitation is experimental separation. Pronounced
step-pool hydraulics were studied on a resin-fixed bed. The mobile-bed
field tests showed local scour holes and little step-pool development.
There is no demonstrated joint test of strong transcritical flow,
evolving bed sorting and rewetting. These field data cannot determine
how much of an earlier pulse returns in a later one.

### Recalculation from Tables 3 and 4

For each case I selected the printed rate closest to the measured
rate and recalculated 100 × (prediction/measurement − 1). These
are illustrative in-sample matches. Transport rates in the table
below are in 10⁻⁷ m³/s of sediment. The hydraulic inflow column is
in L/s of water.

| Rill | Inflow (L/s) | Length (m) | Cells | Closest τc (Pa) | Measured | Modeled | Signed error |
|---|---:|---:|---:|---:|---:|---:|---:|
| 3 | 0.214 | 6 | 200 | 4.55 | 1.96 | 1.93 | −1.53% |
| 3 | 0.217 | 6 | 200 | 5.00 | 1.37 | 1.40 | +2.19% |
| 4 | 0.120 | 9 | 200 | 2.25 | 1.61 | 1.38 | −14.29% |
| 4 | 0.227 | 15 | 500 | 5.00 | 3.78 | 3.86 | +2.12% |

<!-- FIELD_VIEW -->

The mean absolute percentage error of these four independently
selected rows is **5.03%**. At the three strengths printed for *all*
four cases, 2, 3 and 4 Pa, the means are **241.33%, 148.40% and
88.88%**. These are unweighted diagnostics calculated from rounded
table values. They quantify how much the comparison conditions on
parameter choice. They cannot establish the best shared strength
between tabulated points, or that real soil strength was identical.
At 4 Pa the zero prediction against a positive measurement is a
−100% error using the stated denominator, despite the NA in Table 4.

- The field strength range quoted in paragraphs 77 and 80 is 2.5–4.5 Pa.
  The sweep was wider, 2–5 Pa. All four closest printed rows are
  outside the narrower interval, one by just 0.05 Pa. The lowest
  discharge has no tabulated row within the authors' 6% criterion.
  Paragraph 82 discusses a range between 2 and 2.25 Pa. No intermediate
  result was published in that table.
- For rill 3 at 0.214 L/s, the result rises by **42.0%** as strength
  increases from 4.55 to 5 Pa. This nonmonotonic entry merits a check
  against the original runs. A moving bed can change hydraulics, so
  the row alone does not diagnose an implementation error.
- Paragraph 81 prints 0.00217 m³/s for rill 3. Paragraph 79 and
  Tables 2 and 4 support 0.000217 m³/s. I used the latter. Table 2
  also changes diameter from 0.0289 to 0.028 mm within that case.
  Retain section-specific values until their provenance is confirmed.
- Figures 18 and 19 magnify offsets from the initial bed tenfold.
  Their elevations should not be digitized as unscaled scour depths.
  Rill 3's reported mean water-surface and bed elevation errors are
  about 12% and 6%. For rill 4 the reported water-surface error is
  below 4%, yet maximum scour is about 1.3 versus 1.9 cm, roughly
  **32% low**. Measure bed change, scour location and integrated
  eroded volume separately from absolute elevation.

### What the mesh study buys

At fixed 4.55 Pa and 0.214 L/s, Table 3's predicted transport changes
by +6.87% from 100 to 200 cells and −0.21% from 200 to 400. That is
useful evidence of a plateau in *one end rate*. It does not provide
a time-step study, order estimate, full sediment history or replicate
uncertainty. Selecting resolution and strength using outlet agreement
combines parameter fit with discretization error.

The selected mobile-bed spacings are 3, 3, 4.5 and 3 cm. The fixed
rill grids are 2.25 and 0.45 cm. Even within this study they extend
beyond the 1–3 cm suggestion in paragraph 87. Median grain diameter,
aggregate clod size, geometry measurement spacing and numerical cell
size are distinct scales. A universal 200-cell, 500-cell or 3 cm rule
would be unjustified. At a Courant-limited step, doubling a uniform
grid can roughly quadruple visits over a fixed duration if speed stays
similar. No production cost measurement follows from this paper.

## 7. What transfers to WEPP Forest

### Separate stock from flux

This is the most important implementation distinction. Let T be the
**total** transport capacity after width conversion in kg/s, Q the
matching water discharge in m³/s, V the mobile water volume in m³
and Δt the positive flowing contact time.

| Quantity | Expression | Interpretation |
|---|---|---|
| RILL1D capacity over a step | T Δt | Mass that could pass the section at capacity under steady loading |
| Forest mixed suspension capacity | (T/Q) V | Mass corresponding to the capacity concentration in the current water |
| Ratio of the two | Q Δt / V | Fractional throughput of the water volume under constant conditions |

For T = 0.02 kg/s, Q = 0.01 m³/s, V = 0.005 m³ and 0.1 s of contact,
these masses are 0.002 and 0.010 kg. Treating them as interchangeable
changes the available mass fivefold. They coincide at one volume of
throughput. A local inventory and a face transfer are different
budgets even though both are in kilograms. At zero Q there is no
advective release. Use the actual wet portion and transferred volume
where the discharge is intermittent.

The pinned Forest research control W06 already integrates a finite-contact detachment law. At frozen
hydraulics, let C be the mixed suspension capacity in kg, M opening
suspension in kg, and P potential fresh detachment in kg over that
contact. When shear exceeds the threshold and C > M, the pinned
`Physics::rill` adds

```text
(C − M) × [1 − exp(−P/C)]
```

This provides a useful analytical benchmark. It does not determine
the erodibility of a previously deposited aggregate. Adding a release
term that independently spends the same C − M would double-count
space in the suspension. Make released material compete with fresh
detachment for the same capacity. Include all opening suspension
even when incoming water is clean. Check class allocation and
settling separately. A transfer may change the source labels and
future bed susceptibility without changing the bulk export.

The pinned `Physics::cell` uses class-specific fall speeds, capacity
shares and a finite exponential relaxation. Contact with rainfall
selects a factor of 0.5, otherwise 1. The article gives approximately
0.5 in equation 25 despite excluding rain splash in the rill tests.
Confirm what was actually used before attributing differences to
transport capacity. The pinned `State` treats bed deposits as final
additions. Any experiment that later recovers those particles needs
an explicit debit to the source-resolved deposit account.

### A stronger external test of the release hypothesis

Paragraph 86 identifies particle resting time in pools as an unresolved
cause of sediment history dependence. I checked the cited DOI against
the [original Polyakov and Nearing experiment](https://www.tucson.ars.ag.gov/unit/publications/PDFfiles/1570.pdf).
The primary title is *Sediment transport in rill flow under deposition
and detachment conditions*. Its authors alternated added sediment and
clear inflow on prewetted Carmi loam at 7% slope, at 6 and 9 L/min.
Their results section reports equilibrium concentration contrasts of
about 2.1 and 2.2 between feeding regimes. Their Figure 1 provides
a time series across changes in supply.

That is a closer test of **history at sustained discharge** than the
four RILL1D outlet rates. Feed changes also altered composition and
hydraulics. The experiment cannot identify the origin of every
exported grain or isolate rewetting of a dry deposit. Compare the
direction, magnitude, lag and recovery of concentration after a feed
switch. Do not turn the reported contrast into a multiplier or use
the paper's abstract and table values interchangeably. The primary
paper's abstract and Table 2 give different values for the 9 L/min,
8 m comparison.

For an independent transient formulation,
[Bulygina et al. (2007), DWEPP](https://www.tucson.ars.ag.gov/unit/publications/PDFfiles/1819.pdf)
use a sediment storage term ∂(AC)/∂t and flux gradient ∂(QC)/∂x with
WEPP sources. Here C denotes concentration. Their equation 1 is a more
direct starting point for the moving inventory than RILL1D equation 24.
Neither source supplies a validated rule for releasing a stranded stock
during depression refill on a forest hillslope.

## 8. Recommended next experiment

**Keep water fixed and change one mechanism at a time.** No new field
coefficient, mesh or production setting follows from this review.

1. **Test exchange in one control volume.** Place a known, finite
   five-class deposit with a distinct origin on an inert base.
   Supply clear water. Repeat at equal volume with different durations
   and discharges. Then prescribe the same hydraulics and vary opening
   load from clear through capacity to overload. Check exact zero
   contact, zero spare capacity, vanishing available mass and exhaustion.
   An arbitrarily small returning water parcel must not mobilize a
   finite bed inventory. Verify one update against two half contacts at
   constant conditions. Preserve the observed contact and arrival order.
2. **Distinguish potential release from available transport.** Start
   with permanent retention, a capacity-limited instantaneous bound,
   and a finite-rate exchange hypothesis with an independently specified
   test rate. Bound each transfer by accessible stock, available
   suspension capacity and the integral of release potential over
   contact. Treat the instantaneous case as a diagnostic. Test available
   class shares and competition with new soil detachment by enabling
   an erodible parent only after the inert test. Restore each donor
   debit on a rejected step.
3. **Separate continued flow from restart.** Alternate clear and
   sediment-fed water at constant Q without a dry gap. Then repeat the
   same mineral sequence while varying the dry interval, intake and
   depression storage independently. A rule triggered solely by
   wetting cannot respond to changes of supply during continuous flow.
   Distinguish suspended material, material carried into held water,
   material stranded by infiltration and material settled under flow.
   Admission to an erodible surface inventory needs its own hypothesis.
4. **Replay failure cases before expanding scope.** Retest the previous
   1641 strips 201 and 256 in isolation and the 512-strip plane. Include
   the 925 strip 2 event at 3060.645416 s, where about 10⁻¹⁷ m³ of water
   triggered 137.32 kg of modeled release. Compare peak internal mass
   alongside its carrier water volume, cumulative export, settling,
   time of passage and final stock by class and source. Repeat space
   and time refinement independently. Keep identical water trajectories
   within each comparison and preserve censored tails.
5. **Require independent observations for adoption.** Seek synchronized
   discharge, feed, grain concentrations, retained mass or repeat bed
   scans before and after each pulse. Use tracers where source identity
   matters. Reserve a separate sequence for evaluation. Choose physical
   tolerances from data precision and management consequences before
   scoring. Conserve each source and class to the project's 10⁻⁷ event
   target and check absolute roundoff bounds at zero scale. Closure is
   necessary even when the prediction is wrong.

Open a separate momentum experiment only if measured geometry and
tailwater make a backwater or hydraulic jump consequential for shear
or timing. Begin with a still surface over variable width and bed,
uniform frictional flow, a smooth hump, a stationary jump and a
wetting front. Measure characteristic speed, positivity, shock
position, actual numerical flux and energy loss. Use the fixed-bed
rill after geometry is resolved. Keep the P11 runtime target, held
decks and independent toe-return evidence separate. A06 stays closed.

## 9. Reproducibility and sources

The supplied PDF has SHA-256
`e51a5d691de9df5342d796734cb1b66ad2237ef3ee04c279edfb627512bc0bd8`.
The independent checks use scalar inputs transcribed from equations
19, 26–44, Tables 1, 3 and 4, and the cited paragraphs. No figure
coordinates were fitted. The still-water example and stock-versus-flux
example are constructed tests. The article's original Fortran,
configuration files, boundary treatment, evolving bed histories,
unrounded hydraulic runs, raw repeats and class measurements would
be needed for a full model reproduction.

Forest paths are relative to the repository. The routing and erosion
comparison uses W06 `716195208cb3180badb45b9b36b46099d9d30dee`.
The mineral fate results come from the local study through `c4d661be`.

- `src/continuous/erosion/timed.rs` — `State`, `Physics::rill`, `Physics::cell`.
- `third_party/openwepp/erosion/erosion_operands.rs` — `erosion_yalin_with_class_shares`.
- `docs/work-packages/20261222_mineral_fate/` — decision, peaks, balances and paired histories.
- `docs/requirements/distributed-hydrology-performance.md` — event, prediction and cost requirements.

The accompanying `audit.py` regenerates `checks.json`. The offline
edition embeds these results. External source links are optional for
reading the review. The original PDF is excluded from the repository.
