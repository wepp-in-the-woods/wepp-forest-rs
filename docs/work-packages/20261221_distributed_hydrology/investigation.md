# Where the extra water came from on long WEPP hillslopes

**Investigation · 21 December 2026** · [Stage 1 work package](package.md) ·
[Proposed calculation](../../requirements/distributed-hydrology.md)

A single historical hillslope with 19 overland flow elements (OFEs)
reproduces the problem. On 1987 day 44 the hourly Forest calculation
increased the water available to OFE 19 by **180.463 mm** while replacing
a negative infiltration supply. The independent balance of the printed
terms gives **−180.459 mm**. This accounts for the original spike within
reporting precision. The later Forest reference already removed that
replacement. The remaining question for Rust is how to move water between
elements in time while preserving local infiltration, storage and export.

## Two representations of surface water

In the historical [IRS storm calculation][irs], a connected sequence
accumulates effective flow length and length-weighted conductivity,
suction and depression storage. In Case 3, inflow continues through a
receiver with no local rainfall excess. In Case 4 it dies out.
[Three day-44 traces][cases] show why long connected sequences matter.
H2649 stayed in Case 3 through OFEs 14–19 and reached an effective to
local length ratio of 10.87. H2637 reached only 1.96 in that window
and still failed. Effective length controls how storm flow is expressed
on the receiver. A large ratio alone does not create water.

[Hourly WATBAL][fin] also computes saturation return after the storm
calculation. When a layer overflows, [the routine][return] saves
the hourly return in `ui_SUrunf` for the next element and adds its sum
(`surdra`) to the donor's outgoing `runoff`. The separate scalar
`ui_HUrunf` carries the storm part alone. There are now two ways to
read upstream discharge.

For the equal-width, non-contour H2637 deck, express all terms as depths
over the receiving element. Let N be net local liquid supply, U and Q
the entering and leaving **storm** contributions and R the upstream
return. The relevant daily terms are

```text
initial FIN                = N + U − Q
replacement when FIN < 0   = U + R − Q
change in supply           = R − N
```

The [hourly soil loop][xfin] still admits R from the return array along
with lateral water. On this branch R enters twice and N disappears.
The error can have either sign. The replacement predates the kernel
rewrite. The comments mentioning Case 3 explain the possibility of a
negative balance but provide no physical basis for replacing its inputs.

### Replayed event

