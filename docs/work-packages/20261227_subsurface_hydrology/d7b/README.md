# D7b · How much water crosses the bottom of the soil?

28 December 2026 UTC · Forest-RS `ae3db413` · WEPPpy `0ec9a204c` · [Interactive comparison](boundary.html) · [Protocol](plan.md) · [Methods and reproduction](methods.md) · [Work package](../package.md)

**Keep Cedar’s bedrock map and review Blackwood’s annual surplus before moving existing projects.** The new lower boundary improves Blackwood’s dry-week median, but its annual flow bias rises from +2.1% to +12.6%. Removing Cedar’s override makes already underestimated autumn floods smaller. The results support preserving explicit overrides and treating the new survey default as a starting assumption.

## What changes in the soil file?

The Forest-RS producer converts a survey restriction’s conductivity to mm/h by multiplying µm/s by 3.6. Where no restriction is mapped, it supplies **0.10 mm/h**. That second value is a modeling assumption. A mapped zero remains zero. Existing project overrides still win.

The two basins answer different questions. Blackwood shows what removing the historical divisor and then changing the fallback do separately. Cedar already supplies its own spatial map, so it shows what would happen if a project owner removed that map. These are fixed-parameter tests of terminal conductivity in prepared hillslope files. Neither uses a new calibration of precipitation, recession, vegetation or snow.

## Blackwood Creek

### Where the new groundwater comes from

On the 1989–2005 window used by [Brooks et al. (2016)](../d7a1/plan.md), restoring survey conductivity accounts for about 93% of the rise in groundwater discharge. Raising the fallback from 0.01 to 0.10 mm/h adds the remaining **43.3 mm/year**. The latter affects 113 hills covering 11.2% of the watershed. These cases all retain 0.04/day recession.

| Model or boundary | Surface mm/year | Lateral mm/year | Baseflow mm/year | Total mm/year | Baseflow share |
|---|---:|---:|---:|---:|---:|
| Brooks et al., modeled | 135.9 | 502.3 | 423.7 | 1,062.0 | 39.9% |
| wepp_260430 | 289.9 | 893.9 | 11.9 | 1,195.7 | 1.0% |
| D25 archived profiles | 283.5 | 967.9 | 11.2 | 1,262.6 | 0.9% |
| Direct survey, 0.01 fallback | 148.0 | 608.6 | 616.9 | 1,373.5 | 44.9% |
| Direct survey, 0.10 fallback | 134.9 | 587.7 | 660.2 | 1,382.8 | 47.7% |

The [two paralithic classes](blackwood/hills.csv) at 0.756 and 1.8 mm/h cover 55.7% of the area and supply 594.1 of the 660.2 mm/year. Restoring conductivity where an earlier rounding step sealed 31.3% of the basin contributes just 1.8 mm/year. The extensive low-conductivity lithic soils and the more conductive paralithic soils behave very differently. A uniform fitted conductivity obscures that distinction.

### Two historical estimates, two different questions

