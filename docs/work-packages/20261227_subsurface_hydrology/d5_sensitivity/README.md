# D5 resolution sensitivity and soil contrasts

27 December 2026 UTC · [Campaign](../package.md) · [Plan](plan.md) · [Methods and replay](methods.md) · [Uniform planes](uniform.md) · [Cedar winter](winter.md)

**Hold D5 for operator review.** Keep synchronized integrated D4 at 1 m and 8 intervals/hour as the provisional calculation. Keep the 0.5 m comparison, finer clocks and analytical cascade control. Annual runoff responses to the tested soil changes are consistent in direction. Daily runoff and hourly peak responses can reverse. A separate winter discontinuity can affect both grids. These results support distinct assessments for annual budgets, event volumes and peaks. They do not qualify a grid or estimate field bias.

The [original numerical screens](../d5_sync/plan.md) still apply. Blackwood flood export and Cedar partitioning still fail them. The operator’s [archive analysis](uniform.md) reproduces exactly. On the uniform Cedar plane, 1 m versus 0.5 m gives zero runoff differences above 5% in 341 days with at least 10 mm on either grid. Seven hourly peaks exceed 5%. With 60/h on the fine grid the corresponding counts are zero and six. Changing the soil profile reveals larger sensitivities.

## What changes with a different soil profile?

Change the upper or lower 40 m of each 80 m synthetic plane. In the depth cases, remove the deepest source horizon. In the soil cases, replace the entire overlying profile with a same-basin example. Keep the original basal row across each plane as required by the input reader. Use 0.5 m surface strips throughout. Each run begins in 1980 with its own history. Evaluate Blackwood 1982–2025 and Cedar 1982–2002.

For each grid, subtract the uniform plane’s runoff from the changed plane’s runoff. The last column subtracts the 0.5 m response from the 1 m response. All values are mean annual surface export changes in mm/year at 8/h.

| Plane | Change | 1 m response | 0.5 m response | Difference |
| --- | --- | ---: | ---: | ---: |
| Blackwood | Shallower upslope | +1.645 | +1.642 | +0.002 |
| Blackwood | Shallower downslope | +1.190 | +1.199 | −0.008 |
| Blackwood | Alternate soil upslope | +1.826 | +1.815 | +0.011 |
| Blackwood | Alternate soil downslope | −0.069 | −0.068 | −0.001 |
| Cedar | Shallower upslope | +69.793 | +69.269 | +0.523 |
| Cedar | Shallower downslope | +193.443 | +193.800 | −0.357 |
| Cedar | Alternate soil upslope | +51.059 | +51.166 | −0.107 |
| Cedar | Alternate soil downslope | −511.029 | −512.001 | +0.972 |

[Responses](responses.csv) · [Annual components and daily extremes](partition.csv). Differences use unrounded values. Across all four changes per plane, no individual year switches the sign of the surface runoff response. Some years have zero response on both grids, especially on Blackwood. Individual-year response differences reach 3.555 mm on Cedar. The shallower outlet check at 16/h gives −0.362 mm/year on Cedar and −0.008 on Blackwood. This time check concerns that geometry alone.

The 1 m grid delivers more groundwater than 0.5 m in every evaluation year of **every tested profile** at 8/h. Mean annual groundwater increments range from +0.018 to +0.043 mm/year on Blackwood and +1.411 to +2.502 on Cedar including the uniform planes. The Cedar alternate upslope case combines +2.502 groundwater, −1.462 surface and −1.227 lateral into −0.187 mm/year total delivery. That cancellation hides a change of pathway. The direction of an individual year’s response can still reverse for lateral or groundwater delivery. In Blackwood in 2018 the shallower upper half changes lateral export by +0.195 versus −0.358 mm.

## Where the 1 m approximation matters

[Runoff and peak distributions](events.csv) · [Daily exceptions](tails.csv) · [Conditions on extreme days](context.csv). Compare each changed Cedar plane directly across grids. Select days with at least 10 mm from either grid in that configuration. Use the fine result as denominator. The samples differ because the soil controls how much reaches the surface.