Run [h2637.sh](h2637.sh) as described in the [package](package.md#reproduce-the-baselines).
These are fresh measurements on Forest `47ac4c32` with the hourly
sentinel present. The trace reads the original routine in scratch.

| OFE 19, 1987/044 | mm over OFE 19 |
| --- | ---: |
| N after interception | 31.376064 |
| Upstream storm U | 0 |
| Return R from OFE 18 | 211.838806 |
| Outgoing storm Q before soil overflow | 33.580933 |
| FIN before / after replacement | −2.204869 / 178.257889 |
| Local surface drainage after the hourly loop | 404.206879 |
| Combined local outflow | 437.787781 |

For this date the printed water balance in mm is
`34.00 + 211.8388 + 55.06 − (437.7878 + 43.50 + 0.02 + 0.10) − (−0.05)`.
Inputs are rain plus melt, surface and subsurface runon. Exits are
surface, lateral, deep percolation and ET. Tile flow was zero. Soil
water fell from 912.23 to 912.18 mm. The ~0.004 mm difference between
this residual's magnitude and the FIN jump is below the resolution
of the individual printed stocks. This event check cannot establish
closure on dates with changing interception, snow or ice.

### Why about ten OFEs

The trigger is a negative signed supply on a downstream element. More
wet, connected elements can deliver more return to that branch. In the
34-year hourly replay the number of replacements grew sharply downslope.

| OFE | 1–7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Hits | 0 | 1 | 1 | 10 | 20 | 21 | 40 | 76 | 111 | 146 | 206 | 249 | 349 |

On 1996/037 the replacement ran on every OFE from 8 through 19.
These are positions within one profile. They establish neither a
minimum failing chain length nor a dependence on the number of
hillslopes in a watershed. Subdivision at fixed geometry is a separate
test in Stage 1.

## What the Forest repairs accomplished

The [historical brief][brief] describes several builds. The archived
`kernelized-abandoned` tree contains later changes than the originating
comparator. Treat each result as specific to its build.

| Attempt | Evidence and limit |
| --- | --- |
| [April 30 through May 2, U1–U7][attempts] | Updating the carry after adding drainage amplified the cascade. Write-time corrections moved the residual to neighboring OFEs. Limiting effective length alone canceled algebraically. U6C in 260501 bounded outflow but H285 on a second project still produced an 814 mm residual. The H71 and H285 controls could not both pass by adjusting the storm threshold. |
| [WB-05A availability cap][cap] | Removing the bypass for effective length at or below local length eliminated targeted cap violations. The [later code][limiter] still gates by OFE ordinal or profile length. The bound uses incoming surface, local liquid and subsurface supply. It cannot reconstruct which stock funded flow or its arrival time. The day-44 historical ratio exceeded one, so the bypass alone cannot explain that event. |
| [Kernel replacement and reconciliation][brief] | The shared water kernels added closure checks and repaired distinct storage, melt and interception accounting errors. Legacy runoff, soil writeback and published values could still come from different calculations. A closed kernel did not prove its consumers committed the same state. |
| [May 16 reporting alignment][report] | Printing QOFE like Q and fixing the lateral-only audit reduced flags from 113/370 to zero. All 370 pass volumes were unchanged. This was a reporting and audit improvement. |
| [R01 event counting][r01] | The revised event gate reduced H347 reported runoff from 14,098 to 10,969 mm in six years. Only 10/40 broader controls passed. The team withheld promotion. This result does not isolate the cause of every failing control. |
| [WB-97 attribution][wb97] and [WB-98 rollback of the regression][wb98] | Changing which kernel wrote runoff and storage moved H2637 runoff/precipitation from 1.4863 to 0.5464. The broader cohort recovered from 0/40 to 10/40. A reasonable ratio on one deck left most controls unresolved. |
| [October correction on the separate Forest line][oct] | Retained the signed balance and assigned the part funded by upstream return to its delivery hours. Only the unfunded remainder debits soil. The [pinned routine][modern] includes this correction. The equivalent-plane representation remains. |

**Keep reporting conventions separate.** On equal-width profiles the
older WAT columns use the same numerator, runoff times effective length.
Q divides by cumulative length and QOFE by local length. With 19 equal
strips, QOFE is 19 times Q at the outlet. Multiplying each by its own
area gives the same volume. A Q alias requires cumulative area instead.
The [May 25 Carved-Letter assessment][carved] found five 12–14 OFE
profiles above 1,000 mm apparent daily residual, all with terminal
outliers and ambiguous area normalization. Those flags alone do not
diagnose the H2637 mechanism.

## Full histories on the same input

[WB-05A fixture][deck], 1987–2020, 19 × 26.11 m, width 416.3 m,
soil 9002, KSFlag 0, management 98.4. The [replay](h2637.sh) preserves
the original parameter and snow files, groundwater settings, channel
sidecars and hourly sentinel. The Rust converter selects hourly mode
and writes the corresponding TOML. All 235,961 OFE dates matched.

| Measure in mm | Historical 47ac4c32 | Forest 261207 at b96bfced | Rust 48717f9 |
| --- | ---: | ---: | ---: |
| Local QOFE 19 on 1987/044 | 437.7878 | 249.2016 | 180.74669 |
| Outlet Q on 1996/037, largest historical vs later Forest gap | 2709.141 | 161.1072 | 151.79758 |
| Outlet Q on 1995/048, largest later Forest vs Rust gap | 848.0712 | 83.82259 | 4.8408866 |
| Outlet Q summed across 12,419 days | 122656.548 | 44765.761 | 45242.501 |

Outlet Q uses the entire contributing area. Forest prints Q and QOFE
in scientific notation with seven fractional digits. Rust uses round-trip
CSV values. Sums use printed rows. Historical runoff was 127.7% of
96,057.2 mm printed precipitation. The later comparisons include other
changes and divergent antecedent conditions. The 1995/048 difference
predates Stage 1. Compare entering water, snow and forcing before
assigning a cause.

## What to borrow from openWEPP

[ADR-0033][adr] adopted the OFE cascade, variable resistance and
TVD–MacCormack solver of [Papanicolaou et al. (2018)][paper]. It was a
choice to reproduce a published formulation with shock tests. The record
does not establish a winner at equal cost against upwind or MUSCL.
[Earlier FARPOINT01][far] had already demonstrated 19-OFE balance before
active Lane D. Its 71% runoff coefficient belongs to that earlier path.

In the [active contract][contract], local rainfall generates excess.
Upstream hydrographs enter as surface boundary conditions without
reinfiltration, and the old daily surface feed is disabled. Exfiltration
feeds routing. Subsurface export stays distinct. The full resistance law
requires skin and form coefficients, element height, concentration and
vegetation drag. Forest's existing aggregate friction cannot uniquely
supply those five inputs. Our trial retains Forest friction and allows
reinfiltration. Both choices can be tested independently of solver order.

### Why the numerical method matters

At a change in slope or resistance, faster water can overtake a shallow
front. A first-order upwind calculation can conserve its volume while
spreading the front enough to change peak shear, opportunity time for
infiltration and sediment delivery. Lane D predicts and corrects each
step with opposing spatial differences. Its total variation diminishing
(TVD) correction limits oscillations around steep gradients. The solver
also bounds each outgoing flux by available water. A mass check alone
cannot establish that the timing or erosion response is right.

The [July numerical investigation][ledger] isolated two failures in
early Lane D. The recorded inlet and outlet differed from the fluxes
used in the predictor and corrector. Skipping the end cells in the
TVD correction also left an uncanceled boundary term that grew under
refinement. Sampling between OFEs was a smaller contributor. Reuse
the corrected face accounting and check committed storage independently.

The [hybrid stepping trial][hybrid] kept explicit steps for active
fronts and tried implicit steps during quiet periods. It saved time
on the H2637 timing fixture but brought no benefit on the three other
selected decks. Include vegetated and disturbed hillslopes when
assessing runtime. A speedup on a single long profile is insufficient.

### Studies and fixtures

| Study or fixture | What it tests and how to use it |
| --- | --- |
| [Cases 1–3][fixtures] and [D9 assessment][d9] | Bare soil, roughness elements and a vegetation strip. Cases 1 and 2 depend on uncertain infiltration inputs. The Case 3 comparison peak exceeds the recorded supply bound. Reference curves are model traces. Keep the [supplement manifest][manifest] and distinguish observations from digitized predictions. |
| [Iwagaki Case 4][iwagaki] | Three impermeable 8 m reaches at 2%, 1.5% and 1% slope, ten seconds of lateral supply. Refined upwind and independently tracked characteristics provide a reference. Under Manning n = 0.009 the corrected solver's peak error was 1.3–2.6% with time to peak within 0.09 s. It still showed bounded variation near shocks. This reference uses a 5/3 exponent. Reproduce that law before comparing against those numbers. |
| [D10B cascade tests][d10] | Check the actual integrated face flux, partial bins and a constructed 19-OFE chain. Keep this numerical fixture distinct from the H2637 deck. The revised limiter follows the primary TVD sources and the correction exchanges equal and opposite face volumes. |
| [July 10 H2637 endpoint][endpoint] | A negative extrapolated outlet during recession required a one-way face before booking discharge. Both modes then routed 10,744 of 12,419 days. [Active balances][balances] report maximum daily relative identity residual 2.74 × 10⁻¹². End-window storage is material. These are archived conservation results, not field calibration. |
| [December Rust study](../../backlog/20261215-lane-d-multi-ofe-surface-routing/evidence.md) | P11 absorbed incoming water on OFE 2 on 2014/290. The prescribed late 10 m³ pulse in the donor solver discharged 7.235 m³ before midnight and 2.457 m³ during six drain hours, leaving 0.308 m³. Preserve late storage and transfers through midnight in Rust. |

The [Rust selector](../../../src/continuous/mod.rs#L2291) already runs
a persistent distributed wave for timed hourly storms and carried water.
Ordinary untimed storms can still take the connected-plane calculation.
Stage 1 extends the former and tests both. The [full Lane D proposal](../../backlog/20261215-lane-d-multi-ofe-surface-routing.md)
remains a separate experiment.

[irs]: https://github.com/wepp-in-the-woods/wepp-forest/blob/47ac4c32faeea81bb99081f955a14c38b815ef4d/src/irs.for#L328-L361
[fin]: https://github.com/wepp-in-the-woods/wepp-forest/blob/47ac4c32faeea81bb99081f955a14c38b815ef4d/src/watbal_hourly.for#L344-L385
[xfin]: https://github.com/wepp-in-the-woods/wepp-forest/blob/47ac4c32faeea81bb99081f955a14c38b815ef4d/src/watbal_hourly.for#L463-L481
[return]: https://github.com/wepp-in-the-woods/wepp-forest/blob/47ac4c32faeea81bb99081f955a14c38b815ef4d/src/watbal_hourly.for#L866-L902
[cases]: https://github.com/wepp-in-the-woods/wepp-forest/blob/b03b7b644b81e961e775778fec672f6aa5e6e8e7/docs/ablation/20260430_uncapped-spectacular_h2637_ofe19-root-cause/artifacts/analysis/stage7_case34_hypothesis_decision.md
[attempts]: https://github.com/wepp-in-the-woods/wepp-forest/blob/b03b7b644b81e961e775778fec672f6aa5e6e8e7/docs/ablation/20260430_uncapped-spectacular_h2637_ofe19-root-cause/notes.md
[brief]: https://github.com/wepp-in-the-woods/wepp-forest/blob/b03b7b644b81e961e775778fec672f6aa5e6e8e7/docs/20260504-stakeholder-watbalance.md
[cap]: https://github.com/wepp-in-the-woods/wepp-forest/blob/b03b7b644b81e961e775778fec672f6aa5e6e8e7/docs/work-packages/20260503-wb05a-h2637-ofe19-hourly-qcap-resolution/artifacts/h2637_ofe19_mechanism_analysis.md
[limiter]: https://github.com/wepp-in-the-woods/wepp-forest/blob/b03b7b644b81e961e775778fec672f6aa5e6e8e7/src/watbal_hourly.for#L993-L1031
[report]: https://github.com/wepp-in-the-woods/wepp-forest/blob/b03b7b644b81e961e775778fec672f6aa5e6e8e7/docs/20260504-stakeholder-watbalance.md#L462-L474
[r01]: https://github.com/wepp-in-the-woods/wepp-forest/blob/b03b7b644b81e961e775778fec672f6aa5e6e8e7/docs/20260504-stakeholder-watbalance.md#L476-L488
[wb97]: https://github.com/wepp-in-the-woods/wepp-forest/blob/b03b7b644b81e961e775778fec672f6aa5e6e8e7/docs/work-packages/20260524-wb97-h2637-runoff-coefficient-regression-source-diff-attribution/artifacts/wb97_phase_d_regression_hypothesis_ranking.md
[wb98]: https://github.com/wepp-in-the-woods/wepp-forest/blob/b03b7b644b81e961e775778fec672f6aa5e6e8e7/docs/work-packages/20260524-wb98-h2637-authority-topology-regression-remediation/artifacts/wb98_phase_e_disposition.md
[carved]: https://github.com/wepp-in-the-woods/wepp-forest/blob/b03b7b644b81e961e775778fec672f6aa5e6e8e7/docs/work-packages/20260525_carved_letter_mofe_closure_gt1000_root_cause_assessment/artifacts/2026-05-25_root_cause_assessment.md
[deck]: https://github.com/wepp-in-the-woods/wepp-forest/tree/b03b7b644b81e961e775778fec672f6aa5e6e8e7/docs/work-packages/20260503-wb05a-h2637-ofe19-hourly-qcap-resolution/artifacts/replays/with_wepp_ui/runs
[oct]: https://github.com/wepp-in-the-woods/wepp-forest/commit/631aed1d1c89ed8fa76c5dc3f2e4258a8f199504
[modern]: https://github.com/wepp-in-the-woods/wepp-forest/blob/b96bfced25b7388e930100693f5549df93375a99/src/watbal_hourly.for#L388-L510
[paper]: https://doi.org/10.1002/2017WR021109
[adr]: https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/docs/decisions/0033-ofe-by-ofe-overland-flow-routing.md
[contract]: https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/docs/specifications/science-contracts/contracts/SC-OFEROUTE-001.md#L291-L298
[far]: https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/docs/work-packages/20260613-mofe-farpoint01-high-ofe-routing-closure-demonstration-001/artifacts/fc-legacy-closure-contrast.md
[fixtures]: https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/docs/work-packages/20260702-mofefid-d01-ofe-routing-scaffold-001/artifacts/validation-cases.json
[manifest]: https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/docs/work-packages/20260702-mofefid-d01-ofe-routing-scaffold-001/artifacts/source-manifest.md
[d9]: https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/docs/work-packages/20260705-mofefid-d9-dval-disposition-001/artifacts/dval-case-disposition.md
[iwagaki]: https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/docs/work-packages/20260706-mofefid-d10b-gap005-source-authority-reconciliation-001/artifacts/iwagaki-case4-evidence.md
[d10]: https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/crates/openwepp-hillslope-orchestrator/src/ofe_routing/d10b_reconciliation_tests.rs
[endpoint]: https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/docs/work-packages/20260710-laned-router-h2637-34yr-negativeoutletbin-defect-closure-001/artifacts/final-disposition.md
[balances]: https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/docs/work-packages/20260710-laned-router-h2637-34yr-negativeoutletbin-defect-closure-001/artifacts/fidelity-and-byte-identity.md
[ledger]: https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/docs/work-packages/20260706-mofefid-d10b-gap005-source-authority-reconciliation-001/artifacts/seam-conservation-ledger.md
[hybrid]: https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/docs/decisions/0037-abandon-hybrid-implicit-stepping.md
