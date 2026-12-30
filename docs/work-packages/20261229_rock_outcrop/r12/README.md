# R12 · Cedar Creek with the continental soil builder

30 December 2026 · [Interactive comparison](cedar-replay.html) · [Methods and replay](methods.md) · [Two numerical failures](numerics.md) · [Campaign](../package.md)

**The earlier outcrop result reproduces. The complete soil revision loses its autumn flood gain and substantially increases sediment delivery.** Keep the earlier outcrop experiment as a physical control. Review the new hydraulic and erosion inputs separately before treating this recipe as a replacement for the Cedar calibration.

Every project used the same archived gridMET weather, management, topography and channel network from January 1980 through December 2003. The [private Forest worker](../r11/README.md) built the new soils. We ran the solver directly to preserve the forcing. The historical controls used Forest `0d130a8b`. The revised projects used `5c7f9717` after the installed binary stopped on two hills. We made no calibration changes to improve fit.

## Where the water went

USGS 14139700 recorded 4,218 mm over 23 distinct October and November flood weeks. Each seven-day window centers on an observed peak. Peak bias uses discharge on that same day. A miss means simulated flow stayed below half the observed peak throughout the three central days. The last two columns use all 7,942 paired daily values from January 1982 through 29 September 2003.

| Case | Autumn weeks (mm) | Volume bias | Peak bias | Misses | NSE | KGE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Native wepp_260430 | 2,125 | −49.6% | −47.8% | 9 | 0.548 | 0.645 |
| A · Historical | 2,337 | −44.6% | −60.5% | 12 | 0.565 | 0.750 |
| B · Spatial | 2,325 | −44.9% | −60.8% | 13 | 0.567 | 0.747 |
| M · Proxy | 2,313 | −45.2% | −61.1% | 14 | 0.566 | 0.745 |
| D0 · Survey outcrop | 2,546 | −39.7% | −55.6% | 8 | 0.582 | 0.768 |
| F and E · Revised hydraulics | 2,203 | −47.8% | −63.5% | 14 | 0.564 | 0.725 |
| C · Continental | 2,264 | −46.3% | −62.1% | 13 | 0.568 | 0.733 |
| Z · Hill code | 2,264 | −46.3% | −62.1% | 13 | 0.568 | 0.733 |

The [100 flood windows](results/events.csv) show a similar shift. D0 underdelivers by 16.9% and C by 21.0%. Excluding the single autumn week with estimated observations gives deficits of 43.2% and 50.3% for the remaining 22 autumn weeks. On 25 November 1999, C supplied 12.51 m³/s against 42.76 m³/s observed. See the [window scores](results/scores.csv) for timing, shape and recession and [daily scores](results/flow.csv) for the separate observation masks.

Compare these steps in order. A has the historical hill assignments. B uses OFE map units. M replaces the mineral profile for map unit 61829 with the Aschoff proxy. D0 removes mineral area under surveyed outcrop, keeps the canopy and allows incoming lateral flow into the remaining soil. F replaces mineral profiles and hydraulic properties together, preserving the D0 erosion parameters and exposure. E changes only the three erosion parameters. C adds half of surveyed rubble to exposure. Z is a check on C using the hill-wide land-use code in the soil lookup. All retain the same vegetation files.

The [R1 cohort](results/cohort.csv) helps interpret the basin result. All 102 A and B hills reproduced the original passes and annual terminal water fluxes. On the 68 hills selected for transitions, surface plus lateral delivery across the 23 autumn weeks rose from 2,775 mm in A to 2,819 in B and 3,142 in D0. C delivered 2,475 mm, **668 mm less than D0**. Recharge over those weeks rose from 127 to 324 mm. These are depths over 240.85 ha. Storage, ET, return timing and downstream routing separate them from outlet discharge.

### Annual totals conceal the timing error

Mean annual depths over the watershed for 1982–2003 come from the [annual ledger](results/annual.csv). The first three fluxes leave hillslopes. Springs return stored groundwater to the stream network. Count that water once when reading the outlet total. The soil columns are mean stocks at month end. All values are mm.

