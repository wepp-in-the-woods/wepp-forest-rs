# R12b · Does Cedar need the bedrock conductivity map?

30 December 2026 · [Interactive map and hydrographs](cedar-boundary.html) · [Methods and replay](methods.md) · [R12a flushing study](../r12a/README.md) · [Campaign](../package.md)

**Lowering the basin mean explains Cedar’s improvement at the gauge.** The lower uniform history improved 21 of 23 autumn flood volumes. Redistributing conductivity at that mean improved four volumes and made the aggregate deficit about two percentage points larger. The map changed which hills supplied storm water enough to matter for sediment source studies.

## A matched test

R12a showed that the historical Cedar bedrock conductivity map improved autumn floods relative to the new default of 0.10 mm/h. That comparison lowered the watershed mean and restored spatial variability in the same step. We ran a third history at the map's actual area-weighted mean to separate those changes.

| Run | Bottom conductivity | Interpretation |
| --- | --- | --- |
| C | Uniform 0.10 mm/h | Earlier continental soil build |
| U | Uniform 0.059168 mm/h | Lower the mean without spatial variation |
| H | Mapped 0.000025–0.125 mm/h | Restore the spatial pattern at the same whole-area mean as U |

The candidate executable, climate, exposed outcrop and rubble, vegetation, snow and groundwater settings stay fixed. U retains the same erosion settings on hill 24 as H. The original C history used different erosion settings there. See the [R12a exception](../r12a/methods.md#water-experiment). We made no sediment fit and changed no production settings.

## What reached USGS 14139700

We ran continuously from 1980 through 2003, including two years of initialization. The gauge comparison uses 7,942 daily values through 29 September 2003. Bias is relative to observed volume on the same dates.

| Discharge measure | C | U | H |
| --- | ---: | ---: | ---: |
| Daily NSE | 0.568 | 0.590 | 0.587 |
| Daily KGE | 0.733 | 0.776 | 0.770 |
| Total bias | +3.3% | +3.0% | +3.0% |
| July–September bias | +50.9% | +25.8% | +29.7% |
| Mean discharge during observed summer low weeks, m³/s (observed 0.238) | 0.526 | 0.418 | 0.434 |
| Volume bias over 100 flood weeks | −21.0% | −15.7% | −16.8% |
| Volume bias over 23 October–November flood weeks | −46.3% | −37.0% | −39.0% |
| Autumn peak-date discharge bias | −62.1% | −53.2% | −55.1% |
| Autumn peaks missed by more than half within one day | 13 | 8 | 8 |

Lowering the mean shifted autumn volume bias by +9.28 percentage points. Restoring the map shifted it by −1.96 points. The respective 95% ranges across 10,000 paired year resamples were +7.81 to +10.90 and −2.62 to −1.32 points. Both directions held after excluding the week with estimated observations and after dropping each peak year in turn. The ranges describe sensitivity to the years sampled. They leave gauge error and input uncertainty unresolved.

The choice of metric matters. Across all 100 flood weeks H had smaller daily mean absolute error than U in 57 windows, yet improved the volume in just 27. In autumn, H improved daily error in 11 of 23 windows. The average change was +0.039 m³/s, with a paired range from −0.002 to +0.091. The evidence is stronger for a change in weekly volume than for a consistent change in hydrograph fit.

## How the water moved

The [hillslope totals](results/hills.csv) cover all 864 hills and 1,904 OFEs. Fluxes in the table are in mm/year over the watershed for 1982–2003. Soil water is the average stock in mm on the specified date.

| Measure | C | U | H |
| --- | ---: | ---: | ---: |
| Surface export | 1,030 | 1,191 | 1,165 |
| Lateral export | 1,229 | 1,365 | 1,378 |
| Groundwater recharge | 767 | 464 | 476 |
| Soil water on 30 September | 343 | 411 | 400 |
| Soil water on 30 November | 695 | 738 | 730 |

The [mineral area calculation](results/weights.csv) helps explain the small recharge difference between U and H. The two cases have the same mean across the modeled area. Over the area that can drain through mineral soil, H averages 0.060790 mm/h. Applying each conductivity continuously to its mineral area implies a 12.84 mm/year difference. Actual recharge differed by 12.16 mm/year. The proximity is informative, but annual totals cannot separate the influence of the soil contact, water availability and frost.

## What sustains the summer excess?

All three histories overshot the observed low week in every year. Even in U, spring input to the channel network exceeded measured outlet discharge in 18 of 22 weeks. Channel travel and storage prevent direct attribution of gauge water to any one source.

Eight of the [observed low weeks](results/low.csv) had zero modeled precipitation and zero snowpack. Over those weeks U delivered 1.665 mm/day at the outlet against 0.923 observed. Hillslope recharge continued at 1.022 mm/day and channel seepage added 0.028. Springs released 1.176 mm/day. The groundwater store therefore supplied only 0.125 mm/day by net drawdown. Lateral drainage added a further 0.530 mm/day to channels.

This is a useful constraint on a future calibration. Much of the water that springs discharged was replenished during the dry weeks. Adjusting the 30-day turnover alone could shift timing while leaving the ongoing supply high.

## The map shifts which hills supply floodwater

All 431 hills with mapped conductivity below the mean had higher average September soil water in H than U. All 433 above the mean had less. [Group averages and contributions](results/groups.csv) show the scale of cancellation. Over the 23 autumn weeks, the first group added 174 mm of surface and lateral export over Cedar and the second group removed 261 mm. Their combined delivery fell by 87 mm before channel routing.

The [event contributions](results/contributors.csv) show why a single basin-average stock is a poor guide to individual events. The numbers below are H minus U in mm over Cedar. Opening stock is the day before the seven-day window. Delivery combines terminal surface and lateral flow.

| Observed peak | Opening soil water | Delivery from lower K hills | Delivery from higher K hills | Net delivery change |
| --- | ---: | ---: | ---: | ---: |
| 27 October 1994 | −11.03 | +5.60 | −1.61 | +3.98 |
| 25 November 1999 | −18.02 | +14.21 | −24.01 | −9.80 |

The lower-conductivity hills gained water in both windows. In October 1994 that gain outweighed the reduction elsewhere. In November 1999 the more conductive hills lost enough delivery to reverse the result. These changes describe hillslope outputs. The gauge also receives spring water and the routed effects of earlier inputs.

At the gauge the week of 27 October 1994 rose from 36.25 to 40.24 mm with the map, against 181.24 mm measured. The week of 25 November 1999 fell from 170.30 to 160.66 mm, against 375.28 mm measured. That second peak date had the largest daily discharge change between U and H over the full history. Flow fell from 17.10 to 15.52 m³/s, against an observed 42.76 m³/s.

## Decision

Use U as the simpler Cedar benchmark for discharge. Retain H to test spatial sensitivity when considering where water and sediment enter channels. The gauge alone cannot identify the true conductivity distribution. The comparison tests one lower mean, so it cannot establish an optimum or a transferable default.

Before changing groundwater parameters, compare observed and simulated recession rates after rain and melt cease. The low weeks still carry 75% too much water in U while autumn peaks remain severely attenuated. Check the simulated split between spring return and hillslope delivery in those recessions. Keep the erosion inputs fixed until the water benchmark is agreed and the hill 24 deposition limit is resolved.

## Evidence

[Daily water](results/daily.csv.gz) · [Discharge scores](results/discharge.csv) · [Observed low weeks](results/low.csv) · [Annual budgets](results/annual.csv) · [Matched monthly means](results/monthly.csv) · [Floods](results/events.csv) · [Window scores](results/windows.csv) · [Paired contrasts](results/contrasts.csv) · [Year sensitivity](results/sensitivity.csv) · [Largest changes](results/changes.csv)

[Inputs](results/decks.csv) · [Hill balances](results/balances.csv.gz) · [Watershed audit](results/audit.csv) · [Run identity](results/run.json) · [Evidence manifest](evidence.sha256)
