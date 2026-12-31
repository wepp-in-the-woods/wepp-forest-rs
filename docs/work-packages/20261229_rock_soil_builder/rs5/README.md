# RS5 · Regional soil verification

**30 December 2026 · Isolated qualification · Release decision pending**

[Explore the hillslopes](regional.html) · [Methods and replay](methods.md) · [Soil package](../package.md) · [R10 inventory and recovery](../../20261229_rock_outcrop/r10/handoff.md)

**The continental producer built all 1,465 regional soil files. Surface protection reduced the fresh sediment supply, but it did not consistently reduce delivery.** On six shallow Blackwood examples selected for higher historical sediment delivery, four exported less sediment with rock and two exported more. Water previously stored in soil can reach the surface faster, and that additional runoff can carry more sediment downstream.

Keep the geological classification and component audit. Keep the half-rubble assumption provisional. The experiment gives no basis for a universal sediment correction or a new user calibration setting. Reconcile the pinned application with the new catalog before deployment.

## What the two projects contain

The October 2026 survey supplies a mixture of components within each map unit. The [continental policy](../r10ab/contract.md) assigns all surface bedrock and half of exposed rubble to the existing D0 treatment. D0 is the fraction with no mineral storage, infiltration or fresh detachment. Local water on this fraction returns to the surface at hour close. Canopy spans the OFE. Coarse fragments inside the mineral profile are separate. The raster identifies which map units intersect an OFE. It cannot locate each outcrop.

| Area or count | Cedar | Blackwood |
| --- | ---: | ---: |
| Hillslopes / OFEs | 864 / 1,904 | 601 / 2,335 |
| Project pixels | 192,583 at 10 m | 29,532 at 30 m |
| Map units / OFEs spanning multiple units | 14 / 1,025 | 34 / 1,432 |
| Surface bedrock by raster area | 154.01 ha | 332.17 ha |
| Exposed rubble by raster area | 64.67 ha | 5.22 ha |
| Assumed D0 by raster area | 9.676% | 12.596% |
| Assumed D0 on archived planes | 9.675% | 12.481% |
| OFEs with positive D0 / fully exposed | 1,874 / 0 | 1,760 / 0 |
| OFEs whose selected profile uses a whole-profile substitute | 1 | 12 |
| Disturbed replacements / existing Armored Bare assignments | 1,904 / 0 | 2,327 / 37 |

All 4,239 effective assignments match the archived project codes. Eight Blackwood OFEs with developed codes 21 or 22 retained the underlying profile without a Disturbed soil replacement. We did not infer Armored Bare from a forested rock complex.

**One Blackwood hill shows why basin averages can mislead.** On hill 549, 45 of 55 pixels belong to OFE 2. The archived slope file assigns that OFE one eighth of the plane. The same local fractions give 64.56% D0 from pixel counts and 20.70% from plane areas. The absolute discrepancy is under 0.48 percentage points for 95% of Blackwood hills and under 0.045 points for 95% of Cedar hills. Preserve both area descriptions in the audit. Investigate large discrepancies before interpreting local results. No extra routing cells or terrain corrections were introduced.

[All OFE areas, survey mixtures and selected depths](results/ofes.csv) · [Per-hill geometry](results/geometry.csv) · [Map-unit decisions](results/mapunits.csv) · [Regional receipts](results/region.json)

### What changed relative to the R10 holds

The earlier [R10 control](../../20261229_rock_outcrop/r10/README.md) retained the first policy. That policy automatically admitted four Cedar and zero Blackwood units in the [RS4 screen](../rs4/README.md). The continental build resolves all 48. It preserves uncertainty even when a file is usable.

| Survey unit | Surface decision | Mineral treatment |
| --- | --- | --- |
| Cedar 61829 | 55% rock + half of 30% rubble gives 70% D0 | Aschoff component 28066775 represents 4%. Retain the field donor and competing-component flags. |
| Cedar 61859 | 25% rock + half of 6% rubble gives 28% | Keep Zygore and the survey conflict flags. |
| Cedar 61718 | All rubble gives 50% | Use the recorded 61743 survey proxy on the remainder. |
| Blackwood 1652136 | 90% rock + half of 2% rubble gives 91% | Preserve the tie and selected soil component 28362189. |
| Blackwood 464804 | 30% rock + half of 60% rubble gives 60% | Retain the incomplete-share flag and the 464643 proxy. |
| Additional control 69576 | 100% exposed | No mineral layer or soil specialization. |

## What changed in the sediment calculation