| Cedar at 8/h | Days | Median absolute runoff difference | Largest | Above 5% | Median absolute peak difference | Largest | Above 5% |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Uniform | 341 | 0.77% | 4.89% | 0 | 0.92% | 7.91% | 7 |
| Shallower upslope | 368 | 0.52% | 8.62% | 5 | 0.70% | 19.29% | 13 |
| Shallower downslope | 473 | 0.66% | 6.33% | 1 | 0.77% | 7.55% | 3 |
| Alternate soil upslope | 381 | 0.67% | 27.04% | 8 | 0.60% | 20.44% | 11 |
| Alternate soil downslope | 28 | 0.97% | 7.04% | 1 | 1.09% | 13.20% | 1 |

* **March 1, 1997, alternate soil upslope.** Surface export is 11.620 versus 9.147 mm. Neither grid opens with snow or ice. Every column receives 55 mm liquid. The upper half starts 0.386 mm drier at 1 m and the lower half 4.607 mm wetter. The plane difference in profile water above the reserve falls from +2.111 to −0.050 mm that day. The seven-day export gap is still +2.834 mm. This identifies an antecedent stock difference. The [winter gate](winter.md) on the uniform plane does not account for this case.
* **January 11, 1991, shallower upslope.** The grids receive the same 65.827 mm liquid. Export is 20.273 versus 20.294 mm, yet the peaks in hour 22 are 3.182 versus 2.667 mm/h. A daily volume check would miss this peak difference.
* **Blackwood** supplies only two or three qualifying days per configuration. No qualifying day exceeds 5% in volume or peak. That sample provides little information about the tail.

## Does the direction of a soil response depend on resolution?

For a given change, include days with at least 10 mm in any of the four histories, changed and uniform on both grids. Count strict opposite signs in the two estimates of the response. These are paired scenario-days, with shared forcing and overlapping dates.

| Cedar at 8/h | Paired days | Volume reversals | Peak reversals |
| --- | ---: | ---: | ---: |
| Shallower upslope | 402 | 11 | 12 |
| Shallower downslope | 473 | 0 | 1 |
| Alternate soil upslope | 445 | 3 | 1 |
| Alternate soil downslope | 341 | 0 | 0 |

[Every reversal, both inputs and both responses](reversals.csv). Of the 14 daily volume reversals, none retain opposite signs over the seven days beginning on that date. Nine of 14 peak reversals persist for the largest hourly rate in the same seven-day windows. This conditions on the daily reversals. It does not measure the frequency of reversals in all possible weeks.

On **March 30, 1983**, making the upper half shallower increases Cedar’s peak from 4.537 to 4.944 mm/h at 1 m. At 0.5 m it decreases from 4.611 to 4.470 mm/h. Both grids retain their respective rankings over seven days. On **March 15, 1993**, alternate soil upslope changes daily volume by −0.255 and +0.570 mm. The seven-day changes agree in sign at −24.793 and −24.400 mm. No Blackwood daily sign reversal occurs in the limited wet sample.

## Scientific assessment for review

1. **Annual water yield.** The provisional grid preserves the direction of the annual surface response to these large soil contrasts. Keep the signed groundwater increment visible alongside total yield. A tolerance on total yield alone would accept compensating changes in delivery pathways.
2. **Events and peaks.** The uniform-plane percentages understate the largest discrepancies. For a decision that depends on a ranking, report both estimates and the absolute change in response. Treat a reversal as unresolved. A longer accumulation period can stabilize volume while leaving peak rankings sensitive.
3. **Winter state.** [The matched trace](winter.md) finds refrozen ponded water with no active soil front. Heating can leave this ice in place. It subsequently activates winter precipitation processing. This also occurs on the provisional grid and warrants separate review of the thaw logic.
4. **Future treatment comparison.** Once authorized, pair disturbed and undisturbed histories on each grid with the same forcing. Estimate disturbed minus undisturbed runoff, then subtract the fine estimate from the coarse estimate. Screen sign, size, peak and sediment separately. The present soil contrasts do not establish disturbance rankings.

[Run manifest](manifest.csv) · [Reproduction checks](reproduction.csv). All 20 new plane histories pass the five daily ledgers. Across 230,400 traced column-hours the largest absolute link and column discrepancies are 1.60 × 10⁻¹⁴ and 4.26 × 10⁻¹⁴ m³. Full-history plane drift stays below 9 × 10⁻¹⁰ m³. Conservation does not resolve the ranking or frost questions.

**Operator decision needed before D6.** Review the winter behavior and set acceptable absolute effects by decision, component and time support before changing qualification. Keep D6–D8 blocked. Defer an implicit solver, new physics, calibration, disturbance and sediment. No production changes or routed evaluation.
