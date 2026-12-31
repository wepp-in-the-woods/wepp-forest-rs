# R15 · Disturbed OSS adoption review

31 December 2026 · [Interactive review](review.html) · [Campaign](../package.md) · [Deployment receipt](../r13_refresh/README.md) · [All exceptions](exceptions.csv)

**Recommend keeping the verified private installation on Forest and leaving ordinary project defaults unchanged.** Retain the geological classification, component audit, fractional water accounting and climate handoff for continued evaluation. The continental recipe changes runoff and sediment enough to require a separate decision before wider use. The operator owns that decision.

The practical distinction is visible on Cedar. Removing fictitious soil under mapped outcrop improves the autumn response in a controlled experiment. Changing the mineral profiles at the same time more than cancels that gain. At Blackwood, spring timing improves while four of five subdaily flood peaks deteriorate. Both watersheds give reasons to preserve archived projects and compare the individual changes before migrating a calibration.

## From survey component to runoff

The historical producer could ignore an outcrop in a mixed map unit or estimate mineral properties for a surface bedrock horizon. The [continental producer](../../20261229_rock_soil_builder/r10ab/contract.md) classifies the material before mineral estimation. It selects the largest eligible mineral component, which can be a minority. Keep the [selection and exclusion evidence](../r7/README.md#audit-a-staged-soil) with the built soil, including reported shares, reasons and borrowed profiles.

The model separates vegetation from exposed material. [Forest cover and rock frequently coincide](../cover.md). In Cedar unit 61859 the recipe assigns 25% bedrock plus half of 6% rubble, giving 28% exposure. The survey gives a mixture, with no information about the exact location or connectivity of those patches. The half-rubble rule remains a modeling assumption. The [regional inventory](../../20261229_rock_soil_builder/rs5/README.md) estimates effective exposure of 9.68% on the Cedar planes and 12.48% at Blackwood. Neither basin contains a fully exposed OFE. Preserve assigned forest canopy and manual land use. Keep existing Armored Bare 998 and its eligibility rules for natural Bare 31. Rock fraction alone cannot justify replacing forest with 998.

On a 100 m² element with 28% exposure, 10 mm of local liquid after interception supplies 0.72 m³ to the soil-covered surface and 0.28 m³ to surface return at hour close. Intake and storage scale with mineral area. Incoming lateral water can still enter remaining soil. A completely exposed element returns it once, with downstream reinfiltration possible. Intact rock contributes no fresh mineral detachment. Transported sediment can pass or deposit. This [D0 treatment](../r8/README.md) retains the surface mesh. Blanket diversion of lateral inflow on mixed terrain (D1) stays experimental. Runon partition and fire-response physics were left unchanged.

## Two basins, two different constraints

**Cedar Creek, Oregon.** [Full histories](../r12/README.md) cover 864 hills and 371 reaches in 1980–2003 with archived gridMET ×1.00, Kcb 0.80 and two initialization years. The gauge record supplies 7,942 paired days through 29 September 2003. The 23 autumn weeks are centered on distinct October and November floods. The following depths sum each week's outlet volume over the basin. USGS 14139700 recorded 4,218 mm.

| Cedar history | Autumn volume (mm) | Bias | Missed peaks¹ | Outlet sediment (t), 1982–2003 |
|---|---:|---:|---:|---:|
| A · Archived hill assignments | 2,337 | −44.6% | 12 | 677 |
| B · Local OFE map units | 2,325 | −44.9% | 13 | 681 |
| M · Experimental mineral proxy on 61829 | 2,313 | −45.2% | 14 | 605 |
| D0 · Add mapped outcrop to M | 2,546 | −39.7% | 8 | 616 |
| F · Replace mineral profiles and hydraulic inputs | 2,203 | −47.8% | 14 | 506 |
| E · Replace erosion lookup only | 2,203 | −47.8% | 14 | 5,714 |
| C · Add half the mapped rubble to exposure | 2,264 | −46.3% | 13 | 5,703 |

¹ Simulated peaks below half the observed peak throughout ±1 day. See the [scores](../r12/results/scores.csv) and [simulated loads](../r12/results/sediment.csv). Excluding the one autumn week with estimated observations leaves deficits of 43.2% for D0 and 50.3% for C. Cedar has no measured sediment comparison in this experiment.

- **Water.** D0 to C adds 284 mm/year of recharge but only 13 mm/year at the gauge. Groundwater returns much of the water later. Summer bias grows from +30.5% to +50.9%. The revised profiles enter autumn drier. The 68 transition hills lose 668 mm of direct plus lateral delivery over the 23 weeks, measured on those hills alone. That depth cannot be added to outlet depth. [R12b](../r12b/README.md) reduced the autumn deficit from 46.3% to 37.0% by lowering uniform bottom conductivity from 0.10 to 0.059168 mm/h. Restoring spatial variability at the same mean gave 39.0%. The mean accounts for the improvement in this test.
- **Timing.** The [anisotropy test](../r12b/anisotropy/README.md) also used 75% horizon depths and 20% loss of ordinary groundwater withdrawals. Increasing upper anisotropy from 10 to 30 with the lower value held at 1 improved three-day recession bias from −46.9% to −36.5%, but misses increased from five to eight. Neither that experiment nor its shallower profiles establish new defaults.
- **Sediment.** F and E have identical daily OFE water. Changing erodibility and critical shear together increases simulated outlet load 11.3-fold. The [tracer](../r12a/README.md) shows that E to C increases export of previously stored material in 289 of 296 matched episodes, totaling just 1.03 additional tonnes. More frequent flushing can coexist with lower total export. These results give little support for using additional flushing to explain the large change from F to E.

**Blackwood Creek, California.** [R13](../r13/README.md) covers 601 hills and 315 channels over 1980–2025 including initialization. It retains archived Daymet ×1.20, Kcb 0.95 and 25/1 anisotropy. Both basins used distributed drainage, frost and hourly Harder–Pomeroy with the single-layer pack. The full-basin runs used archived forcing. The separate [climate comparison](../r13/README.md#the-climate-matrix) crossed four hills and two soil sets with both modes within each provider. Neither study is an independent validation.

| Blackwood measure | Observed | A · Archive | C · Revised |
|---|---:|---:|---:|
| Annual delivery (mm/year) | 1,200.2 | 1,351.6 | 1,375.6 |
| Daily NSE / KGE | — | 0.732 / 0.788 | 0.758 / 0.784 |
| April–July half-volume timing MAE (days) | 0 goal | 6.87 | 6.07 |
| January 1997 seven-day volume (million m³) | 13.06 | 11.81 | 12.36 |
| January 1997 highest half-hour mean (m³/s) | 82.54 | 118.36 | 139.60 |
| Suspended load vs modeled export (t), 1982–29 September 1992 | 14,647 | 849 | 912 |

Annual ET falls 24.8 mm, close to the 24.0 mm increase in gauge delivery. Surface export rises 126.3 mm/year while lateral delivery falls 145.5 mm/year. The seasonal errors individually shrink, but the prior spring deficit offset much of the winter excess. The new annual surplus and higher flood peaks show why an aggregate score alone is insufficient. Surface conductivity fell on 98% of the area. Geology, profile choice and mineral hydraulics changed together, so attributing the sharper peaks to outcrop alone would go beyond the experiment.

The [approved screens](../r13/plan.md) measure deterioration relative to A. Each revised case crosses 36 of 342 limits. The same comparisons trigger for both cases. F here uses **all revised exposures** with archived erosion coefficients. Cedar F precedes the rubble change.

| Blackwood screen | Above limit per case | Interpretation |
|---|---:|---|
| Water and timing | 1 / 9 | Annual error grew 23.97 mm against 10 mm allowed for review. |
| Flood weeks | 31 / 250 | 21 of 50 weeks. Nine peak-date, ten best nearby peak, six week-volume and six recession errors. No peak-day timing flags. |
| Half-hour events | 4 / 10 | Peak magnitude in January 1997, December 2005, January 2017 and October 2021. All arrival checks passed. |
| Process, SNOTEL and ASO | 0 / 34 | Small changes can preserve large errors. On 9 April 2022 ASO measured 291.1 mm SWE against 59.9 simulated. Station comparisons use hillslope proxies. |
| Sediment | 0 / 39 | Neither A nor the revised cases exceeded the observed 99th-percentile daily load. Observations exceeded it on 40 days in 19 episodes. |

Blackwood F to C adds only 0.16 t at the outlet in the measurement period. [Opening channel stock plus new inputs](../r13/README.md#the-erosion-lookup-has-little-outlet-leverage) could supply at most 4,417 t, 30.2% of measured suspended load. This upper bound fixes the simulated initial stock and detachment. The observations exclude bedload, and the model reports total sediment. Neither recycling sediment nor adjusting delivery alone can close that gap with this supply.

**Climate interaction.** Across the [12 hill–provider pairs](../r13/assessment/temperature.csv), switching to hourly temperature raised mean SWE by 6.6–19.2 mm on revised soils over 1981–2025. Surface export fell in ten pairs during the January 1997 week. The gridMET result on hill 591 changed by −41.5 mm for the week on revised soils versus about −1 mm on archived soils. No toe gauges identify the better representation. These four-hill comparisons support keeping the two modes explicit and preserving the weather identity when comparing soils.

## Regression matrix

| Boundary | Result | Evidence and scope |
|---|---|---|
| Geological classification and coverage | Passed for the frozen survey | [National build](../../20261229_rock_soil_builder/r10ab/README.md) resolved 324,031 contiguous-state and DC units, including 20,242 borrowed profiles and 407 fully exposed units. All 331,762 national units loaded. Coverage does not establish local accuracy. |
| Project staging | Passed in two basins | [RS5](../../20261229_rock_soil_builder/rs5/README.md) produced 1,465 soil files with 4,239 effective assignments. [R11](../r11/README.md) reproduced 70% exposure and forest code 42 on 61829. Preserve the source and fallback audit. |
| Historical and fractional controls | Passed | [R12](../r12/README.md#reproducibility-and-decision) reproduced A and B on the 102-hill cohort, D0 on 864 hills and 19 network files per earlier control. [R8](../r8/README.md) matched 61,362 fractional hill-days. |
| Fully exposed surfaces | Water and mass checks passed, sediment comparison open | Removing the placeholder profile changed transport on 149 and 793. On 793 export fell from 3,050 to 2,799 kg. Retain [these controls](../r8/results.csv) before relying on sediment from a soil-free receiver. |
| Water, snow and sediment balances | Passed within archived bounds | [Cedar](../r12/results/audit.csv) and [Blackwood](../r13/assessment/closure.csv) maximum daily hill residuals were 7.57 and 7.64 × 10⁻¹⁰ m³. Basin maxima were 0.0932 and 0.162 m³. [Blackwood sediment ledger](../r13/assessment/routes.csv) has maximum daily C network discrepancy below 7 × 10⁻⁸ kg. |
| Restart, segmentation and HBP | Passed for tested controls | [Cedar repeats](../r12/results/repeat.csv) matched ten files per equivalent regrouping on 149, 790 and 793 with fixed geometry. A January 1994 restart with read-ahead matched all 68 files. [Compact decoding](../r4d/README.md) preserves HBP 3.0. |
| Numerical exceptions | Bounded | [Cedar 741 and 822](../r12_refresh/README.md) reproduced 40 corrected files. The [hill 24 deposition exception](../r12a/methods.md#water-experiment) on 11 April 1981 used earlier erosion inputs for the sensitivity run. Restrict U and H to water analysis. |
| Winter timing and output | Report fixed, timing caveat retained | [333](../r13/corrections/README.md) changed three reported values on one OFE-day with identical HBP. All three stock scans passed. [Cedar](../r12/results/timing.csv) retains a 12.05 mm local shift across midnight on hill 769 with equal two-day totals. Signed historical ET remains in the [Blackwood ledger](../r13/assessment/revised_et_days.csv). |
| Climate production | Passed for prepared cases | [R9](../r9/README.md) crossed three providers, two profiles and two layouts. The [corrected generator](../r13/corrections/climate.csv) reproduced 24 R13 Parquets, including six Daymet files that previously required wider diagnostic text. |
| Private application | Passed with limited scope | [Latest receipt](../r13_refresh/README.md) matched four service identities, six Daymet text and typed pairs, hill 333 and both 731-day gridMET queue controls. Earlier API access and rollback passed. Browser sign-in beyond CAPTCHA and public submission remain unverified. |
| Performance | Accepted by operator, limited transfer | [R4d](../r4d/README.md) measured +13.62% elapsed for one hill batch, +4.51% median for the full route and 51.5% lower D0 peak RSS with compact storage. Private catalog loading cost roughly 2.4 GiB per engine and worker at R11. Local ext4 timings do not qualify NFS throughput. |

## Release compatibility and recovery

**Deployment receipt.** The [private Forest installation](../r13_refresh/README.md) uses WEPPpy `f8217a96c`, Forest-RS `39382397` for both roles, CLIGEN-RS `98ef98d6`, wepppyo3 `7f48029` and soil-data-access `4691f888`. Check the [inventory](../r13_refresh/inventory.json) against [effective paths](../r13_refresh/runtime.json). CLIGEN retains its 6.0.1 label. The executable and metadata hashes distinguish the corrected build. The full R12/R13 histories predate these final pins. The [focused replay](../r13/corrections/README.md) establishes what was rechecked.

- **Soils.** Use [soil YAML v2](../../../run-files/v1/soil.md#soil-v2) for fractional exposure and separate specialization. Retain earlier YAML and prepared text readers for supported historical profiles. Do not flatten fractional or empty profiles into invented V7778 soil. Forest preserves partial bottom depth subject to its 1.8 m computational limit.
- **Weather.** Within private Disturbed OSS, keep Daily as the creation default and Hourly temperature selectable. [Daily v2 and hourly v3](../r9/README.md) use daily humidity information. ERA5-Land supplies temperature timing only. The daily provider owns precipitation. A flat donor with nonzero required range can fail. Require prepared inputs, capability agreement and a new recipe identity when pins change.
- **Passes.** Keep HBP 3.0 interval recharge and its paired reader. A fully exposed element has a zero-thickness placeholder in the pass representation only. Preserve the YAML and soil evidence for interpretation. [Zero-export encoding](../../../requirements/hbp-recharge.md#next-hbp-revision--zero-sediment-export) waits for another format revision.
- **Rollback.** The Forest development operator drains only the private queue, then restores WEPPpy `d84c01172` with its original generated controller bundle, R12 image, inventory, mounts and sidecars for web, engine, worker and Browse together. Follow the [exact restore command](../r13_refresh/README.md#installation-and-recovery). Verify the four identities, private readiness, receipt access and ordinary Builder. Retain prior generations and reopen projects under their matching recipe. R11 and R12 exercised recovery. R13 retained the previous set without a new rollback cycle.

## Operator decision

1. **Recommend accepting the private implementation for further use.** Preserve user-managed vegetation, traceable material substitutions, explicit climate selection and the versioned paired runtime. Retain archived basins as regression controls.
2. **Recommend withholding wider defaults.** Before migrating existing projects, evaluate the annual surplus and subdaily peaks by isolating upper mineral conductivity on Blackwood. For Cedar, assess the erosion lookup against measured supply and resolve hill 24 before interpreting mapped sediment. Keep fully exposed transport, runon partition and new calibration in follow-on work.
3. **Keep R14 separate.** Use independent rocky and low-exposure basins to evaluate the half-rubble assumption and sediment transferability. Check shared-storage performance before a wider deployment. None of those experiments ran in R15.

## Reproduction

The [generator](build.py) reads the committed Cedar annual, sediment and flood tables, verifies the private receipt and independently checks the decisions in [all Blackwood rows](../r13/assessment/screens.csv). For measured values it calculates the change in absolute error against the same observation. For internal processes it takes the absolute difference. Equality to the approved limit is within the screen. The two sets of 36 rows in the [exception export](exceptions.csv) coincide apart from case ID. This synthesis adds no simulation histories or fitted parameters.

```bash
P=docs/work-packages/20261229_rock_outcrop
(cd "$P/r12" && sha256sum --quiet -c evidence.sha256)
.venv/bin/python -B "$P/r15/build.py"
git diff --exit-code -- "$P/r15/review.html" "$P/r15/exceptions.csv"
```

For the hosted and offline interaction check, build the [package viewer](../../20261223_pages_viewer/package.md) and run [browser.py](browser.py) with its preview parent directory. Use the same Playwright environment as [R13](../r13/methods.md).