The [selected hills](results/sites.csv) use full histories from 1980 through 2025 at Blackwood and through 2003 at Cedar. Each variant uses the same management, weather, geometry and routing within a hill. The **all-mineral** control extends the new selected soil over the entire OFE. **Hydraulics only** introduces the hydraulic effect of exposure while compensating the fresh source coefficients. The **candidate** includes both hydraulic effects and fresh-source reduction. The [methods](methods.md#scientific-experiment) explain the checks on the final coefficients and accepted water histories. The historical GW8 soils differ in several ways and provide context only.

Four terrain-matched forest pairs compare shallow profiles of 300–380 mm with deeper profiles of 911–970 mm. The candidate increased mean surface runoff from 137 to 416 mm/year on shallow hills and from 0.36 to 176 mm/year on deeper hills. Five of the eight hills exported essentially no sediment. Hill 434 alone accounts for most of the shallow group's sediment. Depth alone does not explain the response.

### Higher-delivery California examples

A second, deliberately selected group contains the six highest archived unit-width deliveries among shallow Blackwood hills shorter than 200 m. These are shrub and mixed forest–shrub sites. Each row is an equal-hill mean. Sediment values are t/ha/year. Runon is gross internal transfer in mm/year and can count the same water at several boundaries.

| Lateral ratio | Calculation | Runoff mm/year | Runon | Gross detachment | Deposition | Export |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 10 | All mineral | 183.6 | 25.7 | 0.1763 | 0.0044 | 0.1719 |
| 10 | Hydraulics only | 461.8 | 271.9 | 0.3157 | 0.1003 | 0.2154 |
| 10 | Candidate | 461.8 | 271.9 | 0.2436 | 0.0751 | 0.1685 |
| 25 | All mineral | 43.9 | 11.8 | 0.0978 | 0.0054 | 0.0924 |
| 25 | Hydraulics only | 277.3 | 256.0 | 0.2282 | 0.1224 | 0.1058 |
| 25 | Candidate | 277.3 | 256.0 | 0.1760 | 0.0939 | 0.0820 |

At the producer's ratio of 10, protection reduced mean export by **21.8% at fixed water**. The combined change from all mineral was only **−2.0%**. Repeating all three treatments at the archived ratio of 25 gave **−22.5%** and **−11.2%**, respectively. At both ratios the combined change was positive on hills 456 and 560 and negative on 476, 481, 495 and 522. The result is sensitive to water partitioning even when the sign on each hill is repeatable.

Hill 456 illustrates the mechanism. Exposure raised mean surface runoff from 79.6 to 399.3 mm/year at ratio 10. Mean sediment export rose from 0.371 to 0.632 t/ha/year in the hydraulic diagnostic. Protection brought it back to 0.484. A lower fresh source can coexist with higher delivery. On hill 481, export fell from 0.187 to 0.118.

### Transitions and the gauge

On Cedar 149 the candidate delivered 2.355 t/ha/year against 3.116 with the same mineral profile extended over the outcrop. On 793 it delivered 0.585 against 0.637. The corresponding historical GW8 values were 0.442 and 0.0068. The much larger differences from the archive warrant separating profile replacements and hydraulics in the later watershed comparison. They cannot be attributed solely to surface armor.

The two mixed Armored Bare hills showed more surface runoff and less sediment. On Blackwood 330, runoff rose from 453 to 828 mm/year and export fell from 2.772 to 2.116 t/ha/year. On 547, runoff rose from 1,087 to 1,309 mm/year and export fell from 0.676 to 0.368 t/ha/year. Hill 330 had the largest daily change from all mineral on 1 January 1997, from 19,823 to 9,123 kg. Its full-history difference was −149,434 kg.

**Use only the combined response on 330 and 547.** Daily consolidation changes the effective interrill erodibility when the input coefficient is changed. The intended hydraulic diagnostic failed on 16,447 of 51,282 reported rows on 330 and 8,359 of 55,055 on 547. The [failure record](results/rejected.csv) and [first examples](methods.md#scientific-experiment) explain why those rows are labeled `rejected` in the downloads. All other hills and the six ratio-25 repeats passed the coefficient test.

The [archived Blackwood gauge series](../../20261228_groundwater/gw8/README.md) totals 14,647 t estimated suspended load on 3,925 dates during 1982–1992. The 198 days at or above its 95th percentile account for 88.0% of that load. On those same dates the six short hills supplied 87.1% of their own simulated all-mineral load and 75.4% of their candidate load at ratio 10. At 25 those shares were 79.9% and 72.0%. The largest sampled daily load occurred on 25 October 1982 in every treatment. The largest gauge load occurred on 8 March 1986.

The top 197 observed discharge days carried 33.9% of gauge water. The corresponding shares of sampled candidate surface export were 54.7% at ratio 10 and 36.0% at 25. The sampled surface peak day was 18 February 1986. Those fractions compare timing across different spatial supports and pathways. The gauge also includes groundwater and channel transport. No co-located hillslope sediment measurements were available. **These experiments cannot establish a reduction in prediction error.**

[Full histories](results/flux.csv) · [Annual values](results/annual.csv) · [Largest daily sediment differences and cumulative changes](results/events.csv) · [Ratio 25 sensitivity](results/ratio25.csv) · [Observation dates and peaks](results/timing.json) · [Input and pass hashes](results/replay.json)

## Compatibility and handoff

| Boundary | Verified behavior | Remaining limit |
| --- | --- | --- |
| Survey to catalog | One cold HTTP request for all 49 keys, cached replay, identical rows across nine tables from the service, GeoPackage and frozen projection. | The national build is tied to this survey release and extension. |
| WEPPpy to Forest | All base profiles, evidence records, effective soils and Parquet indexes reproduced byte for byte. All 1,465 documents loaded. Both ZIP exports round-tripped. | Regional ZIP is an offline artifact check. Legacy 7778 accepted 141 hills, refused 1,319 with exposure and five with different bottom boundaries. Retain YAML. |
| NoDb and Disturbed | Six daily or hourly Builder cases and three retrieved-air replacements reproduced all nine R10 climate, soil, pass and model output digests. Both gridMET forks survived archive and restore. | The [test adapter](paired.py) connects the new policy in disposable processes. The installed R10 application still uses the old admission rules. |
| Edits and restart | A manual soil assignment of 998 on 61829 changed the effective file only. Returning to 42 restored the previous results. Bad counts left the current generation intact. A cold worker regenerated the fully exposed case, ran the real 793 and 434 mixtures, and a second cold process verified the saved 434 report. | The two regional NoDb examples use the R10 weather and channel fixture. The manual edit exercises soil specialization independently of the static management deck. No signed-in production workflow was changed. |
| Sediment and water | The 69576 synthetic hill exported no sediment, lateral water or recharge. The daily channel fixture exported 25.55 kg. | This checks a clean source. Transport across a fully exposed receiver still requires the [R8 review](../../20261229_rock_outcrop/r8/README.md#why-the-fully-exposed-cases-differ). |

[Paired checks](results/controls.csv) · [Build measurements](results/performance.json) · [Replay instructions](methods.md)

The WEPPpy integration test passed in 416.94 s with six warnings and a passing worktree receipt `98c4bbcc8d2d44c4bae4a1e69c85b266`. The isolated worker generated Blackwood's 2,335 OFEs in 14.25 s wall and 14.18 s CPU, about 164 OFEs/s. It generated Cedar's 1,904 in 4.33 s wall and 4.28 s CPU, about 440 OFEs/s. Process peak RSS reached 404 MiB. The artifacts occupied 162.83 and 72.69 MB, respectively, or 16.96 and 7.72 MB zipped. This measures generation from a prepared subset.

### Balance and cost

The 72 new full histories cover 1,161,528 hill-days. The largest absolute cumulative hillslope water drift was 4.59 × 10⁻⁹ m³ or less. The largest absolute difference between gross detachment, deposition and exported mass was below 2.74 × 10⁻⁸ kg over a history. Water, including every HBP hourly and ten-minute interval, matched exactly between the candidate and corresponding diagnostic even where the erodibility comparison failed.

The 72 runs consumed 3.09 CPU hours. Peak resident memory was 87.3 MiB per worker. Two Blackwood slopes dominated the cost. On 330 the all-mineral run took 1,263 s wall and the candidate took 1,946 s wall, 1,946 s CPU and 86.8 MiB. On 547 the corresponding wall times were 1,061 and 1,522 s, with 1,521 s CPU and 82.6 MiB for the candidate. The longest other run took 125.25 s. These are single-worker measurements on a shared host. Keep both hills in future wet-slope performance checks. No optimization campaign was opened.

### Next decision

Carry the catalog identity, native extension and policy together into the WEPPpy admission and release inventory. Keep the existing R10 installation available for rollback. Review the fully exposed receiver, local area discrepancies, Blackwood protection criteria and the operational owner before R11. Keep the original canopy and component audit. Treat the rubble fraction, connectivity and overprediction hypothesis as scientific uncertainties. Independent basin validation remains follow-on work. No shared service, calibration or production solver changed.
