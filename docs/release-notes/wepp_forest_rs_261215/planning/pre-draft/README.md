# WEPP-Forest 1.0.0 evidence before drafting

**[Open the six-page figure review](evidence.pdf)** · [Migration checklist](migration.md) · [Repeat the calculations](methods.md) · [Review findings](review.md)

This working record compares the Linux programs distributed as **261210 WQbeta6, revision 2** with **Rust 1.0.0, build 261215**. It supplements the [report plan](../plan.md) and [historical appendix](../forest-ledger.pdf). It leaves the previous reports and the Rust 0.1 proof intact. Separate AI reviewers checked the scientific results, implementation and figure readability. The [draft review](../../publication-review.md) records the completed validation program and pending publication decision.

## What belongs in the opening

Keep **Release in Brief** and **Scope and Change Coverage**. Start with what readers use WEPP-Forest for, the move from Fortran to Rust, the public calculations and what changed since the [December 10 report](https://wepp.cloud/weppcloud/static/reports/wepp/release-notes/wepp_261210_wqbeta6/wepp_261210_wqbeta6_release-notes-r1.0.pdf). Explain how the team followed water, soil and nutrients from one day to the next, then tested whole watersheds against gauges. Keep the method illustration and the first snowfall in the [opening preview](../report-plan.pdf). Save individual case names and scores for the figures.

Two findings should shape the summary. Both models came close to multi-year gauge totals in two previously calibrated watersheds and underestimated large floods. The reported volume differences depend on whether estimated days are included. Some farms could see substantial changes in drainage or soil nitrogen even when the grain yield looks familiar. Readers need both findings before they decide whether to reuse earlier settings.

## What the figures establish

The six pages below are numbered within the [evidence packet](evidence.pdf). They are candidate illustrations for the report. The following text also describes them for readers who cannot see the plots. Values run from the beta to Rust unless identified as measurements.

### 1 · Begin with an amount we can count

- **Snow.** The first cold day at McCall delivered 5.90 mm of water on bare ground. At fresh densities of 50, 100 and 200 kg/m³, the beta stored 2.95, 5.90 and 11.80 mm. Rust stored 5.90 mm in all three runs. Changing density should change the depth for a given mass. The experiment fixes the rain threshold at 0 °C and settling density at 250 kg/m³. The [original extreme input](../plan.md#what-the-old-and-new-binaries-actually-did) stays separate.
- **Later snow.** Even at 100 kg/m³ the largest difference in stored water reached 128.62 mm on simulation year 5, day 128. The two values were 20.47 and 149.09 mm. Ten-year runoff totaled 1,837.51 and 1,881.36 mm. The first snowfall alone cannot explain later melt.
- **Starting pesticide.** The Grand Lake control supplies 1 kg/ha on foliage and 1 in each of three layers. The first inventory on January 1, 2005 was 7.01363 and 4.00000 kg/ha. The beta treated the supplied soil mass as a concentration and converted it again. Both programs received another 1 kg/ha during the three years. Cumulative decay was 7.98231 and 4.98360 kg/ha. The starting inventory has a known answer. Later losses also depend on weather and transport.

Use entries 066 and 109 alongside the [water histories](data/water.csv) and [chemical histories](data/chemistry.csv). Include 110 for the mineralization failure. The test with zero organic nitrogen in the top layer and 1 kg/ha in each deeper layer stops in the beta and completes in Rust.

### 2 · Check the drain and the irrigation calendar

At Hoytville the same five years of weather produced very different amounts of water in buried drains. Only the conductivity of the restrictive layer changes across the first three rows. A larger value lets water cross that layer more readily.

| Water calculation and setting | Tile drainage in beta / Rust, mm | Deep seepage in beta / Rust, mm |
| --- | ---: | ---: |
| Hourly, 0.001 mm/h | 2.53 / 589.54 | 881.08 / 68.96 |
| Hourly, original 0.01 mm/h | 2.53 / 257.19 | 881.08 / 508.93 |
| Hourly, 10 mm/h | 2.53 / 0.95 | 881.08 / 830.31 |
| Hourly, restrictive layer off | 2.53 / 0.95 | 881.08 / 830.31 |
| Hourly, original layer, pipe at 0.99 m instead of 1 m | 4.82 / 256.81 | 878.80 / 508.99 |
| Daily, original 0.01 mm/h | 396.10 / 393.94 | 476.65 / 491.34 |
| Daily, 10 mm/h | 3.77 / 3.13 | 993.21 / 1,003.29 |

The first four beta water files were byte-identical. With soil format 2006.2 the hourly beta ignored this setting. Rust combines the conductivities on both sides of the interface. Moving only the pipe by 1 cm left most of the difference. Snow and surface runoff already differed before the first tile difference on day 147 of 2014. At the original setting, hourly runoff totaled 413.79 and 464.60 mm. Neither the pipe test nor the conductivity test assigns the entire gap to one routine. Keep entries 069 and 116 distinct. The later Forest comparison of 295.73 mm used a different executable.

**Furrow watering.** In a one-year test using LaCrosse, Washington weather, the first depth difference was 40.54 versus 40.26 mm on day 150. At the close of day 168 the profiles held 533.78 and 533.71 mm. The programs then crossed the 30% irrigation trigger on different dates. Rust applied 40.16 mm on dry day 169. The beta applied 41.00 mm on day 170. Seasonal totals were 329.51 and 329.75 mm.

Holding the history through day 168 fixed within each version, we varied only the trigger for the next period. The beta watered on day 169 at 28.73% and stopped at 28.74%. Rust watered at 30.07% and stopped at 30.08%. Rust checks both root-zone and profile depletion. Total soil water cannot identify the limiting layer or the earlier source of the difference. See [daily records](data/focus.csv) and [all 1,102 runs](data/threshold.csv).

### 3 · Show the floods beside the water totals

Both programs used the same previously adjusted hillside inputs in each basin. The scores use daily mean discharge on later dates, including estimates in the gauge records. At Cedar the −2 °C setting determines whether precipitation becomes rain or snow. It leaves the weather record unchanged. Higher Kling–Gupta efficiency (KGE) and Nash–Sutcliffe efficiency (NSE) indicate closer agreement. Each reaches 1 for a perfect match. Negative bias means the modeled volume was low.

| Gauge and comparison | Days | Volume bias | KGE | NSE |
| --- | ---: | ---: | ---: | ---: |
| Blackwood, beta | 2,464 | −5.38% | 0.728 | 0.540 |
| Blackwood, Rust paired hourly | 2,464 | −5.73% | 0.700 | 0.511 |
| Cedar, beta | 3,194 | −2.38% | 0.816 | 0.648 |
| Cedar, Rust with Forest layout | 3,194 | −2.40% | 0.809 | 0.623 |

**Sensitivity to estimated days.** Omitting 322 Blackwood dates leaves volume biases of −6.90% in the beta and −7.23% in Rust. Omitting 145 Cedar dates gives −2.93% and −2.92%. The [recalculated scores](data/gauge_unflagged.csv) support the “within 6%” statement only when the full gauge series is used. Neither highlighted flood date is flagged as estimated.

On March 8, 1986, Blackwood averaged 26.05 m³/s at the gauge against 3.93 and 3.59 simulated. On November 25, 1999, Cedar averaged 42.76 against 28.50 and 28.11 m³/s. Keep [daily flood means](data/floods.csv) separate from the largest within-day discharge. Blackwood’s largest modeled peaks over the full history were 22.51 and 99.26 m³/s on October 25, 1982, during fitting.

**Where the difference entered.** Holding each compatible set of hillside files fixed, swapping the channel program changed daily KGE by less than 0.0001 in each of four comparisons. Changing the hillside producer had the larger effect on this score. On common inputs, the largest daily volume differences between routers were 2,756.75 m³ at Blackwood and 1,616.23 m³ at Cedar during scoring. Full-history maxima of 15,415 and 3,460 m³ occurred during fitting in 1982. These results apply to the tested settings. See [all nine gauge comparisons](data/gauge.csv), [daily extremes](data/contrasts.csv) and the [basin methods](methods.md#watershed-comparisons).

### 4 · Show where the soil went

At Grand Lake, the forest and fire tests changed soil parameters while holding the weather, slope and vegetation management fixed. Opening canopy and interrill cover were 40% and 30% in all three. In 2020–22, runoff rose from 208.32 to 221.64 mm on forest loam and from 225.17 to 238.22 mm on severely burned loam. Sediment leaving those slopes fell from 1.249 to 0.089 and from 4.769 to 1.341 kg per meter of width. Severe fire on clay loam gave the opposite sediment response, from 9.913 to 13.830 kg/m. These examples share weather. They do not establish field accuracy.

At the end of the three-section McMinnville road slope, 752 recorded dates over 16 years gave 71.320 and 38.420 kg/m. Rust recorded an additional 0.00185 kg/m on other dates. On day 321 of 2015 the two values were 3.069 and 0.847 kg/m. In the five-year alfalfa cutting test, runoff rose from 61.55 to 120.63 mm with zero recorded terminal sediment in both programs. See [terminal records](data/element.csv) and [event records](data/sediment.csv).

Blackwood exported 8,598 metric tons in the beta and 8,740 in Rust on the common layout during scoring. Paired Rust exported 4,599 t. Moving to paired inputs also changes channel exchange and activates the fitted settings. The measured **suspended** load estimate of 7,486 t covers a different quantity from total modeled sediment. Two floods, February 13–22 and March 6–11, 1986, accounted for 5,228 t of the suspended load estimate. The beta and paired Rust exported 477 and 450 t in those same 16 days. Outside all 17 fixed events the corresponding totals were 831 t estimated, 7,002 t in the beta and 3,596 t in paired Rust. The [event breakdown](data/events.csv) shows why even a close total could hide poor timing. Keep the [failed flood calibration](../../../../work-packages/20261216_blackwood_cedar_110/package.md) visible. Cedar has no sediment observations in this study.

In the smaller, synthetic Grand Lake network, the beta exported 15,975 kg and paired Rust exported 6,443 kg. The five-class check left 9,884.66 kg on the bed and closed to within 1.6 × 10⁻¹² kg per class and source. However, the day-one water residual was −279.35 m³ and the annual residual was −280.04 m³. The [subsequent investigation](../../../../work-packages/20261216_grand_lake_balance/package.md) traced this to treating mean delivery rates as endpoints. The correction came later.

### 5 · Check the soil after harvest

The Wilke study used an April 2023 soil test to initialize conditions. Its following-April sample was held out of the original fit. The same inputs were used in both programs. The [field reference values](references.csv) are from the Washington examples in the December 10 report.

| Wilke quantity | Field or estimate | Beta | Rust |
| --- | ---: | ---: | ---: |
| 2023 wheat, bu/acre | 38.7 | 38.46 | 39.05 |
| Grain nitrogen, kg N/ha | 51.9 estimated from protein | 51.67 | 49.30 |
| April 2024 nitrate, first 2 ft, kg N/ha | 25.8 | 34.30 | 22.67 |
| April 2024 nitrate, next 2 ft, kg N/ha | 25.8 | 16.74 | 9.25 |
| April 2024 nitrate, total to 4 ft, kg N/ha | 51.6 | 51.03 | 31.92 |

The [daily profile series](data/wilke_daily.csv) shows both reaching about 146 kg N/ha in early May after fertilization. Across the full 1.8 m, nitrate was still close at harvest, 61.04 and 60.19 kg N/ha. The gap grew from 0.84 kg N/ha on August 15 to 12.44 on September 15 and 18.68 on November 15. By April the two totals were 64.21 and 44.86. Dates identify simulation outputs. The field comparison uses the months and depths reported in the Washington study. Rust held more in active organic nitrogen, 313.65 versus 295.24 kg N/ha. Neither reported nitrate escaping through the bottom during this interval. The [independent budget sums](data/wilke.csv) close to within 0.000033 kg N/ha for each program’s own accounting boundary. The programs track surface residues differently. The split among residue, organic matter, gas and mineral pools needs review. Do not transfer the beta’s claim about following-spring nitrate to Rust.

### 6 · Test whether that result travels

Pullman uses one 30-year winter wheat, spring wheat and pea rotation. The two scenarios also vary spring fertilizer (115 and 100 lb N/acre) and wheat growth parameters. They cannot isolate the nitrogen calculation alone. In these scenarios, median March nitrate to 1.5 m changed from 104.76 to 6.91 kg N/ha with the stock calculation and from 105.10 to 6.65 with linear SoilN. The 105–150 kg N/ha band represents nearby studies. Each model median uses five late-rotation samples. Winter wheat in the stock case changed from 99.88 to 94.21 bu/acre and grain nitrogen from 134.42 to 111.87 kg N/ha. The soil difference warrants attention even where yields look plausible.

At Indian Head the May 5–August 29 average temperature in the upper 100 mm was 16.947 °C in both. Both produced about 1,900 kg/ha of dry grain. The difference falls below the beta’s 10 kg/ha print resolution. Both removed 38.015 kg N/ha in grain, yet nitrate to 1 m on August 29 was 77.10 and 47.05 kg N/ha. Use this specific test input separately from other fertilizer treatments in the beta report. [All crop and profile endpoints](data/fields.csv) include dates, units and sample counts.

## Release coverage

The [new change register](change-register.csv) preserves RN-01 through RN-06 and groups all [479 Rust commits](history.csv) into 28 topics. Each row identifies the report section, evidence and reason for grouping or exclusion. The [dependency record](dependencies.csv) ties the four manifests to the lock file. [The study index](../evidence.csv) separates work at the source cut, older replays and later studies. Checks on previous or later programs retain their original dates and scope.

The [Forest crosswalk](forest-crosswalk.csv) joins to the [reader ledger](../ledger.csv) by text ID. Each record gives the reason and, where a corresponding operation exists, a Rust location at the [1.0.0 source cut](https://github.com/wepp-in-the-woods/wepp-forest-rs/tree/122577e229dd88acdc4f02e86d008949a79e5936). A dash marks an absent counterpart. Preserve the Forest locations, inspection cues and historical severity in the appendix.

| Disposition | Records | Interpretation |
| --- | ---: | --- |
| Verified change | 4 | Paired evidence for 066, 069, 109 and 110 within the named tests |
| Different treatment | 132 | Source establishes a different approach. Its effect still needs a matched test before a numerical claim. |
| Retained | 42 | The relevant behavior persists. This can include an omission, as in 076. |
| Outside | 88 | Outside the path, withdrawn or later than the release |
| Component review | 9 | Mixed changes broken into [87 individual behaviors](components.csv). See the [review findings](review.md#historical-records). |

The additional tests found differences in crop-height validation and the number of supported input horizons. In the [barley example](data/crop_height.csv) a zero maximum height eliminated 6.93 mm of annual runoff in Rust. The beta rejected the input. A [direct withdrawal test](review.md#hourly-withdrawals) also produced negative water in one Rust soil layer. None of the 168 hourly comparisons exercised that path. The suspected 2020 layer defect retains its historical rating of possible.

These are **275 records**, including 234 repair patches. The separate open breakpoint timestamp finding is excluded. No count measures how many defects Rust fixed. For example, on January 1, 2014 at Hoytville, both water reports gave 3.87 mm and both periodic ELEMENT reports gave zero precipitation. Entry 076 is a retained reporting limitation. The [review record](review.md) lists the remaining decisions.
