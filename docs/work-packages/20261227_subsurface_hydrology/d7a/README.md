# Blackwood Creek under distributed drainage

28 December 2026 UTC · D7a closed · [Groundwater follow-up](../d7a1/plan.md) · [Interactive report](blackwood.html) · [Methods and replay](methods.md) · [Selection protocol](plan.md) · [Work package](../package.md)

Start with the [settings and calibration tables](blackwood.html#guide). D10 is the best archived-weather fit for D6. Compare Q25 with D25 to see what daily PRISM changes at fixed anisotropy 25 and Kcb 0.95.

**D6 retained room for calibration, but it did not recover the previous solver’s best daily fit.** At the selected settings its annual flow bias is only +0.62%. That agreement hides 154 mm of excess winter delivery and 153 mm of missing April–July flow each year. Review the seasonal and flood behavior before moving to Cedar.

## What the grid establishes

Each solver got four complete Blackwood histories, crossing conductivity ratio 10 or 25 with Kcb 0.80 or 0.95. Both selected 10 and 0.95. The ratio applies only to originally anisotropic horizons. All 16,802 daily USGS means from 1980–2025 count equally, including initialization and estimated flows. There is no holdout. The objective averages daily NSE and original KGE. Selection is confined to the tested grid. A maximum on both boundaries leaves the direction of improvement beyond them unresolved.

| Distributed solver | Ratio | Kcb | Daily NSE | Daily KGE | Mean | Volume bias |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| D6 | 25 | 0.95 | 0.7187 | 0.8582 | 0.7885 | +2.09% |
| D6 | 25 | 0.80 | 0.7072 | 0.8333 | 0.7703 | +7.33% |
| D6 | 10 | 0.95 | 0.7331 | 0.8677 | **0.8004** | +0.62% |
| D6 | 10 | 0.80 | 0.7228 | 0.8482 | 0.7855 | +6.10% |
| Previous | 25 | 0.95 | 0.7465 | 0.8739 | 0.8102 | −0.96% |
| Previous | 25 | 0.80 | 0.7375 | 0.8611 | 0.7993 | +4.63% |
| Previous | 10 | 0.95 | 0.7603 | 0.8763 | **0.8183** | −2.15% |
| Previous | 10 | 0.80 | 0.7531 | 0.8724 | 0.8127 | +3.66% |

The [paired differences](headroom.csv) show gains from the inherited 25 and 0.95 of 0.0119 for D6 and 0.0081 for the previous solver. Their selected difference is −0.0179, with a conditional 95% calendar-year resampling interval of −0.0363 to −0.0029. Omitting estimated gauge days leaves scores of 0.8029 and 0.8167. On 1982–2025 the selected scores are 0.7967 and 0.8177. Monthly fit is closer over the full record, with monthly NSE of 0.8295 and 0.8418. These are comparisons of fixed selections. The uncertainty interval excludes parameter selection and observation error.

[Standard hydrology and historical references](scores.csv) help separate the comparisons. Standard scores 0.8181 at 10 and 0.8116 at 25 with Kcb 0.95. N5 scores 0.8266 and wepp_260430 scores 0.6547 with their historical inputs. D6 and the previous distributed solver share corrected decks. They differ in soil geometry, thaw and drainage, so the gap cannot be attributed to one equation.

## Where the water went

| 1980–2025 mean, mm over modeled hillslope area | Gauge | D6 at 10 | Previous at 10 |
| --- | ---: | ---: | ---: |
| Annual outlet | 1,200.2 | 1,207.7 | 1,174.5 |
| November–March | 292.3 | 446.2 | 424.9 |
| April–July | 874.4 | 721.8 | 711.1 |
| August–October | 33.5 | 39.7 | 38.4 |
| Hillslope ET | — | 624.9 | 657.6 |
| Surface export | — | 402.2 | 365.6 |
| Lateral export | — | 792.6 | 795.7 |
| Groundwater delivery | — | 11.6 | 12.0 |
| Mean September soil storage | — | 66.0 | 74.1 |

The [seasonal ledger](season.csv) shows 32.7 mm/year less ET in D6 and 33.2 mm/year more outlet delivery. Most of the additional delivery arrives by surface flow. Dropping D6 anisotropy from 25 to 10 shifted 156 mm/year out of lateral export and increased surface export by 138 mm/year. That redistribution matters even when the outlet volume improves. April–July half-volume arrived 7.5 days early for D6 and 6.9 days early for the previous solver. August–October P10 was 0.0034 and 0.0038 m³/s respectively, against 0.0343 observed. Profile depletion includes drainage and uptake. It cannot independently validate transpiration.

The [50 observed floods](pools.csv) show less aggregate underprediction with D6. Peak bias on the observed dates improves from −15.7% to −12.0% and within one day from −7.8% to −3.2%. The largest selected daily difference was +4.58 m³/s on February 18, 1986. Observed, D6 and previous flows were 20.73, 24.03 and 19.45 m³/s. The 46-year volume difference totals +40.61 million m³.

The [review screens](screens.csv) flagged 12 of 244 selected comparisons. The November–March volume error increased by 21.3 mm. Four weekly volumes, two daily peaks, one recession, three half-hour peaks and one half-hour arrival also need review. On January 8, 2017 the observed half-hour peak was 47.2 m³/s. D6 reached 110.3 and the previous solver 98.4. On January 1, 1997 both exceeded twice the observed half-hour peak, even though the 48-hour volumes were within 4% of observations. Check the [half-hour records](blocks.csv), [storm totals](storms.csv) and [actual layer withdrawals](layers.csv) before interpreting a better aggregate score as better flood physics. These hydrographs do not qualify sediment predictions.

## What PRISM changes

Keep D6 at ratio 25 and Kcb 0.95 for this comparison. The [CLIGEN-RS weather study](prism/README.md) uses the original ×1.20 and the requested MELODIST H4 reconstruction. It includes 601 hills and one watershed file, each with 16,436 days. The archived deck carries 1980 into 1981. PRISM starts in 1981. Neither period has a holdout.

- On [common dates](common_season.csv) annual precipitation decreased 17.5 mm, ET increased 98.8 mm and outlet delivery decreased 117.2 mm. The archived Daymet deck already uses monthly PRISM adjustments. The two weather series average 80.2 and 129.5 wet days per year, respectively. Matching total precipitation alone would require about ×1.212.
- Monthly NSE increased from 0.813 to 0.869 while daily NSE decreased from 0.715 to 0.689. Flow bias changed from +2.90% to −6.94%. Daily NSE reaches 0.753 when comparing the next PRISM model day against today’s gauge value. This offset check leaves the primary scores and weather dates unchanged. The [January 1997 partition](phase.csv) is particularly diagnostic. The large, predominantly rainy input moved from January 1 to January 2. The simulated peak moved with it.
- [Common-pixel ASO SWE](grids.csv) on March 11, April 9 and May 14, 2022 was 456.9, 291.1 and 296.3 mm. The archived weather yielded 311.0, 59.9 and 59.4 mm. PRISM yielded 438.2, 167.4 and 244.9 mm. May depth rose from 0.215 to 0.796 m against 0.583 m observed. A closer SWE with excessive depth warrants checking density. ASO estimates SWE from depth and modeled density. The two measures share errors.
- [Station results](stations.csv) are mixed. On hill 149 the annual peak SWE error fell from 365 to 256 mm at Ward Creek but rose from 199 to 316 mm at Tahoe City Cross. Mean absolute melt-out error increased for all seven station–hill pairings. The five point stations and their proxy hills sample different locations and elevations. The SNODAS comparisons are assimilated SWE estimates with two possible model closes. Neither source independently measures basin-wide liquid release.

## Why daily and monthly fit disagree

The [storm intensity and fit comparison](blackwood.html#response) holds anisotropy at 25 and Kcb at 0.95. Archived Daymet has 38% fewer wet days and 87% higher mean generated peak intensity. Daily discharge changes correlate with observed changes at 0.679 for Daymet and 0.394 for PRISM. Of 50 floods, 25 peak on the observed date with Daymet and 18 with PRISM. Allowing one day either side reduces the gap in peak mean absolute error from 1.01 to 0.37 m³/s.

Omitting the week centered on January 1, 1997 from scoring reverses the daily NSE ranking. Omitting all 50 weeks leaves Daymet at 0.597 and PRISM at 0.674. PRISM also has lower weekly volume error and comes closer to four of five half-hour peak magnitudes, though all five arrive late. Check timestamps first, then isolate wet-day frequency and within-day intensity at fixed total precipitation and common weather. The [sensitivity calculations](methods.md#storm-intensity-and-flood-sensitivity) keep all simulation histories intact.

## Correction and verification

All eleven corrected histories completed with new passes for every hill. D6 and standard use Forest-RS `ae3db413`. The previous distributed control uses `dc39d2d6` with the same refreezing transfer repair. [Hill 44](methods.md#refreezing-failure-and-correction) exposed the shared defect. A frozen recipient could lose all displaced water. The repaired update conserved the 32.64 m³ transfer and completed all 46 years.

The [pre/post comparison](impact.csv) covers six previously completed treatments plus the 600 successful original P25 passes. Every available distributed pass matched. The standard solver changed one pass per ratio. Its largest daily outlet change was 0.000051 m³/s on January 13, 1994 at ratio 25. Total outlet changes were +32.82 m³ at 25 and +1.80 m³ at 10. The four low-Kcb cases have no complete pre-patch controls.

The [ledger](closure.csv) separates internal checks from rounded external records. Across the nine new distributed treatments the largest internal residual was 8.25 × 10⁻¹⁰ m³. The selected D6 external hillslope remainder totaled 2.59 mm over 46 years. It includes unreported surface and thaw storage. The signed routing residual totaled −3.06 m³. Unmet withdrawals totaled 0.652 million m³ and represent unsatisfied demand. PRISM omitted 2.25 mm of scheduled traces over 45 years. An energy budget cannot be inferred from daily SWE.

The [601-hill records](passes.csv) include observers and shared-host contention. Selected D6 used 35,601 CPU seconds for hills and 2,643 for routing. The previous selection used 41,282 and 3,714. Largest hillslope process RSS was 109 and 408 MiB respectively. At ratio 25 D6 instead used more hill CPU time than the previous solver, 36,938 against 33,523 seconds. Retain the [matched D6 benchmark](../d6_speed/README.md) for performance decisions.

## Recommended sequence

1. Retain the conservation fix. Keep the inherited calibration and ×1.20 as controls. The grid winner is an in-sample comparison, with no automatic change to defaults.
2. Check event timestamps against independent subdaily precipitation before fitting any multiplier. At fixed weather and storm generation, isolate scalar dew point in ET from hourly humidity in phase and melt. The current forcing contrast changes both.
3. Review the winter surface excess, short peaks and spring deficit together. Inspect the 1997 and 2017 storms and September drawdown before extending the grid. A precipitation correction that removes annual bias could worsen a seasonal bias.
4. Hold Cedar, sediment, broader calibration and further physics for operator review.