Brooks et al. give a modeled fraction. Dobre et al. (2022) give the reservoir coefficients in [Table 3](https://doi.org/10.1016/j.jhydrol.2022.127776). We derived a separate [historical balance](blackwood/archive.csv) from the [Dobre archive](https://doi.org/10.4211/hs.12fce010911045f5b879730ad1f38388). For the common January 1990–September 2014 dates the archive yields 654.3 mm/year of groundwater versus 643.8 with the new rule. The fractions are 63.1% and 49.3%. D6 delivers 210.1 mm/year more lateral flow and 69.7 more surface flow. Those differences explain why the groundwater volumes are close while the shares differ.

The archive used direct conversion on 528 hills. On 153 other hills the footer equaled the deepest soil horizon’s conductivity, 25.2–558 mm/h. The new fallback is much smaller. Forcing, mapped area, profiles and initialization also differ. Neither historical fraction is a groundwater observation.

### Gauged flow and the water balance

| 1980–2025 | USGS | D25 | Survey + 0.01 | Survey + 0.10 |
|---|---:|---:|---:|---:|
| Outlet mm/year | 1,200.2 | 1,225.3 | 1,341.6 | 1,351.2 |
| November–March mm | 292.3 | 460.5 | 525.0 | 527.6 |
| April–July mm | 874.4 | 723.0 | 747.2 | 751.5 |
| August–October mm | 33.5 | 41.8 | 69.4 | 72.1 |
| ET mm/year | — | 607.8 | 491.3 | 481.7 |
| Groundwater mm/year | — | 11.2 | 610.7 | 654.2 |
| Median dry-week end m³/s | 0.0555 | 0.0079 | 0.0470 | 0.0538 |
| Flow retained after seven days | 88.2% | 76.9% | 75.7% | 76.3% |
| Spring center error, days MAE | — | 8.45 | 4.59 | 4.32 |
| Daily bias | — | +2.09% | +11.78% | +12.58% |
| Daily NSE | — | 0.7187 | 0.7462 | 0.7458 |
| Daily KGE | — | 0.8582 | 0.7814 | 0.7728 |

The [annual and seasonal budgets](blackwood/budget.csv) explain the larger discharge. Relative to D25, percolation into groundwater rises by 645.1 mm/year. Lateral flow falls by 375.9, surface flow by 141.1 and ET by 126.1. Reservoir and other storage changes account for the remaining difference. Less water stays available for plant uptake and evaporation. The largest ET reduction is in April–July, 92.1 mm. The lower boundary shifts water between export pathways **and** changes the total leaving the hillslope.

Raising only the unmapped fallback adds 43.5 mm/year of baseflow and 9.6 mm/year of routed flow over the full history. Relative to the survey case with 0.01, it triggers none of the discharge and water budget [review screens](blackwood/screens.csv). Most of the larger regression relative to D25 follows from restoring mapped K. The lower [joint score](blackwood/fit.csv) persists without estimated days. Its [paired 95% range of change](blackwood/uncertainty.csv) is −0.0555 to +0.0087 versus D25 and −0.0060 to −0.0026 versus Survey.

The [dry-week median](blackwood/dry.csv) looks good even though flows decline too rapidly. The August–October tenth percentile is still only 0.0077 m³/s against 0.0343, while total flow is more than double the observed seasonal volume. Those errors coexist with a winter excess of 235.3 mm and a spring deficit of 122.9 mm. Altering recession alone cannot remove this annual surplus at zero seepage.

### Flood response and sensitivity to scoring dates

The January 1, 1997 daily mean moves from 75.32 to 54.73 m³/s against 56.63 observed. That one day supplies 21.8% of the reduction in summed squared daily error. Removing the entire week from scoring still gives NSE 0.7245 versus 0.6992 for D25. Across all 50 observed peak weeks the net contribution to the squared-error reduction is only 4.5%. Most of the improvement comes on other dates. See the [influence analysis](blackwood/influence.csv).

Only 14 of 50 peaks move closer to the gauge. Peak MAE rises from 3.43 to 3.79 m³/s. Twenty-four [flood windows](blackwood/events.csv) cross at least one review limit, including 21 peak regressions. On December 31, 2005 the daily peak drops from 34.17 to 25.27 m³/s against 37.94 observed.

The [January 1997 half-hour peak](blackwood/storms.csv) drops from 166.12 to 117.59 m³/s, still above the observed 82.54 and 3.5 hours early. At the same time, the 48-hour volume drops from 10.08 to 7.69 million m³ against 9.71 observed. Four of five storms cross the 48-hour volume screen. Improving a single daily mean can conceal the wrong hydrograph shape.

### What the snow comparison rules out

The lower boundary hardly changes Blackwood snow storage. Across 46 years the maximum absolute difference in daily basin SWE is 0.1243 mm. At the [ASO survey closes](blackwood/flights.csv) the largest change on 29,393 common cells is 0.0043 mm or less. On April 9, 2022 the new rule gives 59.9 mm SWE against 291.1 observed. Mean depth on the 3,610 sampled cells is unchanged at 0.171 m against 0.706 m. The [seven SNOTEL proxy comparisons](blackwood/stations.csv) show identical peak and melt-out errors. These results leave the original spring snow deficit unresolved. They do not qualify unsampled snow depth.

## Cedar Creek

The prior project assigns each hill one value from a bedrock raster, scaled by 0.25. All nine survey units lack an identified restriction. Rebuilding these profiles **with their project override** retains the original mapped conductivities. Taking away the override would set all 864 hills to 0.10 mm/h.

| Annual hillslope balance, 1982–2002 | Project map | No map, 0.10 | Difference |
|---|---:|---:|---:|
| Surface runoff, mm | 1,059.3 | 891.5 | −167.8 |
| Lateral flow, mm | 1,431.4 | 1,270.4 | −161.0 |
| Groundwater release, mm | 514.3 | 852.6 | +338.2 |
| Delivery, mm | 3,005.0 | 3,014.4 | +9.4 |
| Groundwater share | 17.1% | 28.3% | +11.2 points |
| ET, mm | 688.7 | 682.2 | −6.5 |
| Mean September soil water, mm | 446.6 | 378.2 | −68.4 |

The [623 hills below 0.10](cedar/hills.csv) cover 79.3% of the area and add 362.4 mm/year of basin-equivalent groundwater. The other 241 lose 24.1. Increased drainage leaves a drier profile approaching the autumn storms. The large transfers between pathways mostly cancel in annual delivery. The September storage loss exceeds the 15 mm review screen.

### What reaches the gauge?

| Cedar daily discharge | Mapped control | Without map |
|---|---:|---:|
| 1982–1994 NSE / KGE | 0.514 / 0.702 | 0.477 / 0.639 |
| 1982–1994 volume bias | −0.82% | −0.61% |
| 1995–September 2003 NSE / KGE | 0.623 / 0.792 | 0.591 / 0.752 |
| 1995–September 2003 volume bias | +6.03% | +6.48% |
| Mean absolute peak error, first 50 floods | 5.28 m³/s | 5.98 m³/s |
| Mean absolute peak error, later 50 floods | 4.76 m³/s | 5.16 m³/s |

Both [periods](cedar/fit.csv) favor retaining the map. Excluding estimated days preserves the result. The paired 95% ranges for the change in the mean of NSE and KGE are [−0.0688 to −0.0310 and −0.0649 to −0.0067](cedar/uncertainty.csv). Dry-week flow was already high. Removing the map raises the later [median](cedar/dry.csv) from 0.521 to 0.633 m³/s against 0.278 observed.

The two [historical floods](cedar/events.csv) give a physical reason to retain the map. On October 27, 1994 the soil opens with 467.6 mm under the map and 396.4 without it. Both receive 142.4 mm of local liquid. Daily discharge falls from 1.65 to 1.09 m³/s against 22.12 observed. On November 25, 1999 opening soil water falls from 797.5 to 739.1 mm and surface runoff drops from 54.3 to 31.3 mm. Discharge falls from 12.88 to 8.04 m³/s against 42.76 observed. The original control already misses both peaks badly. Removing the map aggravates those misses. The results support an antecedent storage explanation without isolating it from the simultaneous change in drainage during the storms.

## Verification and decision

All 2,329 histories in the three assembled cases passed the surface, soil, link, lateral and hillslope audits. These include 496 identical Blackwood histories reused from D7a1. All three networks completed. The [Blackwood](blackwood/closure.csv) and [Cedar](cedar/closure.csv) ledgers give maximum absolute daily internal residuals below 10⁻⁹ m³. Daily reservoir reconstruction errors stay below 0.000002 mm and the absolute cumulative signed channel solver residual is below 3 m³ on each new route. Channel unmet demand remains separate. All three input sets rebuilt byte for byte. The Blackwood WAT, PASS and channel reductions reproduced byte for byte. The [independent checks](verify.py) reconstruct fit, timing-window integrals, water budgets, hashes and review flags from the downloadable evidence.

**Retain the new producer rule as a documented starting assumption for new survey soils. Preserve explicit project overrides.** There is no basis here to recommend replacing a calibrated bedrock layer with 0.10 throughout a watershed, or to migrate existing projects automatically. Blackwood’s calibration does not transfer unchanged to direct survey K. The 0.10 fallback alone has modest additional effects there. Cedar cannot determine the best fallback because its matched baseline already incorporates a map and a multiplier.

Before further calibration, check the extent and hydraulic connection of Blackwood’s two paralithic classes, and compare the 126 mm/year ET reduction with independent ET and seasonal storage evidence. On Cedar, preserve the map while investigating the autumn storage deficit and storm response. Do not compensate for those changes by tuning recession or precipitation. This study makes no decision on sediment, fire effects or a new solver. Stop for operator review.
