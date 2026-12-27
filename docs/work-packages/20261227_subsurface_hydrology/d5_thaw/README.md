# Surface ice can thaw without a soil frost front

27 December 2026 UTC · [D5 campaign](../package.md) · [Plan](plan.md) · [Methods and replay](methods.md) · [Annual sensitivity](annual.md) · [Native Forest](native.md)

**Recommend surface-only thaw for operator review before D6.** The Rust winter calculation can create ice from ponded water, recognize it when deciding whether to run winter and then skip melting it under positive surface heating. The existing surface-thaw routine handles this state and routes the melted water. The synchronized integrated drainage calculation stays unchanged.

## A single cell isolates the missed thaw

Start with a 10 mm surface cell and 2 mm of ice, zero frozen thickness and zero front depth. With no snow or residue, the existing MLTTP half-cell path gives 35 W/m² at an adjusted +0.1 °C. In one hour, 126,000 J/m² divided by 335 MJ/m³ gives **0.376119 mm** of melt. Prescribe +2.5 W/m² below to distinguish two possible dispatches.

| Dispatch | Ice lost, mm | Latent use, J/m² | Interpretation |
| --- | ---: | ---: | --- |
| Original | 0 | 0 | No soil front, so no thaw |
| Ordinary branch 3 | 0.402985 | 135,000 | Partial thaw also calls the lower routine |
| Surface thaw alone | 0.376119 | 126,000 | Matches the surface heat available |

The extra 9,000 J/m² in ordinary branch 3 comes from the independently supplied lower flux. The experiment assumes that with **no lower frost front** the surface ice should consume only heat reaching it through the upper path. It leaves the existing two-interface calculation intact wherever there is a front.

The [scratch difference](surface.diff) acts only when the original selector returns 0, front depth is exactly zero, first-cell ice meets the existing 0.010 mm winter threshold, and signed surface heating is positive under the existing flux and temperature rules. Those calls use MLTTP and skip MLTBTM. The change preserves the winter gate, redistribution, daily exchange and cycle bookkeeping. No new coefficient or storage compartment is needed.

[Cell measurements](cell.csv) and [checks](checks.csv) cover 14 cases, three dispatches and both precisions. In an actual freezing call at −0.2 °C, 2 mm ponded water supplied 0.376119 mm of ice and used up the hour before soil freezing began. At +0.1 °C the surface-only path melted that ice. The saturated case sent the full melt back to the pond. At +1 °C with only 1 mm pore space left, the cell took 1 mm and the pond took the other 1 mm. All checks passed, including the values immediately below, at and above the activation and temperature thresholds.

## Cedar with the correction active throughout

Start every simulation in January 1980. On the 2 m soil plane at both clocks, the first changed column is 24 on February 4, 1997. The first call consumes 5,884.59 J/m², reducing ice from 0.127123 to 0.109557 mm. By day end WAT reports zero ice there, compared with 0.127123 mm in the parent. The [first calls](first_call.csv) and [first changed daily fields](first.csv) distinguish within-hour from end-of-day measurements.

![Column 25 loses its remaining surface ice by February 11 at 8/h and February 10 at 16/h. The original 8/h calculation retains 1.746 mm through February 13.](ice.png)

The [hourly comparison](ice.csv) shows the change in column 25, 48–50 m from the divide. During hour 13 on February 10 at 8/h, the original 1.746167 mm of ice remains unchanged. Earlier melts have already reduced the trial opening to 1.168234 mm. The surface routine melts another 0.127859 mm that hour. This accumulation clears by hour 10 on February 11. At 16/h a soil front still forms and both histories clear on February 10.