| Case | Surface | Lateral | Recharge | Springs | ET | Sep soil | Nov soil | Gauge |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 1,053 | 1,423 | 514 | 524 | 689 | 451 | 812 | 2,999 |
| D0 | 1,175 | 1,356 | 483 | 494 | 665 | 411 | 746 | 3,024 |
| F and E | 993 | 1,248 | 781 | 792 | 657 | 347 | 706 | 3,032 |
| C | 1,030 | 1,229 | 767 | 778 | 652 | 343 | 695 | 3,037 |

Moving from D0 to C raised annual outlet delivery by only 13 mm while raising annual recharge by 284 mm. The profile entered autumn drier. More water returned through groundwater and the model delivered too much in summer. July–September discharge bias rose from +30.5% to +50.9%. During the [observed lowest week](results/low.csv) of each summer, mean discharge was 0.238 m³/s at the gauge, 0.440 in D0 and 0.526 in C. Mean snow water equivalent remained about 90.36 mm across the cases.

The D0 to F step reduced delivery in autumn windows by 343 mm. The half-rubble assumption restored 62 mm. Using the six local OFE cover codes instead of the hill code changed the total for those weeks by only 0.021 mm, while shifting 22-year outlet sediment by 51 t. These differences depend on the order of the comparisons.

## Why sediment changed

**With water fixed, the erosion lookup multiplied outlet delivery by 11.3.** F and E had identical daily OFE water files on all 864 hills. Daily discharge, routed peaks, recharge, ET, soil water and snow also matched exactly. The [paired hill results](results/isolation.csv.gz) cover all 8,766 days. The lookup raised 24-year hillslope supply from 525 to 19,448 tonnes. It increased export on 469 hills, reduced it on four and left 391 unchanged.

The [evaluation period](results/sediment.csv) below excludes the two initialization years. Totals are tonnes over 1982–2003. Each [episode](results/episodes.csv) groups consecutive days above the historical 99th percentile (1.8304 t/day, applied at full precision). Bed gain includes deposition less subsequent remobilization.

| Case | Hill supply | Channel detachment | Net bed gain | Outlet | Episodes | Largest day (t) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 949 | 950 | 1,222 | 677 | 57 | 15.70 |
| D0 | 634 | 1,066 | 1,084 | 616 | 47 | 14.54 |
| F | 472 | 921 | 887 | 506 | 36 | 12.94 |
| E | 18,274 | 668 | 13,228 | 5,714 | 301 | 59.87 |
| C | 18,024 | 685 | 13,006 | 5,703 | 305 | 58.93 |
| Z | 17,916 | 685 | 12,949 | 5,652 | 304 | 58.57 |

All eight cases peaked on 27 April 1990. Switching F to E added 46.93 t that day, the largest daily outlet change for that pair. Counting half the rubble then reduced total outlet load by 10.8 t over 22 years. The change in event frequency is more consequential than the rubble adjustment.

The [archived forest lookup](results/lookup.csv) assigned the same erosion properties to 1,882 evergreen forest OFEs. The revised lookup uses these texture classes. Values below describe the model inputs. There are no corresponding Cedar measurements of critical shear in this comparison.

| Evergreen forest | OFEs | Interrill erodibility (kg s/m⁴) | Rill erodibility (s/m) | Critical shear (Pa) |
| --- | ---: | ---: | ---: | ---: |
| Archive, all textures | 1,882 | 400,000 | 0.00002 | 3.5 |
| Revised loam | 1,144 | 400,000 | 0.00003 | 1.0 |
| Revised sandy loam | 620 | 400,000 | 0.00008 | 2.0 |
| Revised silt loam | 118 | 1,000,000 | 0.00005 | 1.5 |

Lower critical shear permits more rill detachment at the same hydraulic forcing. Higher erodibility increases the supply once shear exceeds that threshold. The comparison changes these parameters together. It cannot assign a share to each one. On hill 741 alone, switching from F to E increased export from 16.864 to 407.582 tonnes in the full 24 years.

The channel bed stored much of the additional supply. Over **1980–2003**, C delivered 19,202 t from hills and detached 718 t of new channel material. The outlet carried 5,832 t of hillslope origin and 189 t of channel origin. About 13,900 t remained in the bed. The [source balances](results/audit.csv) distinguish sediment origin from repeated release and deposition. Neither the gauge record nor this mass balance establishes which sediment estimate is closer to reality.

## Trace a profile from the survey to the solver

