# R · Rock outcrop, Armored Bare and Disturbed OSS

**31 December 2026 · R15 synthesis complete · Private evaluation**

[Campaign board](../../../ROADMAP.md) · [Package index](../README.md) · [Decisions](#decisions-for-review) · [Climate delivery](#climate-delivery)

## R15 · Operator decision

[Interactive review](r15/review.html) · [Scientific synthesis and regression matrix](r15/README.md) · [Blackwood exceptions](r15/exceptions.csv) · [Installed versions and recovery](r13_refresh/README.md)

**Recommendation** — Retain private Disturbed OSS for investigation. Keep existing public defaults and historical projects unchanged. The Cedar outcrop control helped autumn runoff, but replacing the mineral profiles reversed that gain. Changing erosion inputs at fixed water raised Cedar outlet sediment 11.3-fold. Blackwood annual discharge error grew 24 mm/year and four half-hour peaks worsened. The [verified corrections](r13/corrections/README.md) preserve these findings.

**Integration scope** — Merge the reviewed code while retaining private Disturbed OSS evaluation on Forest. Existing public WEPPpy defaults and historical projects stay unchanged. The measured R4d performance is accepted for this campaign. Integration does not authorize a wider rollout.

**Follow-up** — Separate hydraulic and erosion effects before transferring calibrations. Independent basins (R14), rill and interrill runon partitioning, additional calibration and new mechanisms remain open. Review the linked regression matrix and Blackwood exceptions before any decision on public adoption or defaults.

## Scientific question

Does representing the actual downslope sequence of soil, shallow contacts and exposed rock improve Cedar's autumn flood response without losing summer storage or degrading other basins? How much comes from local runoff, displacement of upslope lateral water, subsequent reinfiltration or surface armor under the existing vegetation?

Keep the forcing fixed through the scientific decision. Introduce the new climate workflow during implementation and verify its effects separately. A better hydrograph with different weather cannot establish a geological mechanism.

**R0 decision** — [Explore Cedar](r0/inventory.html) · [Evidence and replay](r0/README.md) · [Transition inventory](r0/results/transitions.csv)

The Cedar Map control reproduces the earlier screening estimates. The survey implies 8.00% outcrop by area. Removing the mineral storage assigned to that share would remove 80.2 mm of capacity. Direct liquid supply after subtracting proportional existing exports represents 11.1% of the signed autumn flood deficit. The remaining question is how much upslope water could resurface and how much would infiltrate again.

**R1 decision** — [Explore the paired hills](r1/hillslopes.html) · [Methods and replay](r1/README.md) · [Cohort results](r1/results/impact.csv) · [Cover reconstruction](cover.md#r1-reconstruction)

All 102 historical passes reproduced GW8. Among 68 candidates, assigning the leading survey unit to each OFE increased cumulative autumn surface plus lateral delivery 1.59% by area. Delivery rose on 25 hills, fell on 34 and held steady on nine. The change equals 5.52 mm spread over Cedar before routing. Hills 612 and 733 show opposite September water changes exceeding 200 mm despite less than 5 mm change in pore capacity. Both assignments still give mineral storage to bedrock. Preserve each as a control.

**R2 decision** — [Follow the water](r2/transfers.html) · [Methods and replay](r2/README.md) · [Cohort results](r2/results/groups.csv)

For the 68 transition hills, fractional exposure with lateral inflow admitted to the remaining soil (D0) raised cumulative autumn delivery by 322.92 mm relative to B. Returning all lateral arrivals at the 71 selected contacts (D1) raised it by only 10.52 mm. D1 began the weeks drier and stored an additional 311.2 mm over those weeks compared with D0. In November 1999 all 1,127 m³ diverted at hill 149 reached its toe. Only 25.1% of the 460 m³ diverted on hill 793 got there by day seven. R2 ends at the hill toe. R4 below provides the later Cedar routing results.

**R3 decision** — [Explore surface armor](r3/armor.html) · [Methods and checks](r3/README.md) · [Selection replay](r3/results/decisions.csv) · [Sediment budgets](r3/results/groups.csv)

None of Cedar’s 1,904 OFEs qualifies for automatic Armored Bare. The existing canopy stays in place. Across 68 transition hills, D0 annual sediment delivery was 16.67 t with loose fines, 12.61 t with protected fines and 12.15 t on intact rock. Protection reduced delivery on 67 hills with identical water histories. Hill 143 accounted for 36% of the reduction. No paired history reported interrill sediment. At 100 mm random roughness the existing delivery factor was zero throughout three interval probes. These results establish sensitivity to rill erodibility. They cannot qualify raindrop shielding for smoother surfaces.

**R4 decision** — [Cedar outlet](r4/cedar.html) · [Methods and checks](r4/README.md) · [Floods](r4/results/flood_scores.csv) · [Sediment](r4/results/sediment.csv) · [Costs](r4/results/cost.csv)

Carry D0 as the primary sensitivity for review. Across 23 autumn floods, intact rock under existing management improves volume in 22 weeks and reduces misses from 12 to eight. It recovers 11.1% of the historical volume deficit, with 62.3% of that gain arriving before the observed peak. Normalized shape improves in five weeks. Diverting all lateral arrivals at the selected contacts performs worse on autumn volume. September soil storage falls 39.5 mm in D0 against A. Summer low flows remain high.

The proxy soil on 15 hills accounts for more of the hill sediment change than exposing the rock. Across the full history the channel share of outlet sediment increases from 43.3% to 53.5%. No matched sediment observations validate that shift. The hill batch took 7.6% longer and the median routing increase was 8.6%. Both exceed the proposed 5% allowance. No additional routing domains were introduced.

**R4a decision** — [Performance report](r4a/performance.html) · [Methods and results](r4a/README.md) · [Annual storage](r4a/results/annual.csv) · [Transfer counts](r4a/results/cross.csv)

Return-only sediment sweeps used 0.61 s across 15 D0 hill histories. Mixed sweeps used 334.62 s. All 30 instrumented histories and both complete route outputs matched their archived counterparts. The full D0 scan confirmed zero export in 97.5% of surface events. Their ten-minute zero class values occupy 773.7 MiB in the largest decoded year. R4c measures the process memory and timing consequences.

**R4c decision** — [Compare the readers](r4c/reader.html) · [Methods and replay](r4c/README.md) · [Annual memory](r4c/results/annual.csv) · [Watershed measurements](r4c/results/routes.csv)

Compact storage preserved the checked inputs and routed outputs across Cedar A and D0. The largest decoded D0 year fell from 1,023.8 to 246.6 MiB. Peak process memory with annual reads fell 52.6% for D0 and 33.7% for A. At the same 4,096 MiB target, read-ahead could hold the entire compressed remainder of D0 during the validation pass. The initial scan and later decoding still dominate reader time. Keep HBP 3.0, compression and the writer unchanged.

**R4d decision** — [Interactive performance report](r4d/performance.html) · [Results](r4d/README.md) · [Reproduction](r4d/methods.md)

The compact reader reduced peak process memory by 51.5% on the same D0 passes. Routing compact D0 against frozen A took 4.51% longer at the median of five pairs. That meets the 5% ceiling with little margin. The single measured hill pair took 13.62% longer for D0, above the 5% screening limit. The 155 five-OFE hills account for 74.6% of the net increase in CPU time. All three archived cases matched, including D1. The 2.x admission boundary is preserved. Keep the reader in scratch and retain HBP 3.0.

**Operator decision, 29 December 2026.** Close the performance investigation for this campaign. Carry the measured overhead and the uncertainty of a single hill pair into R5. The hill result remains above the original screen. No further profiling, optimization or timing pairs are planned. Production adoption remains a separate decision.

**R5 decision for review** — [Interactive synthesis](r5/decision.html) · [Recommendations and methods](r5/README.md) · [Matched water budget](r5/results/budget.csv) · [Year sensitivity](r5/results/omit_year.csv)

Across the 7,942 matched days, 466.78 of the 496.33 mm added by D0 arrived within the 100 flood windows. A already delivered 4,979.55 mm too much outside those windows. The aggregate volume bias grows from +2.04% to +2.82% even as flood volume improves. Removing one peak year at a time gives 10.72–11.43% recovery of the autumn deficit. September soil storage and normalized flood shape remain concerns.

Recommend geological precedence, per-OFE soil assignment and the D0 intact fraction under existing management. Admit lateral water to the remaining mineral area. Force resurfacing only where there is no soil receiver. Keep automatic Armored Bare eligibility unchanged and defer runon partition. Carry the R4d compact reader into R8 with HBP 3.0 and its legacy admission checks. The experimental sidecars support flux replay only.

**R6 · [Joint contracts and replay](r6/README.md)** — [Survey and soil](r6/soil.md) · [Climate and selection](r6/climate.md) · [Reference manifest](r6/manifest.json). The [national fallback study](../20261229_rock_soil_builder/rs1/study.html) supports local completion before wider borrowing. Restrict last-resort substitutes to identified mineral area and keep them in review. Hold unresolved mixtures. The Cedar Aschoff sensitivity alone reduces hill supply by 11.90 t/year, with hills 143 and 790 accounting for 63.1% of the net proxy effect.

**R7 · [Producer verification](r7/README.md)** — [National soil decisions](../20261229_rock_soil_builder/rs4/national.html) · [Methods and exceptions](../20261229_rock_soil_builder/rs4/README.md). Every national key received a decision. The service and independent projection agreed on 19,948 rows. The offline adapter reproduced both R6 weather inputs for each of three providers.

**Representative soil decision, 29 December 2026.** Keep the largest eligible mineral component. Preserve selected and excluded identifiers, reported shares and exclusion reasons in the [soil build artifacts](r7/README.md#audit-a-staged-soil). An excluded component's relative size does not require review.

**R8 · [Forest implementation and checks](r8/README.md)** — [Soil v2 migration](../../run-files/v1/soil.md#soil-v2) · [Full histories](r8/results.csv). Seven fractional Cedar controls reproduced all 61,362 days of decoded water and sediment. Two mineral-only controls retained identical pass bytes. The compact reader matched 22,721,472 archived hill-days. Fully exposed contacts conserved water but changed sediment export by −0.64% on 149 and −8.24% on 793 relative to R2 C. The earlier experiment retained a placeholder soil. R8 uses canopy demand without root uptake and upstream texture for sediment transport over rock.

**R9 · [Prepared projects and verification](r9/README.md)** — [Effective inputs and outlet totals](r9/results.json) · [Multiple OFEs](r9/multi.json) · [ERA5-Land comparison](r9/donors.json) · [Two-year offline replay](r9/README.md#two-years-of-retrieved-air). All 12 combinations of three synthetic humidity sources, two weather choices and two spatial assignments ran through hill and watershed controls with identical daily weather within each pair. A five-OFE test retained the soil sequence. Replacing one unit with unresolved 61829 blocked publication. These were private qualification projects, separate from the installed stack.

**R10 · [Disturbed OSS in Config Builder](r10/README.md)** — [Inventory and outputs](r10/results.json) · [Forest handoff](r10/handoff.md). Six new projects reproduced the corresponding shared-series R9 controls. Both gridMET forks repeated those results and survived an unsuccessful soil rebuild and archive restore. Three further runs used cached ERA5-Land temperature through the outlet. The direction of the hourly response depended on the donor. The isolated recipe has no ordinary registration.

**Operator decision · 30 December 2026** — Keep the verified R10 stack in isolated development. Performance is accepted as measured. Independent basin validation moves to follow-on work. [Complete CONUS coverage](../20261229_rock_soil_builder/conus.md) is mandatory in the next producer. Every signal of surface rock or exposed rubble must influence parameterization. Missing rock protection is a working explanation for excessive simulated sediment on shallow California soils.

**[RS5 regional verification](../20261229_rock_soil_builder/rs5/README.md)** · [Interactive soil and sediment comparisons](../20261229_rock_soil_builder/rs5/regional.html). All 4,239 OFEs loaded. The coverage harness reproduced the nine R10 controls. Increased surface delivery can offset the reduction in fresh sediment supply.

**[R11 · Private Forest deployment](r11/README.md)** · [Pins](r11/inventory.json) · [Recovery and acceptance checks](r11/methods.md). The paired worker now uses the continental policy directly. All nine R10 controls and the two queued gridMET comparisons matched. R10 withdrawal preserved authorized reports. R11 restoration produced fresh generations. Shared services and public defaults stayed unchanged.

**[R12 · Cedar Creek interactive comparison](r12/cedar-replay.html)** · [Findings](r12/README.md) · [Methods](r12/methods.md) · [Sediment correction](r12/numerics.md). The earlier Cedar controls reproduced. With archived weather and management, the continental build moved more water to recharge. The deficit across 23 autumn flood weeks grew from 39.7% in the earlier fractional outcrop experiment to 46.3%. Changing three erosion inputs alone increased 24-year hillslope sediment export from 525 to 19,448 tonnes under identical water histories. Cedar sediment here is a modeled sensitivity.

**[R12a · Cedar hydraulics and sediment flushing](r12a/cedar-hydraulics.html)** · [Findings](r12a/README.md) · [Methods](r12a/methods.md). Restoring mapped lower-boundary conductivity reduced mean recharge by 292 mm/year and increased September soil storage by 58 mm. The autumn flood deficit fell from 46.3% to 39.0% and summer bias from +50.9% to +29.7%. Separate tracers on the original R12 runs showed that adding half of surveyed rubble to exposure increased the opening bed contribution in 289 of 296 date-matched episodes. Only 0.58% of C episode export was resting on a channel bed at episode opening. The earlier erosion lookup comparison explains most of the change in load.

**[R12b · Cedar conductivity map and flood hydrographs](r12b/cedar-boundary.html)** · [Findings](r12b/README.md) · [Methods](r12b/methods.md). A uniform 0.059168 mm/h matched the whole-area mean of the project map. Relative to the 0.10 mm/h run, the lower uniform value reduced the autumn deficit from 46.3% to 37.0% and summer excess from 50.9% to 25.8%. The map improved four of 23 autumn volumes over this new control. Opposite responses across hills make the map important for studying sources. In eight dry summer low weeks, recharge continued at 1.02 mm/day under the lower uniform setting. Check soil drainage alongside groundwater recession.

**[R12b follow-up · Cedar autumn floods and soil anisotropy](r12b/anisotropy/cedar-anisotropy.html)** · [Water balance, evidence and replay](r12b/anisotropy/README.md). With 75% mineral depth and 20% deep seepage fixed, 30/1 improved hydrograph shape in 20 of 23 autumn weeks. The volume deficit stayed near 28% and missed peaks increased from five to eight. The 30/3 history reduced mean stored soil water by 102 mm and annual ET by 37 mm relative to 10/1. Its autumn deficit reached 36%.

**Cedar closeout · 30 December 2026.** End the hydraulic investigation here. Retain 10/1 as the comparison reference. Keep 30/1 as evidence about timing and set aside 30/3. The 30/1 history reduced autumn daily error in 17 of 23 weeks while leaving the volume deficit essentially unchanged. The higher lower-horizon ratio in 30/3 reduced ET in all 22 years. Soil depth, deep seepage, lower conductivity and anisotropy remain experimental settings. Carry no Cedar calibration into Blackwood or the production defaults.

**[Private Forest refresh](r12_refresh/README.md)** · [Pins](r12_refresh/inventory.json) · [Reproduction and rollback](r12_refresh/methods.md). The R12 service set used Forest-RS `5c7f9717` with WEPPpy `d84c01172` on `feat/r10-disturbed-oss`. Both affected hills reproduced all 40 R12 files. The daily and hourly gridMET projects retained their water and sediment results through rollback and restoration. The [operator workflow](https://github.com/rogerlew/wepppy/blob/5c60cd34e528bb6eeb3400fe67fd49f4c22a942f/docs/work-packages/20261226_forest_rs_soils/artifacts/r11.md) still requires prepared sources and a private queue submission. Authenticated API and Browse checks passed. Interactive sign-in remains unverified because of CAPTCHA. Shared services remain unchanged.

**[R13 · Blackwood comparison](r13/README.md)** · [Interactive hydrographs and review flags](r13/blackwood.html) · [Methods](r13/methods.md) · [Approved limits](r13/plan.md). The 1980–2025 reference reproduced all 601 hill passes and all 17 watershed Parquets. Revised profiles improve daily NSE from 0.732 to 0.758 but increase the discharge surplus by 24 mm/year. Twenty-one of 50 flood weeks and four of five half-hour peaks trigger review. Snow changes little. Neither revised case reaches the observed 99th percentile of sediment load. The erosion lookup changes measured-period delivery by just 0.16 t at fixed water. Surface conductivity falls on 98% of area. Preserve source anisotropy at the 200 mm split. A generic override changes 635 isotropic splits.

**[R13 corrections](r13/corrections/README.md)** · The distributed report now preserves zero ice at thaw. CLIGEN publishes all 12 climate pairs at the existing text width. The six affected Daymet replays on archived soils reproduce all Forest files. The [R13 private integration](r13_refresh/README.md) installs both corrections in the four Forest development services.

**Follow-on investigations** — The [R15 review](r15/README.md) retains the Blackwood annual discharge and flood exceptions. Isolate upper conductivity before attributing the response to rock. Treat the [hill 24 deposition limit](r12a/methods.md#water-experiment) separately before fitting mapped sediment. Check hillslope supply before channel calibration. Fully exposed transport and independent basins remain follow-on work.

## Phase 1 — Individual hillslopes and Cedar

Use archived outputs first, then scratch inputs and experimental Forest-RS builds. Preserve the original caches and production checkouts. No cross-repository changes, climate replacement or calibration in this phase. Each stage delivers its own standalone interactive HTML report, methods, generator, input and output hashes, machine-readable results and an explicit decision. R0 uses archived histories. R5 reuses the archived evidence without additional model runs.

| Stage | Work and exit evidence | Interactive report |
| --- | --- | --- |
| R0 | Reproduce the current soil assignments, survey inventory, area and flood controls. Publish a keyed transition list with exceptions. | [Inventory](r0/inventory.html) · Watershed maps, component tables and storage accounting |
| R1 | Reconstruct the **full identified hillslope set** with spatial soil assignments and complete controls. Explain differences by terrain, location and material. | [Hillslopes](r1/hillslopes.html) · [Methods](r1/README.md) · Linked maps, longitudinal profiles, horizon sections and event selector |
| R2 | Isolate soil depth, local rock supply and lateral resurfacing. Follow water to the next infiltrating soil or hill outlet. | [Water paths](r2/transfers.html) · [Methods](r2/README.md) · Hourly flux diagrams and cumulative volume ledgers by OFE and cell |
| R3 | Compare surface armor over the same geology with [vegetation cover held fixed](cover.md). Quantify water and sediment supply. | [Surface armor](r3/armor.html) · [Methods](r3/README.md) · Paired water, energy, erosion, deposition and transport plots |
| R4 | Route retained candidates across Cedar. Compare event shape, seasonal storage, annual partition, sediment, speed and memory. | [Cedar outlet](r4/cedar.html) · [Methods](r4/README.md) · Observed and simulated outlet hydrographs, duration curves and event distributions |
| R4a | Identify the cost of clean transfers and zero export. | [Cedar performance](r4a/performance.html) · [Methods](r4a/README.md) · Full inventory and paired hill profiles |
| R4b | Defer streamlining pure return. | Closed for this campaign under the R4d operator decision. |
| R4c | Compact confirmed zero export in memory. | [Reader comparison](r4c/reader.html) · [Methods](r4c/README.md) · Cedar annual and read-ahead runs |
| R4d | [Qualify the retained optimization](performance.md) without changing water, sediment or timing. | [Hill and watershed costs](r4d/performance.html) · [Decision and evidence](r4d/README.md) |
| R5 | Synthesize evidence, sensitivity bounds, failed alternatives and costs. Identify the smallest defensible implementation. | [Decision report](r5/decision.html) · [Methods and open decisions](r5/README.md) |

Follow the [viewer guide](../20261223_pages_viewer/package.md). Use shared report styling, dates, tested revisions, units, common scales, observation quality flags, keyboard controls, downloadable values and an offline copy. Provide links back to this package and between stages. Verify desktop, mobile and offline use. Reuse plotting code and reduced data. Keep detailed diagnostics in scratch.

### R0 · Controls and survey evidence

1. Recover the **GW8 Cedar Map recharge** control and its actual hillslope inputs. Preserve distributed D6, hourly Harder–Pomeroy and pack, frost, management, soil adjustments, precipitation, channel routing, groundwater and sediment settings. Use the 1980–2003 history with the observation comparison from 1 January 1982 through 29 September 2003 at USGS 14139700. Preserve the original masks and report estimated observations. Keep D7b A, prior Rust and `wepp_260430` as separately identified references where available. Do not mix their water histories.
2. Reconcile 864 hillslopes, 1,904 OFEs and the prior 192,583 hillslope pixels. Crosswalk WEPP, TOPAZ, OFE order, distance to channel, original raster pixels, mapped area, effective modeled area, management and slope file. Check that distance and OFE numbering use the same direction. Identify partial pixels, missing coverage and area discrepancies.
3. Compare archived cache rows with the same vintage of complete SSURGO data where possible. Retain all component shares, map-unit keys, restriction rows and depths, horizon tops and bottoms, designations, measured conductivity, flags and missing values. Audit truncation to major components, defaults, Rosetta substitutions, first-horizon handling and downstream minimum-depth extension. Keep missing evidence distinct from a confirmed absence of restrictions.
4. Reproduce or revise the operator's preliminary estimates of 8.0% exposed rock from raster weighting, 8.36% using historical OFE assignments, 80.2 mm of assigned pore storage and about 11% of the aggregate autumn deficit from additional direct runoff. These are screening estimates. A storage difference is not an event water source. Preserve gross supply, displaced existing exports and signed outlet deficits separately.

### R1 · Full cohort and terrain

The [R0 manifest](r0/README.md#transition-cohort) supersedes the preliminary counts below. A strict downstream majority and an entirely forested upstream pixel mask recover the reported 7 and 54 hills, with hill 790 in both. The previous 54 IDs were unavailable. Retain four more forest-managed hills with mixed upstream cover and four additional plurality cases. Use all 71 contacts on 68 unique candidate hills.

The reported transition into a majority 61829 footprint has the following starting crosswalk. Recover **all 54 additional reported 61859 cases** from the spatial data as well. Publish the union, intersection, missing IDs and all transitions per hill. Keep both the original and corrected lists if reconstruction changes membership. Never infer 61 unique hills from two counts.

| WEPP | TOPAZ | Upstream → receiver |
| ---: | ---: | --- |
| 143 | 651 | 3 → 4 |
| 149 | 671 | 4 → 5 |
| 178 | 801 | 1 → 2 |
| 790 | 3461 | 2 → 3 |
| 793 | 3471 | 1 → 2 |
| 796 | 3481 | 2 → 3 |
| 862 | 3761 | 2 → 3 |

Recover the original selection logic separately for each group. Report majority, plurality and ties, including cases with rock mapped on both sides. The footprint selection is for investigation only. Include hill 1 as a historical diagnostic, verify its exposure and add matched soil-only controls spanning the slope range. Carry every identified hill through R2–R3. Use 149 and 793 as illustrations of terminal and interior receivers.

For each hill preserve all OFEs and slope breakpoints. Plot elevation against physical distance, local gradient and changes in gradient across each contact. Show area, length, relative position, upslope contributing area, depth to restriction, estimated rock share, land cover and remaining downslope soil length. Compare steepening, flattening and nearly uniform profiles, source area and distance to outlet. Report continuous relationships alongside groups and both area-weighted and hill-weighted summaries. Do not let multiple transitions on one hill count as independent floods.

Reconstruct **two distinct quantities**. The share of pixels in map unit 61829 differs from the share of exposed rock in those pixels. Estimate OFE exposure as the sum over map units of footprint area fraction times mapped outcrop component fraction. Verify reported shares of 55% in 61829 and 25% in 61859. Retain unmapped shares and uncertainty. Soil components are not spatially resolved inside a survey polygon. Keep rubble, coarse fragments, soil over shallow bedrock and exposed rock separate.

**Cover decision.** Keep the assigned vegetation and canopy inputs in R1–R5 and the corresponding production design. Do not convert a forest OFE to Armored Bare or cap tree cover at the soil-bearing fraction. Plot the [NLCD, MRLC and RAP comparisons](cover.md) as context in R1 and R3. The observed differences do not supply a canopy correction. Verify unchanged cover and management inputs alongside the hydraulic and erosion contrasts.

### R2–R3 · Attribution and invariants

Run matched histories from the initial state. Inspect October 1994 and November 1999 in detail and summarize the existing autumn windows across the cohort. Retain both generated surface runoff and terminal delivery. Test a small analytical plane first, including unequal areas, a shallow receiver, zero soil, thaw, a terminal outcrop and outcrop followed by deep soil.

| Contrast | Hold fixed or measure |
| --- | --- |
| A → B · Historical assignment to representative soil per OFE | Preserve historical horizon rules and management. Isolate spatial reassignment. |
| B → C · Honor geological contacts | Remove fictitious mineral horizons and prevent their reintroduction through depth expansion. Keep the original conductivity test for real soil. Label whole-OFE consequences of dominant outcrop explicitly. |
| C → D · Fractional exposure | Restore the representative soil-bearing component on the remaining area. Quantify storage and local infiltration separately. Include a fully exposed end member. |
| D · Connectivity bounds | Compare recorded inflow with local supply alone and with a conservative resurfacing case. Use the same opening stocks for diagnostic exchanges. Account for water that reinfiltrates, arrives later or remains stored. |
| D → E · Armored surface | Hold geology, forest management and vegetation cover fixed. Vary surface armor and sediment availability on the exposed fraction only. Retain existing whole-unit Armored Bare assignments as controls. |

- Close water by volume at each transfer. Track input by origin, donor debit, receiver credit, any blocked outflow, surface return time, reinfiltration, terminal lateral delivery, basal recharge, snow, ice, ET and storage change. Distinguish restrictive-layer transmission from profile depth. Never count the same incoming volume as lateral delivery and surface return. Preserve HBP 3.0 ownership.
- D6's [overlap map](../../../src/continuous/d6.rs) expects a positive receiving cell. Test an explicit soil-free boundary before calling it. An empty mineral profile is different from a shallow last cell. For an impermeable end member, route admitted lateral arrivals without a soil receiver to the surface at the earliest causal exchange. Bound partial connectivity separately. Component percentages alone cannot locate interception paths.
- Use a parallel exposed fraction within an OFE as the first candidate. Account for soil storage, roots and available erodible substrate once over soil area. Keep vegetation interception and snow forcing intact in R2. Trace frost, snow release and ET when the soil area vanishes. An intact surface may pass or deposit incoming sediment even when local mineral detachment is zero. Close sediment by source and class.
- R3 must reproduce the current selection rule and the reported absence of Armored Bare at Cedar before trying alternatives. Disturbed key 998 uses a bundled 1 mm/h surface conductivity. Treat this as an existing management input, not a measured bedrock property. Do not apply the surface override twice or translate a rock component percentage into wholesale canopy removal. Retain manually assigned management and explicit exclusions.

### R4–R5 · Watershed decision

Run the full sequence of retained cases from the same forcing and initial conditions. Include a spatial-only comparison and an unchanged-management geological comparison even if another candidate scores better. Reuse only proven identical unaffected hill passes. Regenerate affected histories and reroute the network. Verify a full rebuild on the finalist.

Reproduce the 100 observed flood windows including the 23 October–November events before comparing. Fix the seven-day dates around observed peaks, valid-day policy, ties, overlapping windows and the original miss definition. Report observed-peak-day flow, nearby maximum and lag, daily MAE, volume error, three-day recession, days above half the observed peak, normalized shape and misses. Avoid double counting overlapping windows in cumulative budgets. Include rank, frequency, duration and magnitude for sediment, reporting modeled sensitivity separately when sediment observations are absent. Compare autumn wet-up, summer lows, snow, ET, soil water, groundwater, annual delivery, source partition and uncertainty. Use NSE and KGE as diagnostics.

Keep nonnegative physical stocks, deterministic replay, equivalent management regrouping and closed water and sediment balances as hard checks. Preserve the existing routing domains when representing rock fractions.

Use the [R4d measurements](r4d/README.md) in R5. Report hill and watershed costs separately and distinguish memory savings from elapsed time. Keep HBP 3.0 unchanged. The [watershed benchmark protocol](../../requirements/groundwater.md#watershed-runtime-budget) remains in effect for releases.

**Stop after R5.** Decide independently whether to retain geological classification, OFE reassignment, fractional hydraulics, lateral resurfacing and revised armor. Document uncertainty and rejected cases. A verified input error can merit correction even if it explains little of Cedar's flood deficit. No new fitted rock parameter or user-selectable runoff mechanisms.

## Phase 2 — Implementation

R8 includes the [compact reader](r4d/candidate.patch). Preserve exact-zero classification, water timing, gross ledgers, 2.x admission and annual reads by default. No pass-format migration is scheduled.

Use the [R6 integration manifest](r6/manifest.json) and [owner gates](r6/README.md#owners-and-next-steps) across soil-data-access, WEPPpy, wepppyo3, cligen-rs and Forest-RS. Each repository owns its implementation plan and qualification receipt. Require both soil and climate evidence before R10.

| Stage | Ownership and deliverable | Acceptance |
| --- | --- | --- |
| [R6 complete](r6/README.md) | Joint contracts and reference fixtures. Use RS0–RS1 to define the versioned survey API, geological precedence, measured values, units, optionality, donor rules and fallback errors. Define mapping provenance, climate profiles and migration. | The same fixtures have unambiguous expected service, producer and reader results, including unsupported combinations. |
| [R7 local evidence](r7/README.md) | **soil-data-access** delivers the revised survey profile. **wepppyo3** classifies materials before defaults and Rosetta. **WEPPpy** acquires evidence, versions the cache, maps it to OFEs and writes profiles. | RS2–RS4 verify API parity and national coverage including 61829, 61859, soil over R, weathered contacts, multiple restrictions, zero conductivity and incomplete surveys. Unaffected units preserve their results. |
| [R8 local, C review](r8/README.md) | **Forest-RS** implements accepted receiving boundaries, specialization, retention, root, frost, energy, transport and erosion accounting. | Match accepted R2–R3 controls, including zero soil and fractional endpoints. Verify mineral-area identity, restart, budgets and R4d reader parity. |
| [R9 prepared projects](r9/README.md) | **WEPPpy** integrates the revised Disturbed land-use mapping, the native producer and preparation with **Climate NoDb** and the paired executable inventories below. | Independent soil and climate fixtures reach actual hill and watershed inputs. Check stale caches, rebuilds, forks and output identity. |
| [R10 local](r10/README.md) | **WEPPpy** adds the **disturbed-oss** preset (Open Source Science), backed by a qualified Forest-RS pair, revised Disturbed mapping, accepted geology, CLIGEN-RS and a choice of weather reconstruction. | Create fresh projects through Builder and supported APIs. Inspect effective inputs, reproduce pinned local results, verify legacy projects and package the Forest deployment and rollback. |

### Soil and land-use contract

- Follow the [RS sequence and review gates](../20261229_rock_soil_builder/package.md#sequence-and-review-gates). Keep the local GeoPackage as the independent reference for the revised API. Review national exceptions before RS5 project integration and retain the RS5 verification receipt. The [CONUS coverage decision](../20261229_rock_soil_builder/conus.md) governs the producer after R10.
- Start from the [WEPPpy Forest survey contract](https://github.com/rogerlew/wepppy/blob/0f916a89a/docs/schemas/forest-rs-soil-producer-contract.md), [Forest soil reader](../../run-files/v1/soil.md), [Armored Bare policy](https://github.com/rogerlew/wepppy/blob/0f916a89a/docs/adrs/ADR-0179-armored-bare-pilot.md) and [selection decision](https://github.com/rogerlew/wepppy/blob/0f916a89a/docs/adrs/ADR-0180-armored-bare-soil-majority.md). Reconcile WEPPpy local Rosetta work `74df7e3d8`, [wepppyo3 9a3b669](https://github.com/wepp-in-the-woods/wepppyo3/commit/9a3b669cb6fda8afb36c900f1d3eba4262f4236c) and the GW8 runner against the actual integration base. Verify release status before depending on any checkout.
- Preserve horizon designation, component identity and percentage, all applicable restriction kinds and measured depths, source vintage and units across cache and native boundary. Invalidate or reacquire incomplete caches explicitly. Distinguish a missing value from measured zero. Never send known consolidated rock through the mineral-soil estimator. Keep the conductivity rule for mineral horizons and prevent depth extension across a confirmed contact.
- Keep geology on the immutable base. Mutations change specialization only. Test ordinary and multiple OFEs, Disturbed and override paths, NoDb soils, the soil database, `soils.parquet`, serialization, regenerated runs and output reports. Produce a versioned map derived from `disturbed-rs.json` and a key-by-key change list including natural Bare, forest, manual overrides and Armored Bare. Preserve historical maps and presets. Defer new fire-response physics.
- If the accepted representation cannot round-trip through V7778, require a new soil schema and a direct Forest-RS reader path for that feature. Preserve the old reader and exact compatibility exports for representable profiles. Reject lossy staging of exposed rock as artificial soil. Verify this on the installed runner, which may still stage only `.sol`. Retain HBP 3.0 for unchanged layouts and semantics. Version any on-disk change to event structure even when all decoded fluxes agree.

### Climate delivery

**Existing work.** WEPPpy branch `docs/cligen-rs-integration` contains the [CLIGEN-01 plan and implementation](https://github.com/rogerlew/wepppy/blob/0f916a89a/docs/work-packages/20261223_cligen_rs_integration/package.md). The [selection contract](https://github.com/rogerlew/wepppy/blob/0f916a89a/docs/schemas/cligen-executable-selection-contract.md) already pins generator and observed input policy at creation. Its daily mapping retains raw v2 and stages selected text. Extend this path through NoDb to the **effective typed climate consumed** by Forest. Reporting Parquet and a raw generator artifact do not establish what ran.

**Recommended user choices for the new preset.** Present named controls. Keep product versions, input profiles and generated schema versions independent. The [R6 selection contract](r6/climate.md) pins the labels and effective paths for qualification.

| Builder choice | Prepared weather per series | CLIGEN-RS generation profile | Forest input |
| --- | --- | --- | --- |
| Daily (choice v1, recommended default) | One mapped daily Parquet supplying humidity extrema or Daymet vapor pressure | `observed_parquet_v1` | Standalone `.cli.parquet` **schema v2**, smoothed temperature |
| Hourly temperature with ERA5-Land (choice v2) | Same daily humidity inputs plus UTC hourly air Parquet | `observed_hourly_parquet_v1` | Standalone `.cli.parquet` **schema v3** with `hourly_air_c`, omit `inputs.hourly_temperature` |

[Forest accepts text, v2 and v3](../../run-files/v1/README.md#climate-parquet-v2). Raw climate Parquet **schema v1 is unsupported**. Preserve existing projects' text route. If v1 is intended to mean historical CLIGEN text, identify that explicitly and add a matched typed daily comparator before attributing differences to hourly timing. Never alias v2 schema to hourly weather.

#### Daily humidity extrema for both choices

**Operator decision for disturbed-oss.** Require a daily humidity pair on every forcing date in the generated climate, including `observed_parquet_v1` with smoothed temperature. The hourly option uses the identical pair. Daily dew point alone is insufficient as the observed source policy. Keep the scalar dew point for existing melt and ET calculations. The current WEPPpy adapters at `0f916a89a` already map gridMET RH extrema but bind Daymet and historic PRISM to `daily_tdew_v1`. That binding can synthesize RH extrema from dew point but discards the opportunity to use source VP or VPD. Change those bindings for the new preset. Preserve historical projects.

Use [Forest's MELODIST H4 calculation](../../run-files/v1/README.md#hourly-humidity-for-precipitation-phase) for the paired study. Record the input method and generated `humidity_method` separately. The proposed mappings use liquid saturation pressure `es(T)` in Pa and temperatures in °C.

| Daily source | Observed producer path | Generated pair for `melodist_h4_v1` |
| --- | --- | --- |
| gridMET | Map the supplied `rhmin_pct` and `rhmax_pct` directly with `melodist_h4_v1`. | Preserve both supplied extrema in percent. |
| Daymet | Supply the original positive `vp_pa` with `daily_vp_v1`. Reuse CLIGEN-RS's existing conversion under constant daily vapor pressure. | RHmax = min(100, 100 × VP / es(Tmin)). RHmin = min(100, 100 × VP / es(Tmax)). Mark both as derived. |
| Historic PRISM | Convert VPDmin and VPDmax to Pa using declared units. Prepare both RH columns in WEPPpy and bind `melodist_h4_v1`. | RHmax = 100 × (1 − VPDmin / es(Tmin)). RHmin = 100 × (1 − VPDmax / es(Tmax)). |

For PRISM, carry the [D7a endpoint exception](../20261227_subsurface_hydrology/d7a/prism/h4.py) into qualification as specified in R6. Flag reversed deficits and impossible RH pairs. Where the R6 exception applies, derive both endpoints from the day's mean dew point using VP = es(Tdew), log the date, original values, reason and replacement, and report the frequency. Reject missing source fields or unresolved pairs. Never silently substitute a dew-point-only series. Preserve the historical experiment separately from the proposed producer policy.

**Acceptance.** Check `0 < rhmin_pct ≤ rhmax_pct ≤ 100` and the method in every effective hill and channel artifact, including padded dates. Compare v2 and v3 pairs on the same daily source. Hold scalar dew point and air temperature fixed while varying a valid RH pair in a wet near-freezing fixture. Verify the predicted H4 vapor pressure and Harder–Pomeroy partition independently, including the receiving day's pair after midnight. Verify unchanged daily melt and ET inputs. Distinguish source-provided, derived, saturation-capped and exception days in receipts.

**C1 · Capabilities and selection, R6.** Use the [WEPP sidecar pattern](https://github.com/rogerlew/wepppy/blob/0f916a89a/docs/schemas/wepp-executable-selection-contract.md) with the existing approved CLIGEN release inventory. Require a digest-bound, versioned CLIGEN sidecar declaring supported generation profiles, input bindings, output schemas, hourly variables, reconstruction method and required clock. Verify release identity, trusted path, digest and schema independently of the declarations. Require compatible reader declarations in both Forest executables. Intersect these capabilities with source coverage and deployed builder availability. Do not infer support from a filename, version ordering or an adjacent unchecked JSON file. The installed 6.0.0 contract alone does not establish hourly support.

Show availability and reasons in Builder. Persist one validated choice in the existing project-owned climate settings and expose the effective path in Climate NoDb, build receipts, UI and exports. Preserve absent settings on old projects. Bind the choice, input identity, seed and producer/consumer versions at job submission, worker start and publication. Reject stale, malformed, mismatched or unsupported combinations before replacing good results. Test old sidecars without the new features, deliberate binary swaps and mixed worker releases. Never downgrade hourly requests silently.

**C2 · ERA5-Land builder, R7–R9.** WEPPpy owns acquisition and preparation. Begin with the prior [ERA5-Land timing experiment](../20261225_climate_v2/timing/README.md) and [six-airport results](../20261225_climate_v2/package.md). The cligen-rs H4 handoff is local revision `b63800b` on `feat/observed-hourly-parquet`, specification `docs/specifications/SPEC-OBSERVED-HOURLY-PARQUET.md`. Verify a published capable executable before deployment.

1. Build one reusable hourly 2 m air-temperature pipeline for **Daymet, gridMET and historic PRISM**, using existing centroid and spatially distributed daily adapters. Record product, provider, retrieval identity, coordinates, sampling rule, elevation, input units, timezone, masks, dates and checksums. Select and record one consistent donor mapping per series. Compare nearest cell with interpolation on relief and boundary cases before freezing the rule. Deduplicate by source cell, time span and revision. Batch by tile and time block, support resumable acquisition, bound concurrency and measure requests, bytes, storage and wall time.
2. Preserve the daily source's precipitation, extrema, solar, wind, humidity and observation masks. Document calendar padding and enforce the [daily humidity rules](#daily-humidity-extrema-for-both-choices) before publishing either choice. Reject reversed extrema and diagnose unsupported humidity pairs at the producer. Freeze the **same** daily transformations, seed and station across each comparison. Verify scaling and any existing floors exactly once. No hidden precipitation adjustment.
3. Prepare one daily Parquet and, for hourly only, one ordered hourly Parquet per distinct series. Bind column names and units through the generator runspec. Include UTC padding for local year boundaries, then slice exact interval starts. Use a fixed local standard offset, 24 slots per Gregorian date, leap days and complete end dates. Reject gaps, duplicates, nonfinite values, DST drift and time shifts. Preserve daily mask semantics. Archive the actual files, station, runspec, source identities and digests for offline regeneration.
4. CLIGEN-RS alone bounds and smooths donor temperature to the daily extrema. Forest consumes the standalone output offline. This first hourly option changes air temperature timing for snow, frost and phase. Rainfall timing stays with CLIGEN. Humidity retains its daily-source reconstruction. Hourly precipitation, measured hourly humidity, new radiation forcing and ET revisions remain separate decisions.

**C3 · End-to-end delivery, R9–R10.** Test all three sources × both choices × centroid and distributed series through the real job and staging path. Compare generated daily columns, storm parameters, humidity, scaling and RNG sequence before changing model forcing. Verify correct hill and channel files, effective post-edit digests, hourly extrema, masks, year boundaries, cross-midnight storms, deterministic repeats and offline reruns. Do not mistake `wepp_cli.parquet` reports for standalone climates. Preserve rollback on incomplete, stale or canceled builds. Bound storage and NFS reads for the full watershed. Keep ERA5-Land opt-in given the mixed Tahoe thaw performance.

## Phase 3 — Deploy to Forest and verify

Use **Forest** as the validation deployment. Confirm the serving host, environment, approved release set, maintenance window and rollback owner before activation. R11 confirmed the Forest development host `forest`. Forest1 is the separate rehearsal host. Retain current projects, prior images, presets, binary pairs and cache generations. Use the host's supported deployment procedure and isolated test projects. Keep public production rollout separate.

| Stage | Operation | Required evidence |
| --- | --- | --- |
| [R11 · Private deployment](r11/README.md) | Deploy the pinned WEPPpy, wepppyo3, Forest-RS and CLIGEN-RS set to Forest. Check web and workers, mounted vs packaged artifacts, data access, native libraries and sidecars. | Verify hashes on each service. Smoke-test legacy, daily and hourly creation, a real queued climate build, a hill, network and reports. Exercise rollback and restore the candidate for qualification. |
| [R12 · Cedar replay](r12/README.md) | Reproduce the complete R1 cohort, Cedar controls and accepted candidates from fresh projects using identical archived forcing first. | Trace from raw components to actual model inputs and outputs. Reconcile differences due to the revised mapping separately. Verify balances, export, restarts and equivalent segmentation. |
| [R12a · Cedar hydraulics and sediment tracing](r12a/README.md) | Compare mapped and uniform bottom conductivity, then trace previously stored material in R12. | Review the water-only exception on hill 24 and the evidence for multiyear storage. |
| [R12b · Cedar conductivity and discharge](r12b/README.md) | Separate mean conductivity from its spatial distribution over the same 24 years. | Retain the uniform comparison for water and the map for spatial sensitivity. Cedar hydraulic investigation closed. [Anisotropy results](r12b/anisotropy/README.md) remain experimental. |
| [Private refresh](r12_refresh/README.md) | Install the R12 correction in both Forest roles. | Matched Cedar 741 and 822, both queued climate choices, access and rollback. |
| [R13 · Compared and corrected](r13/README.md) | Protect Blackwood on the full 1980–2025 reference and verify the climate matrix independently. | Include 381, 591, wet hill 581, January 1997, seasonal snow, ASO, SNOTEL, floods, groundwater and sediment. Match forcing, initialization and coverage. Compare daily and hourly on common available dates within each source. Never fabricate missing years. |
| R14 · Follow-on | Test independent rocky terrain and a low-exposure control after this campaign. This does not block R15. | Prefer a basin with independent outcrop mapping, observed floods and sediment data. Distinguish input uncertainty, treatment response and transferability. |
| [R15 · Operator review](r15/README.md) | Publish the deployment receipt, scientific synthesis, regression matrix, exceptions, release compatibility and rollback instructions. | Operator decides adoption, defaults and wider rollout. Keep unresolved mechanisms and new calibration outside this campaign. |

Use a paired attribution sequence on Forest. First compare R5 scratch and production under frozen climate. Then hold soil and land use fixed and switch climate within a source. Cross the accepted geology with both weather modes on representative storms to detect interactions. Agree numerical and application-specific non-regression limits before running the comparisons.

## Decisions for review

On 30 December the operator accepted the measured costs and deferred R14. The operator settled three requirements on 29 December 2026. Preserve existing vegetation cover over outcrop-bearing terrain and require daily humidity extrema for both climate options. Keep HBP 3.0 unchanged.

| Decision | Recommendation | Needed by |
| --- | --- | --- |
| R2 reference | Retain A and measure the geological effect relative to [spatial assignment B](r1/README.md). All 102 hills completed. | R2 |
| Surface armor | Keep canopy, assign no fresh mineral supply to intact rock and preserve manual management. Check active interrill conditions before extending the result to natural Bare. | R4–R6 |
| How to represent uncertain connectivity | Admit lateral inflow to remaining soil. Return it once at zero mineral area. Keep blanket D1 diversion experimental. | R5 review |
| What to adopt | Review the [D0 recommendation](r5/README.md) and compact reader. Preserve assigned vegetation and manual land use. | R5 review |
| Unresolved mineral remainder | Flag mixtures without a defensible mineral analogue. Require explicit provenance for a substitute. Keep the Aschoff proxy experimental. | R5 review |
| Survey API | Revision authorized. Preserve existing clients and define a separate release-bound profile that carries full component, horizon and restriction evidence. | R6 contract |
| HBP event encoding | Retain HBP 3.0 for R. Include [zero-export events](../../requirements/hbp-recharge.md#next-hbp-revision--zero-sediment-export) when HBP next needs a revision. | Deferred to the next format revision |
| Meaning of v1 and v2 | Name the UI choices Daily and Hourly temperature. Use typed schemas v2 and v3 respectively. Keep historical text as a separate compatibility route. | R6 |
| Where users can switch | Select at creation for the first release. A later edit would need an explicit new climate generation and invalidation of dependent passes, runs and reports. | R6 |
| ERA5 product and variables | Begin with ERA5-Land temperature only. Confirm coverage, sampling and data hosting. Preserve each daily supplier's precipitation and humidity. | R6 |
| Revised map and preset | Use a versioned derivative of disturbed-rs for disturbed-oss. Review armor eligibility on natural Bare after R3. Keep forest selections intact. | R6 |
| Deployment and acceptance | Forest development, operator-owned private deployment. Performance accepted. Blackwood limits approved and applied. Review the exceptions before adoption. Independent basins are follow-on work. | [R15 operator decision](r15/README.md#operator-decision) |

The [R6 contracts](r6/README.md) record the implementation choices for the earlier decision points above. Shared rollout, broader donor evaluation and fully exposed receiver interpretation remain open. Production defaults are unchanged.
