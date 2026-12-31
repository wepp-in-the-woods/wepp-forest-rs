# Hourly subsurface hydrology for forest hillslopes

**28 December 2026 UTC · Distributed D6 and hourly snow selected by default · D7a closed · D7b closed · D8 waived**

Branch `feature/distributed-hillslope-hydrology` · Reference checkout `6a39076a`

[Interactive D6 report](d6/lateral-flow.html) · [Decision and regression checks](#current-handoff) · [Campaign board](../../../ROADMAP.md) · [Snowpack handoff](../20261226_hourly_snowpack/package.md) · [Interflow review](../20261226_hourly_snowpack/interflow/README.md) · [Experimental controls](controls.md)

**Goal.** Develop one conservative calculation of vertical drainage, lateral flow and anisotropy for the hourly soil balance. Can it capture Cedar’s rapid autumn response while retaining summer root-zone water and protecting Blackwood snow and discharge? The candidate must use the same physical rules in both climates.

[D1 replay and independent ledger](d1/README.md) · [State specification](d1/stocks.md) · [D8 reservation](d1/README.md#d8-reservation)

[D2 vertical interface](d2/README.md) · [D3 anisotropy and competing fluxes](d3/README.md) · [D4 hourly integration](d4/README.md) · [D5 decision and storage exchange](d5/README.md) · [D5 spatial investigation](d5_spatial/README.md) · [Integrated lateral flux](d5_integrated/README.md) · [Synchronized D5 qualification](d5_sync/README.md) · [D5 resolution sensitivity](d5_sensitivity/README.md) · [Surface thaw](d5_thaw/README.md)

[Matched histories](u5/README.md) · [Live hourly exchange](u4/README.md) · [Surface replay](u3/README.md) · [Coupling studies](coupling.md#execution-sequence) · [Regrouping and standard timing](d6_group/README.md) · [Original hillslopes](d6/README.md) · [Coupled face comparison](d6_coupled/README.md)

Keep experimental instrumentation in scratch. Use the [integrated branch build](integration/README.md) for distributed D6 and the earlier executable for historical distributed comparisons. Select standard hydrology explicitly for paired verification. Keep the calibration fixed.

## Why start with the vertical interface?

The [surface and clock experiment](../20261226_hourly_snowpack/surface/README.md) found two distinct effects.

- At Blackwood, halving surface spacing alone changed January 1 runoff by 0.001 mm on the synthetic plane. With surface spacing fixed, halving soil spacing increased December lateral export by 5.29 mm and reduced January 1 surface export by 2.72 mm. A flood-day replay alone would miss the change in initial conditions.
- At Cedar, refining the prescribed-intake calculation from 60 to 30 seconds reduced October lateral export by 0.428 mm on the 2 m soil grid. The [trigger sweep](../20261226_hourly_snowpack/surface/switch.csv) isolated a 95% receiving-layer condition. The [D2 attribution](d2/README.md#decision) separates the prescribed-intake jump from the much smaller coupled hourly response.

The [2007 percolation comments](https://github.com/wepp-in-the-woods/wepp-forest/blob/86924d1f7728f2d5676e8e0584d0e38326ce1508/src/perc.for#L155-L176) credit Erin Brooks with the saturated-interface interpretation. A partly wet layer can have a saturated base. The [hourly lateral routine](https://github.com/wepp-in-the-woods/wepp-forest/blob/86924d1f7728f2d5676e8e0584d0e38326ce1508/src/watbal_hourly.for#L703-L723) separately requires support from below. Test these decisions independently. A wet interface alone does not determine the downward hydraulic gradient.

## Design to test

Each physical cell owns liquid and ice by depth. Soil horizons supply geometry and hydraulic properties. Management supplies vegetation and surface treatment. Each contact computes one transfer volume, debits its donor and credits its receiver. Convert volume to local depth using each cell’s own area. Record water still in transit at step boundaries.

Let infiltration supply the column. Vertical leakage and downslope drainage compete for mobile water in each layer. Receiving capacity, water availability and impermeable boundaries constrain actual fluxes. Preserve excess water in storage, route it conservatively or return it to the surface once. Determine whether a transient perched zone emerges above a leaky contact without a new store or activation switch. Treat this as a hypothesis. The [contact study](../20261226_hourly_snowpack/contacts/README.md) showed how coarse updates can mimic accumulation.

Prefer continuous moisture responses. Retain physical bounds and test the flux on both sides of every remaining transition. Require the calculation to remain nonnegative, conservative and stable under refinement. Continuity alone guarantees none of these properties.

## Stages and decisions

The operator selected D6 for all distributed runs. The Blackwood and Cedar comparisons are complete within the scope below. Leave D8 sites unscored.

### D1 — Define the water ledger and reproduce controls

Trace [soil initialization and drainage](../../../src/continuous/soil.rs), [hourly ordering](../../../src/continuous/driver.rs), [uptake](../../../src/continuous/uptake.rs) and [surface routing](../../../src/continuous/wave.rs). Specify each stock, reference depth, unit, sign, owner, update time and allowed recipient. Distinguish water above wilting point, total water, ice, field capacity, drainable water and pore capacity. Separate management OFEs from computational cells.

**Exit.** Deliver a state and flux specification, executable balance checks, a versioned input manifest and a replay of the [first checks](controls.md#first-checks). Close the ledger by layer, column and hill. Establish numerical error bounds from storage scales, precision and operation counts before evaluating alternatives.

### D2 — Isolate vertical drainage

[95% rule sensitivity](d5_rule95/README.md) separates cutoff rounding, timestep changes, spacing and removal of the two conductivity switches. On six field hills, moving both cutoffs one representable value either way preserved every checked output. Removing the switches changed annual total delivery by at most 0.445 mm in distributed mode, while Blackwood 581 shifted 4.918 mm to surface flow in 1990. Keep this comparison separate from the integrated D4 experiment.

Reproduce the donor and receiver triggers separately. Compare the existing rule, donor trigger alone and continuous donor conductivity on identical stocks. Keep lateral demand, step order and receiving capacity fixed during attribution. Then test a vertical interface using the resistance of both adjacent materials. State the assumed head gradient and the treatment of a saturated receiver, frozen contact and basal boundary. Keep the bedrock condition separate from interior contacts.

**Exit.** Show first differing fluxes, closed and leaky column benchmarks, and the [paired coupled histories](controls.md#first-checks). Explain every discontinuity and distinguish changes in antecedent storage from storm-day changes. Review the vertical formulation before combining it with a new lateral law.

### D3 — Resolve anisotropy and competing drainage by layer

Start with measured or supplied horizon properties, recording their provenance. For each horizon use the existing ratio $A=K_{h,s}/K_{v,s}$. Test one shared relative conductivity function in both directions first. Check thickness-weighted series resistance vertically and parallel transmissivity laterally against hand calculations, including partial horizons. Keep surface adjustments distinct from subsurface properties.

Use the gravitational slope projection as the initial lateral gradient. Integrate transmissivity by depth and withdraw each contribution from the layer that generated it. Solve both drainage requests against the same available water. Prevent either process from spending the other's allocation.

**Exit.** Demonstrate zero lateral flux on a flat plane, isotropic and anisotropic limits, a restrictive contact over unsaturated soil, and exact donor debits. Compare profiles at equal integrated transmissivity. Retain the [deferred fitted depth profile](../../backlog/20261223-internal-anisotropy.md) outside this design.

### D4 — Establish the hourly integration method

Use the [linear recession benchmark](../20261226_hourly_snowpack/interflow/README.md) for mobile storage $W$, constant input $I$ and $k=k_v+k_h$. For an unconstrained interval $t$, the exact solution is

$$
W(t)=W(0)e^{-kt}+I(1-e^{-kt})/k.
$$

For $k=0$, storage gains $It$. For positive $k$, partition the integrated loss by the two rate fractions. This verifies the integrator only while coefficients and constraints are fixed.

**Exit.** Verify the zero-rate limit, small steps, emptying and filling, and rate changes against an independent refined solution. Vary operator order and compare simultaneous versus serial transfer. Retain hourly forcing and reporting. Justify any internal substeps by measured error and runtime. Do not select the finest trial as a reference until the sequence stabilizes.

### D5 — Route by physical distance and depth

Transfer water between physical cells using donor depth, contact overlap and actual receiving area. Reproduce the [same-layer and bottom fallback experiment](../20261226_hourly_snowpack/lateral/README.md). Test shallow receivers, unequal widths, partial depths, real property boundaries and water in transit. State how far water can travel within one update.

**Exit.** Close every link and preserve identical physical states under equivalent management splits. Apply the [0.1% ET check](controls.md#numerical-and-physical-checks) only to regrouping. Vary soil spacing, surface spacing and transfer time independently. Document convergence of the downslope moisture gradient, travel time and export before proposing a grid.

### D6 — Couple the candidate to the complete hillslope

**Closed.** Retain compact D6 on the original hillslope geometry. The [development panel](controls.md#development-panel) covers 75 hills, two drainage calculations and both hydrology modes. The [interactive report](d6/lateral-flow.html) links annual budgets, storm hydrographs, layer exchanges and the matched performance comparison.

**Exit evidence.** The [300 histories](d6/records.csv), [six-hill layer audit](d6/closure.csv), [two Blackwood flood traces](d6_bw97/README.md) and [compact replay](d6_speed/README.md) establish the experimental reference. Keep the [geometry limits](d6_volumes/README.md) with these results. No outlet or sediment qualification follows from this decision.

### D7 — Evaluate Blackwood and Cedar

**D7b · Terrain depth and storage.** [Interactive maps and OFE exports](d7b/regolith/regolith.html) · [Methods, grid-reader issue and results](d7b/regolith/README.md).

Using the North Charlotte Creek slope and curvature example, Cedar’s area-weighted estimate is 1.611 m against 1.589 m in the retained survey. Applying the D6 depth limit after averaging within each OFE changes drainable capacity by −14.9 mm. Applying it before averaging changes it by −282.1 mm. In Blackwood, allowing extensions on restricted soils changes the result from −11.1 to +329.2 mm. These static estimates depend strongly on scale and the material assigned below survey profiles. Check shallow ground and connectivity against independent evidence before any change. All WEPP profiles and histories remain as archived.

**D7b · Cedar calibration.** [Interactive comparison](d7b/factorial/cedar.html) · [Findings](d7b/factorial/README.md) · [Design](d7b/factorial/plan.md) · [Reproduction](d7b/factorial/methods.md).

Across 7,942 daily comparisons, reducing the Cedar map multiplier to 0.125 improved all four matched scores. With 0.12/day release, anisotropy 25 led on NSE (0.629) and 10 led on KGE (0.783). The higher ratio reduced aggregate nearby flood peaks further below observations. Both roughly halved groundwater's share and missed October 1994. Keep A as the Cedar control. C and G illustrate the tradeoffs. See the [conclusions and discussion](d7b/factorial/cedar.html#conclusions).

**D7b · Soil boundary experiment.** [Interactive Blackwood and Cedar report](d7b/boundary.html) · [Findings and recommendation](d7b/README.md) · [Protocol](d7b/plan.md) · [Reproduction and historical sources](d7b/methods.md).

At fixed D6 settings, direct survey K with a 0.10 mm/h fallback raised Blackwood groundwater to 47.7% of delivery in 1989–2005. Most of the change follows from removing the 1,000 divisor. The 1980–2025 outlet bias rose from +2.1% to +12.6% as ET fell by 126 mm/year. The median at the end of dry weeks improved. Cedar’s project override takes precedence. Removing it reduced average September soil water by 68.4 mm and worsened daily NSE and KGE in both gauge periods. Preserve existing overrides. Review the paralithic soils and ET before further fitting. This test isolates the soil boundary. The previous-solver and standard comparisons on the revised Cedar deck remain separate.

**D7a1 · Calibration reference.** [Interactive groundwater report](d7a1/groundwater.html) · [Findings and recommendation](d7a1/README.md) · [Design and producer evidence](d7a1/plan.md) · [Methods and verification](d7a1/methods.md).

At fixed D25 weather and anisotropy 25, a common bed conductivity of 0.115 mm/h raised groundwater from 11.2 to 463.6 mm/year during 1989–2005. This gives 34.7% of delivery against a modeled 39.9% in Brooks et al. The gauge cannot identify this fraction. Annual ET fell by 77.5 mm. Using unscaled survey conductivities instead gave 616.9 mm/year and 44.9% groundwater, with 96.3% of recharge coming from the two paralithic classes. Over 1980–2025, 0.031/day led five routed rates by only 0.00036 over the historical 0.040/day. Removing estimated readings reverses the ranking. Keep 0.040 for comparison and review the annual surplus and seasonal errors before adopting any bed conductivity. Precipitation remains ×1.20. D7b carries these controls forward without refitting.

**D7a closed by operator.** [Interactive Blackwood report](d7a/blackwood.html) · [Findings and recommendations](d7a/README.md) · [Protocol](d7a/plan.md) · [Methods and verification](d7a/methods.md) · [PRISM climate files](d7a/prism/README.md).

The [refreezing repair](d7a/methods.md#refreezing-failure-and-correction) at `ae3db413` recovered 32.64 m³ displaced into frozen soil on hill 44. Restarted all eleven histories with the same repair on D6, standard and the previous distributed solver. Both distributed revisions selected ratio 10 and Kcb 0.95 for 1980–2025. D6 gained 0.0119 from the inherited 25 and 0.95 but finished 0.0179 below the previous solver. Its +0.62% annual flow bias hides opposing winter and spring errors. At fixed ratio 25, daily PRISM improved monthly NSE and spring ASO SWE but lowered daily NSE and worsened station melt-out errors on 1981–2025. The [flood analysis](d7a/blackwood.html#response) shows that excluding the January 1997 flood week from scoring reverses the daily NSE ranking. Resolve the forcing dates and ET attribution before reconsidering precipitation ×1.20. See D7b for the Cedar bedrock comparison.

**Original comparison plan.** The [Cedar calibration](d7b/factorial/README.md) closes with the eight distributed histories. The matched Cedar comparison against earlier solvers is deferred.

Use the [observation and protection protocol](controls.md#watershed-qualification). Set regression limits before opening scores. Start in January 1980 and regenerate all passes through 2025 for Blackwood and 2003 for Cedar. Use distributed D6 as primary and `distributed_hydrology = false` for standard checks. Pin `precipitation_phase = "harder_pomeroy_hourly"` and `snowpack_model = "single_layer_hourly"` on hillslopes and channel planes in every comparable arm. Older executables have different defaults. Use `dc39d2d6` with the shared refreezing repair for the previous distributed system on the same decks. Keep the archived snow candidate and historical `wepp_260430` reference distinct. The version comparison includes soil geometry and thaw changes. Use the matched experimental histories to isolate drainage effects. Publish one interactive comparison with downloadable budgets, observation coverage, uncertainty, failed cases and hydrographs from hillslope to outlet.

**Exit.** Explain the seasonal and event tradeoffs in physical units. A Cedar gain cannot offset a meaningful Blackwood regression. Review whether the frozen candidate warrants independent evaluation.

### D8 — Test transferability and decide (waived)

Run the reserved watersheds with unchanged equations, parameter interpretation and scoring rules. Include contrasting snow regimes, soils and lateral drainage settings where observations permit. Disclose any prior use of a site. Separate predictors supported by observations from inferences based on modeled stocks.

**Exit.** Report performance and uncertainty by watershed, failures and computational cost. Recommend retaining, revising or retiring the candidate. Stop for operator review before adoption, changes to defaults, broader calibration or added physical processes.

## Current handoff

The [sediment investigation](../20261228_sediment/package.md) continues from the archived D7 histories with hydrology fixed. [Compare the 36 Blackwood events](../20261228_sediment/blackwood.html).

**D7b closed · 28 December 2026.** [Conclusions and discussion](d7b/factorial/cedar.html#conclusions) · [Depth assumptions](d7b/regolith/README.md) · [Eight Cedar histories](d7b/factorial/README.md). Keep the current model, soils and project settings. The gauge cannot establish which mechanism produced Cedar’s autumn floods. Allow time for broader assessment before proposing new processes. Defer further calibration, instrumented flood attribution and comparisons to earlier solvers. D8 stays waived.

**Branch defaults from `e2b06c0a` · 28 December 2026 UTC.** Omitted settings select distributed D6 and the N5 “both” treatment. Harder–Pomeroy requires the hourly pack. See the [matched full-history checks](integration/defaults.md). The operator selected these defaults before D7. See the [D7a comparison](d7a/blackwood.html) for Blackwood outlet results. The shared frost correction applies in both hydrology modes.

**D6 integration.** [Verification and replay](integration/README.md) · [Run-file migration](../../run-files/v1/README.md#distributed-hydrology-migration). Setting `distributed_hydrology = true` always runs [compact D6](d6/lateral-flow.html) with one layered soil column per source OFE, a 2 m target for surface strips, hourly exchange and eight synchronized analytical drainage steps per hour. Use the prepared bottom and partial final layer, the 200 mm treatment boundary, original winter timing and [surface-only thaw](d5_thaw/README.md). Explicit standard hydrology retains the previous soil and thaw treatment.

Each layer supplies its own lateral loss. Vertical and lateral drainage share mobile water and respect available receiving space. Transfer volume to overlapping depths downstream and place unmatched deep flow in the receiving bottom layer. Keep the archived coefficient and geometry checks for the integrated correction. At opening, the [analytical cascade](d6_speed/opening.csv) handled all 1,179 layer positions. Standard hydrology provides a sequential paired check.

**What changes.** In the [area-weighted budgets](d6/README.md#what-the-original-histories-establish), Cedar lateral export rose 15.68 mm/year while surface export fell 13.85. Blackwood lateral export rose 14.76 mm/year and ET fell 13.92. On [January 1, 1997](d6/lateral-flow.html#flood), Blackwood 101 began with more available storage and produced 9.86 mm less runoff. Slower drainage on shallow 561 increased runoff by 4.54 mm. Bypassing both 95% overrides on the day left every checked file unchanged.

The [Blackwood 581 cross section](d6/lateral-flow.html#fluxes) shows how similar toe exports can hide different flow paths. On January 1, 1997 D6 withdrew lateral water from all four soil layers. Inherited drainage took it all from the upper 100 mm. See the [cell balances and figure methods](d6/README.md#blackwood-581-flux-figure).

**Regression checks for D7**

- Preserve the [input histories and calibration](controls.md#development-panel), including Cedar Kcb 0.80, Blackwood Kcb 0.95 and Blackwood precipitation ×1.20. Check annual and summer ET, September storage, surface, lateral and groundwater delivery separately. Track the two flood hydrographs and actual withdrawals by depth.
- Reconcile accepted intake, return, vertical fluxes, layer storage, lateral debits and credits, midnight carryover and terminal exports. Retain nonnegative stocks and the [fixed-grid management checks](d6_group/README.md). Verify repeatability and investigate changes to any [archived output](d6_speed/methods.md).
- Keep the [runtime and memory requirement](controls.md#d6-performance-requirement). Across 75 distributed histories compact D6 matched 825 files and all five water ledgers. Summed elapsed time fell from 2,139.37 to 1,874.76 s and maximum process RSS from 237.2 to 94.6 MiB relative to original D6.

**Scope.** The speed benchmark excludes water quality, contour and furrow applications. Coarse geometry can mask slope and storage effects on peaks and runoff partitioning. These hills terminate before channel routing. Review the D7a routed histories separately. Keep [U6–U8](coupling.md#execution-sequence) deferred and D8 waived.

### Supporting experiments

The finer grids and scheduler studies below explain the selection. The 1 m soil grid is a numerical reference. The [flood replay](d6_bw97/methods.md) records the crossed opening states and full-history switch tests.

**[D6 internal soil volumes](d6_volumes/README.md).** Retain compact D6 with one soil volume per source OFE. The two-volume experiment exceeded original D6 elapsed time on all four hills. It lowered Blackwood 101’s January 1997 peak from 16.76 to 9.28 mm/h. On Blackwood 561, using the mapped grade in eight volumes increased annual surface runoff by 115.20 mm while total delivery fell by 1.86 mm compared with the same cascade at uniform grade. Reversing the grades removed most of that surface increase. See [methods and replay](d6_volumes/methods.md).

The [matched performance study](d6_speed/README.md) reports individual hills, repeated comparisons and [build identities](d6_speed/methods.md).

**Physical limitation.** The combined soil and surface grid change moved Blackwood 101’s January 1, 1997 peak from 16.76 to 2.47 mm/h. On the original geometry the equality rule admitted no correction in the first interval. The later discharge treatment changed results on all 22 hills with at least three OFEs. A byte match on source geometry establishes implementation parity only.

**Earlier D5 reference · 27 December 2026 UTC.** The operator selected synchronized integrated D4 as exercised in D5, with 1 m target soil spacing and eight intervals per hour. The operator accepts the measured numerical tradeoff relative to uncertainty in subsurface materials and waived D7 and D8 for adoption. The original refinement screens remain exceeded. Retain those differences, peak reversals and directional groundwater effects as limitations. This judgment does not quantify material uncertainty or demonstrate outlet performance.

**D6 update.** The operator accepted [surface-only thaw](d5_thaw/README.md) in both experimental histories from January 1980. The original-geometry panel completed 300 runs. These use the source OFEs. At the 1 m target, 11 Blackwood hills exceeded the D5 rate bound at opening. These results concern the refined grid.

The [variable-coefficient face investigation](d6_face/README.md) extended the integrated correction to 70,349 of 71,485 field positions. Reconstructing discharge preserved constant flow and improved first-hour storage agreement against two finer calculations when the original slope profile was retained. Clock sensitivity increased slightly and the terrain representation affected the ranking. [Methods and replay](d6_face/methods.md) distinguish these results from coupled histories.

The [coupled comparison](d6_coupled/README.md) retained the local slope and reconstructed volumetric discharge. Over 40 complete distributed histories on five hills, the mean annual spacing differences in total delivery and ET decreased in magnitude on every hill. Cedar’s lateral and groundwater shifts still compensate. At Blackwood 101, the January 1, 1997 peak was 20.5% lower at 1 m than at half spacing. The [interactive investigation](d6/lateral-flow.html) separates these results from the 300 original-geometry histories and the startup evidence.

The [diagnostic follow-up](d6_diagnostic/README.md) and [interactive storm and Cedar profiles](d6/lateral-flow.html#diagnostics) separate two Blackwood 101 pulses. Opening liquid at 200–400 mm controls much of the January 1 peak difference. The larger January 2 peak differs by 1.2% on the original pair. Weekly volume differs by 5.45%. Most added soil return occurs at two downslope positions. At Cedar the coarse-grid groundwater excess persists in every evaluation year and concentrates near the divide. On Blackwood 61, deriving one duplicate sediment total from its interval records passed the unchanged hourly reader in scratch.

The [boundary tests](d6_boundary/README.md) and [interactive budgets](d6/lateral-flow.html#toe) identify the first Blackwood pulse with intake, soil return and release of stored surface water. No moving water infiltrated directly in the first 72 hours. Mirroring the missing upstream discharge reduced the 1 m versus half-grid basal gap by 11% and 31% on Cedar 381 and 681. Every year retained excess coarse-grid basal drainage. Keep the divide treatment experimental. The separate Rust producer repair at 59eea6c3 passes both Blackwood 61 histories and the production deck with the unchanged hourly reader.

The [paired investigation](d6_group/README.md) and [interactive timing test](d6/lateral-flow.html#paired) identify two separate effects. Selecting spacing per reach moved cells in 10 of 18 equivalent field layouts. Rejoining identical profiles before choosing spacing restored all 18 geometries and four full replays byte for byte. The one-way and synchronized analytical cascades matched on all five field hills. Integrated standard runs needed a separate fallback on 104 Blackwood hill-days. At Blackwood 101 on January 2, 1997, the choice of fallback changed peak export by 2.563 mm/h. Keeping local winter intake on one clock reduced that difference to 0.064 mm/h on identical opening states. Applying the rule from 1980 still left cycles and changed event peaks substantially. The mixed-depth ledger closed, with 69% of traced transfer from the deeper profile originating below the receiver’s base.

**U1–U2 timing.** The [winter replay](u12/README.md), [methods and exchanges](u12/methods.md) and [interactive comparison](d6/lateral-flow.html#winter-clock) separate local supply from accepted infiltration. On January 2, 1997 the old connection rule shifted cell 17 intake by 13.744 mm in hour 1 in response to a later return. Prescribing the distributed supply on the same morning cut the fallback peak gap from 2.563 to 0.065 mm/h. Starting in 1980 also changed antecedent storage. All 77 distributed files matched. Standard still cycles.

**U3 surface replay.** The [surface replay](u3/README.md) and [methods](u3/methods.md) compare an hourly pause, discard and retry against the intact distributed wave. The original timing rule preserves the reference. The separate fixed forcing window eliminated all 360 early changes in 3,528 pulse cases. A real arrival can still split an open advance. Both runs use recorded room and upstream arrivals.

**U4 hourly exchange.** The [live exchange](u4/README.md) and [replay instructions](u4/methods.md) connect one accepted surface hour to eight synchronized drainage intervals. The ledger separates direct water from return through midnight and preserves the last-hour ET sequence. At Blackwood 101 the first reported change on January 1, 1997 precedes the first change in accepted toe export by one hour. The hourly pass writer scales every bin by the rounded daily volume.

**U5 review.** The [paired replays](u5/README.md) and [methods](u5/methods.md) test each distributed calculation against its own original-clock reference. The largest absolute hourly field changes under the fixed window were 0.01075 mm with the shipped soil law and 0.00253 mm in D6. In the 1980 Blackwood 581 pilot, the integrated reference and extraction both exceeded 7 GiB peak resident memory. The adapter used 362 CPU seconds for that year.

### Evidence behind the decision

**Original D5 screen.** The common candidate used adjacent vertical resistance, parallel horizontal transmissivity, one linear mobile fraction, analytical losses and conservative depth overlap. [D5](d5/README.md) verified management regrouping and the time sweep. With 0.5 m surface strips, Blackwood January 1 surface export fell by 0.616 and then 0.799 mm on successive soil refinements. [Crossed December profiles](d5/swap.csv) localize the sensitivity to antecedent liquid.

The [spatial follow-up](d5_spatial/README.md) traced the sensitivity from deeper receiver space on December 16 to 200–400 mm liquid on December 29 and surface acceptance during the flood. Pair averaging fine hourly room changes fine-grid event export by only 0.014 mm. The [limited reconstruction](d5_spatial/numerics.md) reduces spreading but creates extrema during uniform recharge. Its midpoint correction fails when the mobile fraction activates. Both fail before full candidate replay.

The [integrated face experiment](d5_integrated/README.md) passed 72 recharge ramps and 2,520 competition cases after bounding the correction by the remaining stock contrast. Under matched December 16 inputs the 1 to 0.5 m lateral increment changed from +0.434 to −0.009 mm. Correcting deeper, already mobile layers accounted for most of the improvement in separate interventions. At 0.5 m and eight intervals/h the pulse arrived 0.184 h late by centroid. The January 1 soil return difference under prescribed intake was +0.109 mm. Those prescribed inputs did not measure coupled runoff.

The [synchronized coupled histories](d5_sync/README.md) retain the integrated treatment for investigation. At fixed 0.5 m surface spacing, 1 to 0.5 m soil refinement lowers Blackwood January 1 export by 0.439 mm. With 0.25 m surface strips the next soil refinement still lowers it by 0.192 mm. [December 16 liquid exchanges](d5_sync/midmonth.csv) and [depth substitutions](d5_sync/depth.csv) locate most of the first gap below 400 mm despite only 0.006 mm difference in mean opening liquid. Cedar November export changes by 0.174 mm and the annual surface and groundwater components each move by more than 1 mm/year. Finer clocks preserve these spatial differences. All 28 management checks pass.

The [consequence study](d5_sensitivity/README.md) retains synchronized integrated D4 at 1 m and 8/h as provisional. Annual surface responses to the four profile changes preserve direction on both planes. The coarser grid delivers more groundwater in every evaluation year across all configurations. Cedar has daily volume and peak reversals, with nine peak reversals persisting over the following seven-day windows. [The winter trace](d5_sensitivity/winter.md) finds that ponded water can freeze without establishing a frost front. The remaining ice can activate winter processing even while the heat calculation selects no thaw.

The [surface thaw check](d5_thaw/README.md) reproduces the missed melt with one fine cell. Using only the upper heat path in that state reduces Cedar’s March 2, 1997 runoff difference between clocks from 0.481 to 0.0025 mm at 2 m. At 1 m the February 24, 1999 peak rises from 4.61 to 6.18 mm/h despite a 0.015 mm change in daily runoff. The [annual grid comparison](d5_thaw/annual.md) covers the original 325 profile-years. The corrected histories cover uniform Cedar only.

The [95% conductivity investigation](d5_rule95/README.md) distinguishes timestep sensitivity from rule dependence. The [six-hill audit](d6/README.md#what-the-original-histories-establish) and [Blackwood flood traces](d6_bw97/README.md) compare direct layer fluxes under both formulations. Defer implicit integration, new physics, fitting, disturbance and sediment. Keep the [snowpack review](../20261226_hourly_snowpack/n5/README.md) and Blackwood S14–S16 separate.