Hill 741, OFE 4 contains 6,000 m² of survey unit 61859 and 600 m² of 61788 in the raster. Unit 61859 contains 25% outcrop and 6% rubble. Unit 61788 contributes another 3% rubble on its own footprint. The old exposure was 1,500 / 6,600 = 22.73%. C assigns half the 378 m² of rubble, raising exposure to 25.59%. The solver applies that fraction to the 6,581.952 m² modeled plane. It retains forest and the Zygore mineral component 28066940.

The two resolved profiles have the same boundaries at 200, 330, 940 and 1,600 mm. Surface saturated conductivity rises from 32.4 to 50 mm/h and bottom conductivity from 0.02543 to 0.10 mm/h. Critical shear falls from 3.5 to 1 Pa. A single comparison of D0 with C would confound all four changes.

Across Cedar, [survey components](results/components.csv), [OFE assignments](results/profiles.csv) and [resolved layers](results/layers.csv.gz) show the following.

- The mineral source unit changed on 92 OFEs, model layer boundaries on 90 and total depth on 88. Surface and bottom conductivity changed on all 1,904 OFEs. The prior 693 distinct bottom values became a uniform 0.10 mm/h. F tests this together with the other hydraulic changes. The contribution of the bottom boundary alone remains unknown.
- The area-weighted exposed share rose from 8.00% to 9.68%. Counting half the rubble affected 1,437 OFEs on 711 hills. The largest exposed share was 70%. These histories cannot resolve the [fully exposed transport question](../r8/README.md#why-the-fully-exposed-cases-differ).
- Unit 61829 has 55% outcrop and 30% rubble. The largest eligible mineral component represents just 4% of the unit. On hill 443, OFE 1, the all-rubble unit 61718 borrows a mineral profile from 61743. Both decisions are traceable assumptions. Neither the survey nor land cover resolves the location and connectivity of individual outcrops.

## Reproducibility and decision

The [network checks](results/network.csv) matched all 19 scientific files for each earlier control. All 864 D0 hills matched R4 on every decoded day. On hills 149 and 793, exact repeats matched every output byte. Reusing equivalent management scenario IDs on 149, 790 and 793 preserved all ten files on each hill, including HBP 3.0. This [regrouping check](results/repeat.csv) keeps physical geometry fixed. Resuming C at 1 January 1994 with compressed read-ahead reproduced all 68 files of the uninterrupted network run, including receipts.

The five hill ledgers and network balances passed in all eight cases. Maximum absolute daily whole-hill residual was 7.57 × 10⁻¹⁰ m³. The largest daily basin discrepancy was 0.0932 m³ and the largest absolute accumulated water discrepancy was 4.38 m³ over 24 years. The largest daily network sediment residual was 1.03 × 10⁻⁸ kg. No deep losses or sediment without water occurred. [Network timings](results/network.csv) reflect concurrent work on the host. C used 800 s elapsed, 2,487 CPU seconds and 729 MiB peak RSS. The read-ahead restart peaked at 4.39 GiB. The different restart period precludes a direct speed comparison.

One input check exposed a **winter timing sensitivity**. Identical climate files produced different daily WAT precipitation in five OFEs when comparing E with C. On 31 December 1995, hill 769 OFE 2 had 0.0041 mm of entering soil ice in E and none in C. The winter routine placed four of the 15 storm hours on 1 January. It shifted 12.05 mm locally. The two-day totals match at reporting precision for every [affected OFE](results/timing.csv). The maximum basin difference was 0.00836 mm on a single day. Retain this caveat when interpreting individual events. The erosion-only pair had no such differences.

Keep the corrected candidate available for private qualification. The R11 worker still has the earlier executable. A deployment change would require a paired binary and sidecar refresh, followed by the worker checks. Preserve the existing browser sign-in limitation in the R11 handoff.

Before R13, agree on Blackwood protection margins and the treatment of archived versus revised erosion parameters. Preserve a matched erosion control when evaluating the soil revision. Review the hydraulic inputs independently of sediment. Keep fully exposed transport, independent basins and calibration outside this replay. No wider rollout is implied.

[Daily series](results/outlet.csv.gz) · [All hills](results/hills.csv.gz) · [Largest changes and totals](results/contrasts.csv) · [Input identities](results/inputs.json) · [Deck hashes](results/decks.csv.gz) · [Checksums](evidence.sha256)