The [original March 1 split](../d5_sensitivity/winter.md) occurred in the same column. At 8/h, 2.121 mm of surface ice had activated winter even though no front or snow remained. At 16/h the same column bypassed winter. Now [column 25](column.csv) bypasses winter at both clocks without forcing the decision. Earlier melt also changes the entering stocks. The result therefore includes more than the [one-day intervention](annual.md#the-earlier-march-intervention).

| March 2, 1997 at 2 m soil | Original | Surface thaw alone |
| --- | ---: | ---: |
| Runoff at 8/h, mm | 4.280195 | 4.764736 |
| Runoff at 16/h, mm | 4.761027 | 4.767220 |
| Absolute difference, mm | 0.480832 | 0.002484 |
| Hourly peak at 8/h, mm/h | 0.588373 | 0.739104 |
| Hourly peak at 16/h, mm/h | 0.700675 | 0.740132 |
| Absolute difference, mm/h | 0.112302 | 0.001027 |

## The largest peak effect at 1 m comes from storm timing

On February 24, 1999 the 1 m and 8/h calculation received 33.9 mm precipitation, with a minimum temperature of +2.2 °C and no opening snowpack. Surface ice alone activated winter in columns 40–52 in the original history. Those 13 columns calculated just 0.025288 mm snowfall each. It melted that day, but the [winter routine](../../../../src/continuous/winter.rs#L346) preserves the hourly winter release whenever any snow forms. The remaining columns used the ordinary storm shape.

[Column groups](february24.csv) show that every group supplied 30.6995 mm after interception. The 13 winter columns supplied zero in the first two hours. The other 67 supplied 11.5062 mm each. With the correction, all 80 use the ordinary storm shape. The early increase over the plane is exactly the affected area fraction times the local change, 13/80 × 11.5062 = 1.870 mm. The same switch occurs in 7 of 40 columns at 2 m.

![At 1 m, using the ordinary storm timing throughout the plane concentrates supply and runoff into the early hours.](storm.png)

| February 24 at 1 m, 8/h | Original | Surface thaw alone |
| --- | ---: | ---: |
| First two hours of net supply, mm | 9.6364 | 11.5062 |
| Daily surface runoff, mm | 21.1590 | 21.1742 |
| Hour 2 peak, mm/h | 4.6092 | 6.1837 |
| Runoff centroid, h after midnight | 4.4853 | 3.2224 |

The hourly peak rises **34.2%** and the centroid advances **1.26 h**. This comparison explains the shift in supplied water directly. Runoff also depends on the history that produced the entering stocks. The [instrumented repeats](watch_manifest.csv) reproduce HBP, WAT and PASS byte for byte in both versions at both soil spacings. See [hourly supply and runoff](supply.csv) and [daily decisions](forcing.csv).

January 17, 1999 illustrates a different mechanism. At 1 m the two histories supply the same net water in every reported hour. Both enter winter in all 80 columns. Surface runoff falls from 31.873 to 30.028 mm while the peak stays at 5.310 mm/h. At 2 m and 8/h, January 16 closes with 817.849 versus 815.437 mm of profile stock above reserve. The next day runoff falls from 32.128 to 30.140 mm. Equal daily inputs alone cannot rule out effects carried from previous days.

## Annual consequences and numerical limits

[Changes from each parent](effects.csv) · [Annual and summer differences](corrected_years.csv) · [Matched dates](event.csv). The table shows corrected minus original for uniform Cedar. Use 1982–2002 for annual means and extremes. The largest annual change retains its sign. Wall times cover the successful one-worker simulations with output and depend on concurrent load.

| Soil, clock | 1997 surface, mm | 1997 delivery, mm | Mean delivery, mm/year | Largest annual delivery change, mm | Year | Calls | Wall, s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 m, 8/h | +0.4775 | −0.0020 | −0.00121 | −0.0680 | 1999 | 478 | 333 |
| 2 m, 16/h | +0.3706 | −0.0024 | −0.00122 | −0.0679 | 1999 | 435 | 412 |
| 1 m, 8/h | +0.0959 | +0.0037 | −0.00078 | +0.0548 | 2000 | 747 | 878 |
| 0.5 m, 8/h | +0.0956 | +0.0083 | −0.00044 | −0.0443 | 1999 | 1,500 | 1,986 |

The full change affects more than the March 1 decision. At 2 m and 8/h in 1997, the additional 0.4775 mm of surface runoff is almost entirely offset by 0.4795 mm less lateral delivery. At 1 m, the largest annual surface change is +0.2120 mm in 2000. The large February 24 peak change persists at 0.5 m, where the hourly peak rises from 4.746 to 6.250 mm/h.

All **3,160** surface-only calls pass the [latent heat and water checks](methods.md#cell-and-energy-checks). Maximum absolute residuals are 2.19 × 10⁻¹¹ J/m² and 1.20 × 10⁻¹⁸ m or less. All five daily water ledgers pass and the largest absolute whole-hillslope cumulative drift is below 5.25 × 10⁻¹⁰ m³. Of 2,156 partial melts, 133 leave positive ice below the 0.010 mm activation threshold. Such remnants cannot by themselves activate winter. Their later reset still follows the existing model. The test establishes the heat cost of the new calls, with no claim that all subsequent phase changes have been audited. See the [manifest](manifest.csv).

### The comparison between grids

Both soil spacings use 0.5 m surface strips and eight intervals per hour. For the [event screen](pairs.csv) take evaluation days with 10 mm or more surface runoff on either grid. Compare absolute percentage differences relative to 0.5 m.

| 1 m versus 0.5 m | Days | Median runoff | Maximum runoff | Runoff above 5% | Median peak | Maximum peak | Peaks above 5% |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Original | 341 | 0.77% | 4.89% | 0 | 0.92% | 7.91% | 7 |
| Surface thaw alone | 341 | 0.77% | 4.89% | 0 | 0.90% | 6.24% | 6 |

The largest corrected percentage differences both occur on March 30, 1985, before the first thaw change. The March 2, 1997 runoff difference between soil grids moves from +0.0563 to +0.0524 mm. On that day, the improvement from the change is strongest in the separate **2 m clock comparison**. Across all days the largest absolute runoff difference between 8 and 16/h at 2 m falls to 0.1033 mm on January 10, 1997.

[Annual grid differences](annual_pairs.csv) remain directional. Corrected 1 m minus 0.5 m averages −1.344 mm/year surface, −0.342 lateral, +1.554 groundwater, +0.150 ET and −0.133 total delivery. Groundwater is higher in all 21 years. These component differences still exceed the original 1 mm/year screen for surface and groundwater. The [325 profile-year comparison](annual.md) covers the original model. We have no corrected heterogeneous or Blackwood histories here.

## Decision for review

Retain synchronized integrated D4 at 1 m and 8/h with the 0.5 m reference, finer-clock checks and analytical cascade fallback. The [campaign decision](../package.md#current-handoff) records acceptance of the numerical tradeoff. The original screens still show event and partitioning limits. The evidence gives little reason to introduce an implicit drainage solver.

Use the [surface-only dispatch](surface.diff) in both drainage arms from the first hour if the operator accepts its treatment of lower heat. Review peak magnitude, timing and consequential reversals of response between configurations separately from annual yield. The shift on February 24 illustrates how both grids can agree on a substantial change in peak flow. These synthetic histories provide no estimate of field bias. The [native review](native.md) establishes the behavior of the isolated decision blocks only. This investigation ends before D6 with production and native Forest unchanged.
