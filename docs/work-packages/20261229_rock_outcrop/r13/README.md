# R13 · Blackwood soil and climate comparison

30 December 2026 · [Campaign](../package.md) · [Methods and commands](methods.md) · [Protection decision](plan.md) · [Private Forest deployment](../r12_refresh/README.md)

**31 December 2026 · [Two verified corrections](corrections/README.md)** · Forest now reports zero frozen water on hill 333. CLIGEN regenerates all 24 typed climates without the workaround. Both fixes preserve the original downstream results. The release decision remains with R15.

**Original 30 December assessment** [Explore the comparison](blackwood.html) · [Approved protocol](plan.md) · [All checks](assessment/screens.csv)

The revised soils improve daily NSE and spring timing. They also increase an existing discharge surplus and make several floods too sharp. Neither soil set delivers the observed large sediment events. The [strict stock check](#physical-checks-and-one-exception) failed on a very small negative ice value. Three Daymet pairs required a [CLIGEN fix](#why-three-daymet-pairs-failed).

## Decision evidence

The reference **A** replays the archived GW8 Rule soils. **F** applies the revised profiles and fractional exposure with the archived erosion coefficients. **C** uses the same profiles and current erosion lookup. C and F agree exactly on hill water tables, ten-minute outlet volumes and reach groundwater. The primary comparison is C against A. F separates the changed erosion coefficients from the combined effects of mapping, soil hydraulic properties, storage and exposure. All three use Forest 5c7f9717 with the same historical weather and settings. The native wepp_260430 results provide historical context.

### A better spring fit leaves an annual surplus

| 1980–2025 | USGS | wepp_260430 | Archive | Revised |
| --- | ---: | ---: | ---: | ---: |
| Daily NSE | — | 0.542 | 0.732 | 0.758 |
| Daily KGE | — | 0.767 | 0.788 | 0.784 |
| Volume bias | — | −2.62% | +12.62% | +14.61% |
| Annual discharge (mm) | 1,200.2 | 1,168.8 | 1,351.6 | 1,375.6 |
| November–March (mm) | 292.3 | 477.0 | 538.5 | 533.8 |
| April–July (mm) | 874.4 | 642.2 | 745.3 | 774.2 |
| August–October (mm) | 33.5 | 49.6 | 67.8 | 67.6 |

Each season is closer to observed volume. The annual error still grows by 23.97 mm, above the approved 10 mm limit. Spring previously offset more of the winter surplus. April–July half-volume timing error improves from 6.87 to 6.07 days. The August–October low-flow 10th percentile increases from 0.0137 to 0.0184 m³/s, still well below 0.0343 observed. The [daily and monthly fits](assessment/fit.csv) include the 1982–2025 daily comparison, where NSE rises from 0.728 to 0.758 and KGE falls from 0.788 to 0.784. There is no independent validation period.

| Mean annual depth (mm) | Archive | Revised | Change |
| --- | ---: | ---: | ---: |
| Precipitation | 1,836.3 | 1,836.3 | 0.0 |
| ET | 481.7 | 456.9 | −24.8 |
| Surface export | 123.1 | 249.4 | +126.3 |
| Lateral export | 572.8 | 427.2 | −145.5 |
| Bottom drainage | 656.3 | 699.7 | +43.4 |
| Ordinary groundwater return | 439.9 | 511.7 | +71.7 |
| Overflow admitted to channels | 222.2 | 193.6 | −28.6 |

The loss of ET, mostly the plant term (−23.3 mm/year), nearly accounts for the added gauge delivery. The [water ledger](assessment/budget.csv) also shows mean pore capacity falling 28.9 mm while mean soil water rises 2.9 mm. Less storage capacity need not imply drier soil. The shift toward surface export is much larger than the change at the outlet. A larger share of groundwater returns by ordinary release. Deep seepage remains zero.

### Floods sharpen

Each revised case crossed 36 of 342 review limits. The [50 flood weeks](assessment/events.csv) account for 31 crossings in 21 weeks. Nine occurred on the observed peak day, ten for the best daily peak within one day, six for weekly volume and six for recession volume. None exceeded the arrival-day limit. Four further flags concern [half-hour peaks](assessment/storms.csv). Annual delivery accounts for the remaining flag. The counts overlap by event. They are decisions for review, not probabilities.

For the [largest 20 floods](assessment/pools.csv), peak-day bias improves from −31.0% to −29.5% but three-day recession bias worsens from −10.9% to −14.9%. Time above half the observed peak falls from 2.60 to 2.35 days against 3.15 observed. Across all 50 weeks, daily MAE improves slightly from 2.10 to 2.08 m³/s. The half-hour panels show where daily means conceal a short intense response.

| [January 1997](assessment/january.csv) | Observed | Archive | Revised |
| --- | ---: | ---: | ---: |
| 1 January mean (m³/s) | 56.63 | 55.50 | 60.66 |
| 2 January mean (m³/s) | 55.78 | 35.07 | 37.00 |
| Seven-day volume (million m³) | 13.06 | 11.81 | 12.36 |
| Three-day recession (million m³) | 6.54 | 4.43 | 4.38 |
| Highest half-hour mean (m³/s) | 82.54 | 118.36 | 139.60 |

On 1 January surface delivery to channels rises by 35.3 mm and lateral delivery falls by 18.4 mm. The daily peak error increases by 2.89 m³/s against a 2.83 m³/s limit. The revised half-hour peak arrives three hours early. Peaks also worsen in December 2005 (92.82 to 130.51 m³/s against 63.85), January 2017 and October 2021. April 2018 improves. A seven-day volume alone would miss this behavior.

### Snow changes little

All ASO and SNOTEL change screens pass. At the [ASO survey closes](assessment/grids.csv), the two simulations differ by at most 0.006 mm SWE and 0.002 cm depth. The larger issue is the common spring underestimate.

| 2022 survey end | ASO SWE (mm) | Revised SWE (mm) | ASO depth (cm) | Revised depth (cm) |
| --- | ---: | ---: | ---: | ---: |
| 11 March | 456.9 | 311.0 | 119.2 | 96.8 |
| 9 April | 291.1 | 59.9 | 59.6 | 16.6 |
| 14 May | 296.3 | 59.4 | 58.3 | 21.5 |

Peak SWE, peak timing, April SWE and matched melt dates are unchanged over [299 proxy-years](assessment/station_years.csv). See [station elevation, distance and errors](assessment/stations.csv). The largest daily basin SWE change was 0.147 mm on 20 May 1982. With identical input files the reported daily precipitation can differ slightly in timing. The largest difference was 0.0103 mm on 20 November 2014 and the 46-year sum differs by less than 10⁻⁹ mm. The [daily extrema](assessment/differences.csv) preserve these differences.

### The erosion lookup has little outlet leverage

| Suspended-load comparison (t) | Observed | wepp_260430 | A | F | C |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1982 through 29 September 1992 | 14,647 | 5,469 | 849.31 | 912.33 | 912.49 |
| 36 storm windows | 13,238 | 1,700 | 386.33 | 417.87 | 418.01 |
| Other days | 1,410 | 3,769 | 462.98 | 494.47 | 494.49 |

The [storm and intervening loads](assessment/windows.csv) never breach the worsening limit. The absolute fit remains poor. The observed 99th percentile of 51.96 t/day was exceeded on 40 days in 19 episodes. Neither revised case nor A crosses it even once. The revised maximum is 19.9 t/day against 2,458.5 observed. [Frequency and magnitude](assessment/frequency.csv) remain a concern even allowing for the difference between measured suspended load and simulated total sediment.

**Flushing alone cannot close the observed load gap under the simulated supply.** On 1 January 1982 the revised channel network contained 1,574 t in the bed and suspension. During the measurement period it received 1,042 t from hills and detached 1,800 t of fresh channel material. Even exporting every tonne, including the opening stock, would deliver at most 4,417 t, or 30.2% of the measured suspended load. This bound holds the simulated supply and initial inventory fixed. It cannot rule out larger real antecedent stores, episodic sources or different detachment rates. Repeated pickup of the same grains cannot create additional mass.

Over 46 years the [31 affected hills](assessment/hills.csv) supply 55.94 t with historical erodibility and shear and 61.28 t with the new lookup. The C minus F difference is +5.34 t at the channel entrances and +2.21 t at the outlet. During the observation period the lookup adds only 0.16 t at the gauge. The large flood and water changes survive with the erosion lookup frozen.

From A to C across all 46 years, hill supply increases by 2,044 t and fresh channel detachment by 52 t. The channel bed gains an additional 1,671 t. Only 424 t of the increase leaves the basin, allowing for rounding and suspended storage. [Channel accounting](assessment/sources.csv) separates net retention from gross redeposition. The largest delivery change, +29.15 t on 2 January 1997, falls outside the sediment record. These results cannot establish whether later floods flush a multiyear sediment inventory.

### Physical checks and one exception

All five hillslope balance checks passed. In C the maximum daily hill residual was 7.64 × 10⁻¹⁰ m³. Reconstructed recharge agreed within 9.10 × 10⁻¹³ m³ per reach-day. The maximum basin residual was 0.162 m³ with a 46-year signed sum of −4.80 m³. Across 523,019,208 pack calls the maximum mass and heat residuals were 4.45 × 10⁻¹⁶ m and 5.56 × 10⁻¹⁷ m melt equivalent. The revised network sediment residual was at most 6.77 × 10⁻⁸ kg per day, with a full-history source residual of 1.42 × 10⁻⁵ kg. [Hill and pack checks](assessment/closure.csv) · [Route receipts, classes and source budgets](assessment/routes.csv)

**The nonnegative stock requirement failed.** Hill 333, OFE 3, 10 April 1997 reports −7.275957614 × 10⁻⁹ mm frozen water in both revised cases. This is one shared OFE-day out of 39,232,670 per case. The installed executable reproduced all ten output files for that hill. [HBP field 901](assessment/ice.csv) encodes zero at its 1 nm resolution. The [follow-up](corrections/README.md) traced the cancellation to report conversion. The original files still fail the strict check. Diagnostic scoring preserves the signed value without clipping it. The same [3,807 OFE-day keys](assessment/revised_et_days.csv) also exhibit signed ET as in the archive, totaling −0.051 mm over the revised history.

## Recommendation

Keep the preset private. The [report and producer corrections](corrections/README.md) resolve the two software issues. For a subsequent controlled experiment, change only the upper mineral conductivity on the revised profiles while preserving exposure and the lower boundary. Compare the same four hills, half-hour peaks, spring recession and ET first. This would test a plausible driver of the faster response. Revisit channel supply and storage after the water comparison. Altering the erosion lookup alone has little leverage on the missing sediment tail. See the [R15 synthesis and exceptions](../r15/README.md) for the operator decision.

## The historical control

Use [GW8 Rule f100](../../20261228_groundwater/gw8/README.md) from January 1980 through December 2025, including initialization. The 601 hills, 2,335 OFEs and 315 channels retain the historical Daymet text files with precipitation ×1.20, management, Kcb 0.95, initial saturation 0.75, distributed D6, frost, Harder–Pomeroy at zero offset and the hourly single-layer pack. Shallow storage is 100 mm with 30-day turnover and full local return. Cedar's seepage and anisotropy experiments do not enter this reference.

The [hill audit](results/historical.json) found 601 byte-identical HBP files across 10,098,002 hill-days with the refreshed Forest revision 5c7f9717. The largest absolute hill water residual was 7.24 × 10⁻¹⁰ m³. All five water checks passed. Across 523,010,520 hourly pack calls the maximum mass discrepancy was 4.45 × 10⁻¹⁶ m and the maximum energy discrepancy was 5.56 × 10⁻¹⁷ m of melt equivalent. Rebuilding daily recharge by receiving channel gave a maximum difference of 9.10 × 10⁻¹³ m³. Reconstructed sediment input agreed within 7.0 × 10⁻¹⁰ kg per day.

The [fresh WEPPpy receipt](results/publication.json) covered 10,098,002 decoded records identical to the archive. The [new route](results/route.csv) reproduced all 17 watershed Parquet files byte for byte, including the gauge intervals, groundwater stores and sediment budgets. The largest absolute daily basin water residual was 0.244 m³ and the signed sum was −2.63 m³. The maximum daily network sediment residual was 6.31 × 10⁻⁸ kg. The 46-year source residual was 1.61 × 10⁻⁵ kg. The routing run used 319.74 s wall time, 2,315.90 s CPU and 543 MiB peak RSS while other work was running.

[Annual and seasonal accounting](results/reference.csv) gives 123.1 mm/year of hill surface export, 572.8 mm/year of lateral export and 656.3 mm/year of basal drainage. The groundwater store returned 439.9 mm/year through ordinary release and 222.2 mm/year through overflow. It also received channel recharge. Counting bottom drainage and subsequent groundwater return together would double count water. Gauge delivery was 1,351.6 mm/year. The [January 1997 week](results/january.csv) retains the two successive daily means of 55.50 and 35.07 m³/s. The table separates hill inputs from channel outputs. It does not tag the origin of water at the outlet.

The [observation checks](observations.py) reproduced the seven discharge masks, three sets of 50 flood windows, five half-hour panels, 144 grid comparisons and 299 station–proxy years. Suspended sediment spans 3,925 days through 29 September 1992. Keep the 36 original variable-duration storm windows covering 282 days. The seven-day flood windows answer a different question. The native wepp_260430 history remains available in the frozen D7a and sediment tables.

### Signed ET in the archive

The [39 affected dates](results/et_days.csv) include 3,807 OFE-days across 112 hills with negative reported soil evaporation. On 2,303 of those OFE-days reported plant transpiration is also negative. Every affected record matches the GW8 archive. The signed total is −1,491 m³, or −0.056 mm over 46 years. We retained it in the ledger.

The first example is hill 314, OFE 1, 18 February 1980. The archived climate gives Tmax −0.7 °C, Tmin −2.3 °C and dew point −0.4 °C. The reported plant and soil fluxes are −0.01533 and −0.00734 mm. All affected rows have negative vapor pressure deficit under the [EVAPPM equation](../../../../src/continuous/uptake.rs). The wet-canopy branch can add water to interception storage under negative demand. Root extraction is bypassed. Review the weather and the interpretation of signed demand separately. Conservation cannot establish that this represents observed condensation. All 48 four-hill climate histories had nonnegative reported ET.

## Which soils change

The private worker reproduced [RS5](../../20261229_rock_soil_builder/rs5/README.md) from the 34 survey units in both processing orders. The revised [OFE inventory](results/profiles.csv) assigns exposed rock plus half the rubble fraction to 12.48% of modeled area. The mineral profile depth changes on 669 OFEs covering 27.33% of area. Mean depth increases from 749 to 762 mm. Multiplying by the remaining mineral fraction gives 697 mm of mineral thickness per unit of total area. This geometric measure does not account for porosity or water retention.

| Hill | OFEs | Revised exposed area | Archived depth (mm) | Revised mineral depth (mm) |
| ---: | ---: | ---: | ---: | ---: |
| 381 | 2 | 39.17% | 300 | 300 |
| 591 | 3 | 12.43% | 380 | 380–610 |
| 581 | 5 | 8.70% | 580 | 380–610 |
| 549 | 8 | 20.70% | 250 | 380–610 |

These use the archived plane areas. On hill 549 the raster weighting alone gives 64.56% exposure. [RS5 explains the mismatch](../../20261229_rock_soil_builder/rs5/README.md). None of these four hills changes the three erosion coefficients. The basin comparison isolates the [39 other OFEs](results/erosion.csv) across 31 hills where the coefficients do change. They cover 30.86 ha, or 1.16% of area. Eight retain the mineral coefficients without a Disturbed replacement.

**Preserve the source horizon's ratio when splitting it.** On hill 2, OFE 1, a 510 mm horizon has ratio 1. The artificial break at 200 mm must inherit 1. An upper-zone preparation override would assign 25. The historical files have 550 isotropic layers ending at the split. The new mapping has 635. We changed only the source ratios of 10 to the calibrated 25 in scratch. Forest resolved identical depths and ratios for the two revised cases.

### Conductivity and storm response

**First-layer saturated conductivity decreases on 98.0% of the modeled area.** Weighting each first layer by its OFE area, the input mean falls from 205.6 to 56.1 mm/h. The revised Disturbed lookup assigns 60 mm/h on 83.1% of the area and 40 mm/h on 14.9%. The [per-OFE comparison](results/conductivity.csv) uses the first resolved mineral horizon. It describes a parameter, not the effective conductivity of the rock and soil mixture during a storm. Lower boundary conductivity decreases on 10.9% of area, increases on 13.5% and remains unchanged on 75.7%. Its area-weighted mean rises from 0.681 to 0.744 mm/h. The archived and revised profiles all start at 0.75 saturation.

The [four test hills](assessment/weather_effects.csv) illustrate different responses to the same archived forcing in the week centered on 1 January 1997. Depths are summed over the week and expressed over each hill. Arrows go from archived to revised profiles. All four retain their original erosion coefficients.

| Hill | Surface (mm) | Lateral (mm) | Bottom (mm) | Toe sediment (kg) |
| ---: | ---: | ---: | ---: | ---: |
| 381 | 58.4 → 369.1 | 597.4 → 286.4 | 0.29 → 0.18 | 185 → 839 |
| 591 | 303.0 → 595.1 | 398.8 → 56.3 | 0.28 → 14.29 | 160 → 363 |
| 581 | 392.8 → 451.9 | 181.9 → 181.2 | 17.10 → 17.22 | 10,939 → 10,603 |
| 549 | 682.2 → 654.4 | 10.2 → 17.5 | 16.88 → 21.31 | 18,149 → 13,917 |

On hill 381 the surface gain nearly equals the lateral loss. Depth stays at 300 mm while the first horizon falls from 630 to 40 mm/h. On hill 591 the lower boundary of the terminal OFE changes from 0.0018 to 1.8 mm/h. Annual bottom drainage increases from 5 to 457 mm. On hill 549 the revised soil is deeper and first-layer conductivity rises in seven of eight OFEs. Annual surface export decreases by 243 mm despite added exposure. The direction depends on the profile. At wet hill 581 more runoff coincides with less weekly sediment.

### Cost of this replay

Across the archived hills the observer used 24,604 CPU seconds. Across the revised hills it used 53,262. Median per-hill wall time rose from 27.5 to 40.1 seconds and the 95th percentile from 115.6 to 302.6 seconds. Maximum resident memory was 90.5 and 104.4 MiB per worker, respectively. Hills 330 and 565 each have two successive OFEs with 91% exposure. They took 2,099 and 2,676 seconds respectively. These long jobs determine when routing can begin.

The [per-hill table](assessment/hills.csv) includes the run costs. The observer adds work to both A and C. Concurrency and other activity differed. These figures document the campaign cost, not a matched release benchmark. F reuses 570 C rows. Its 31 independent runs used another 2,187 CPU seconds.

## The climate matrix

The [generator receipts](results/weather.csv) cover both observed profiles at each hill. Daymet and gridMET start in 1980. PRISM starts in 1981. Each pair ends in 2025. WEPPpy d84c01172 used CLIGEN-RS b63800b2 in the private image. The two profiles use smoothed daily air in Parquet v2 and bounded hourly air in v3. Both supply daily RH extrema for MELODIST H4. The hourly donor changes temperature timing. It supplies no precipitation.

| Daily source | Pairs passing installed generator | Paired days across hills | Source humidity |
| --- | ---: | ---: | --- |
| Daymet | 1/4 | 67,208 | Constant daily VP, 20,122 days with a saturation cap |
| gridMET | 4/4 | 67,208 | Supplied RH extrema |
| PRISM | 4/4 | 65,744 | VPD endpoints, 26 days using mean dew point |

A paired day counts once per hill. Daymet includes 48 masked calendar placeholders. Shared daily weather, storm shape, humidity, station and masks matched exactly in all 12 pairs, including three diagnostic pairs. The 4,803,840 reconstructed hourly values reproduced both daily extrema on every day. The installed Forest executable [consumed 24 histories](results/acceptance.csv) with the archived soils and [24 more with the revised profiles](assessment/sentinels.csv), covering 400,320 hill-days in each set. The maximum absolute daily hill residual was 1.49 × 10⁻¹⁰ m³.

### Why three Daymet pairs failed

The first failure in each is 7 June 1980, line 174, field 9. Hill 549 has 1,066.729 langleys/day. CLIGEN prints `****` in the four-character solar field and rejects that text when publishing the typed companion. Setting `output.quality: false` still fails because [text projection](https://github.com/rogerlew/cligen-rs/blob/b63800b2508e8d12de19f2d2cb5185458393a43f/crates/cligen/src/runspec/climate.rs#L412-L427) always parses the rendered file. There are 66 overflows on 549, 69 on 581 and 17 on 591.

The [scratch diagnostic](diagnostic.sh) widened only that field. All six affected files then retained exact input solar values. On 381 the [two unaffected Parquet files](results/width.json) remained byte-identical. The installed build is unchanged. The [31 December replay](corrections/README.md) verifies text compatibility, both profiles and Daymet units in a local build. This test used source shortwave times daylight divided by 41,840 J/m² per langley.

### What the air temperature reconstruction changes

For the nine hill–source pairs generated by the installed CLIGEN, hourly air increased mean daily SWE on the revised profiles in every pair over 1981–2025. The increase ranged from 6.6 to 19.2 mm. Mean annual surface export changed by −1.3 to +10.1 mm. During 29 December 1996 to 4 January 1997, surface export fell in seven pairs and rose in two. Both increases used PRISM. At wet hill 581 the weekly decrease was 15.8 mm with gridMET and 21.8 mm with PRISM.

Hill 591 illustrates why the soil and climate tests need separate controls. With gridMET and revised soils, switching to hourly air reduced surface export by only 0.03 mm/year on average, yet reduced it by 41.5 mm in the January week. The corresponding weekly reduction with archived soils was about 1 mm. This is a sensitivity to the combination of soil properties, weather and inherited storage. The four hill toes have no discharge gauges to rank these combinations.

In the three diagnostic Daymet pairs, hourly air added 16.7–18.6 mm of mean SWE and reduced weekly surface export by 17.3–26.3 mm. Keep them separate from the installed results. The [paired effects](assessment/temperature.csv) preserve the diagnostic tag, the soil interaction and the calendar mask. The [underlying values](assessment/weather_effects.csv) include the separate historical text runs. None of these alternate climates drives the basin comparison.
