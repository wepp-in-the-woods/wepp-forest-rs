# D5 review of spatial transport and flood response

27 December 2026 UTC · [Campaign](../package.md) · [Plan](plan.md) · [Reproduction and cost](methods.md) · [Strip budgets and maps](location.md) · [Numerical tests](numerics.md)

**Reject the tested reconstruction. Retain the cascade as a control. Keep D6–D8 blocked for operator review.** The two synthetic 80 m planes still lack a qualified soil grid. Fine spacing changes which layers accept water during December. On January 1 this changes the space left for infiltration, the water moving across the surface at midnight and the timing of discharge. The limited face is much less dispersive but creates new extrema under uniform recharge. It fails before the expensive candidate qualification runs. Its effects on Cedar’s coupled response remain unknown.

## Blackwood convergence

[Rechecked control](../d5/half_events.csv) with 160 surface strips and eight internal soil intervals/h. Values are mm over the plane, except peak in mm/h. Actual integrations cover 1980–2025. The last two columns are signed changes from the preceding soil grid.

| Soil, m | December lateral | Dec 31 stock | Jan 1 surface | Peak | Δ stock | Δ surface |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 148.180 | 396.227 | 33.303 | 6.012 | | |
| 1 | 150.198 | 394.215 | 32.687 | 5.787 | −2.012 | −0.616 |
| 0.5 | 151.498 | 392.922 | 31.888 | 5.553 | −1.294 | −0.799 |

These are successive differences. No plane grid is an independent truth. Storage differences contract while the flood export differences grow. Both exceed 0.1 mm. Surface centroid changes of −0.014 and −0.026 h stay inside 0.1 h. The final refinement changes seven-day surface export by −0.270 mm. [Local accounting](location.md) places most of the additional infiltration between 40 and 60 m, opposite in sign to the change at 36–37 m.

The [nine uninterrupted liquid exchanges](../d5/swap.csv) reproduced both paths. Starting at 1 m, changing storm resolution first adds 0.052 mm, then substituting the fine opening removes 0.851 mm. Changing the opening first removes 0.846 mm, then refining the storm adds 0.047 mm. Only liquid was moved, before the reporting snapshot. Each receiving history retains its own snow, vegetation, thermal and surface state. The replacement in the fine storm with the coarse opening adds 1.294 mm to storage. All mapped layers conserve their donor volume. The three self-replays retain HBP bytes. This establishes a conditional effect of opening liquid, leaving the question of where that difference arose.

## How the December increment develops

The [matched trials](matched.csv) prescribe the same 1 m opening by depth, hourly surface intake and thermal changes over corresponding intervals, while varying transport spacing. The following values are December 16–31 terminal lateral export in mm. SWU uses recorded potential and recomputes withdrawal at the local stocks. With imposed fluxes, any return leaves the soil balance. These trials cannot predict surface runoff.

| Calculation | 2 m | 1 m | 0.5 m | 0.25 m |
| --- | ---: | ---: | ---: | ---: |
| Lateral recession alone | 62.8870 | 62.8883 | 62.8883 | 62.8883 |
| Add actual intake, vertical off | 121.5983 | 121.6202 | 121.6232 | 121.6240 |
| Allow vertical competition | 113.6696 | 114.5467 | 114.9840 | 115.2094 |
| Add evaporation and prescribed root debits | 110.6334 | 111.4816 | 111.9157 | 112.1401 |
| Recompute SWU | 110.6334 | 111.4816 | 111.9157 | 112.1401 |
| Reconstructed face with SWU, rejected | 112.2826 | 112.3623 | 112.3528 | 112.3516 |

Turning vertical losses off forces 67–68 mm back to the surface in the intake trial. That is an isolation test. With vertical competition, changing from 1 to 0.5 m under SWU reduces downward flux across 400 mm from 95.905 to 95.375 mm and increases lateral flow by 0.434 mm. The same increment before ET is 0.437 mm. Absolute ET matters, but changing the spatial average for SWU produces very little change in total withdrawal. Applying SWU to paired fine stocks and demands after averaging adds 0.000088 mm over 38 days versus 15.5855 mm total [local uptake](uptake.csv). The largest layer draw difference is 0.0341 mm. This comparison holds the source potential fixed.

Where the histories are matched matters. Matching the 1 m opening on December 1 and running at 0.5 m adds 0.884 mm through December 31. Matching on the 16th adds 0.434 mm. Waiting until the 29th leaves only 0.067 mm over the last three days, even though the original histories differ by 0.412 mm on the 29th alone. The following [depth substitutions](depths.csv) use the fine grid, fine inputs and selected replicated 1 m opening layers. They distinguish inherited gradients from errors generated after each starting date.

| Start and substituted depth | Opening intervention, mm | Remaining December lateral, mm | Change, mm |
| --- | ---: | ---: | ---: |
| Dec 16, none | 0 | 112.782 | |
| Dec 16, 200–400 mm | −0.047 | 112.734 | −0.047 |
| Dec 16, 400–970 mm | +0.042 | 111.963 | −0.819 |
| Dec 29, none | 0 | 43.835 | |
| Dec 29, 200–400 mm | −0.661 | 43.251 | −0.584 |
| Dec 29, 400–970 mm | +1.304 | 43.834 | −0.0002 |

A small difference in the plane total at depth conceals large differences in local receiver space. On December 16 the deeper profile controls how much can leave 200–400 mm vertically. By December 29 the liquid already in 200–400 mm drives most of the lateral response. Its fine-grid opening mobile fraction grows from 0.078 on December 29 to 0.552 on January 1. Its centroid shifts from 68.96 to 56.66 m as recharge fills the layer upslope. On January 1 it closes full for 15.49 area-weighted hours versus 12.43 at 1 m. The [hourly maps](location.md) show both downstream recession and upslope growth of the wet area. Thus the well-mixed transport error interacts with receiver capacity. The tests do not assign the entire coupled discrepancy to spatial dispersion alone.

## Averaging and feedback during the flood

[Six additional full histories](rooms.csv) hold the surface solver and forcing fixed and prescribe January 1 hourly top-layer room per 0.5 m surface strip. Rows identify the receiving soil history. Columns give the origin of that prescribed room. The pair mean averages adjacent fine values before evaluating infiltration. Entries are surface export in mm.

| Soil | 1 m room | Fine room | Pair mean of fine room |
| --- | ---: | ---: | ---: |
| 1 m | 32.6873 | 33.0271 | 33.0208 |
| 0.5 m | 33.1314 | 31.8881 | 31.9022 |

On both grids, pair averaging adds 0.01654 mm to intake versus local evaluation. Its runoff effect is −0.00627 mm at 1 m and +0.01404 mm at 0.5 m. That is small compared with the 0.799 mm native gap. Replacing the entire hourly room history is different. Imposing fine room on the 1 m soil admits 0.595 mm more but increases return from 0.0038 to 1.1469 mm. The same forced intake in the isolated soil replay returns 1.1469 mm. Room, incoming water and local drainage must be consistent. Simply changing the averaging of the surface input has little support.

## Qualification and recommendation

- The [independent tests](numerics.md) establish cascade spreading and a conservative but inadmissible reconstruction. At 0.5 m and 8/h pulse variance falls from 40.500 to 3.139 h² against 0.0833 h² analytically. The reconstructed centroid misses by 0.417 h. On the matched 0.5 m soil case, the December 16 to January 1 calculation took 0.310 s versus 0.267 s, and 32/h took 1.182 s. These are isolated kernel times. A coupled implementation would also need synchronized neighbor states.
- The [control matrix](../d5/planes.csv) and [event differences](../d5/event_steps.csv) reproduced the independent clock and surface results. Changing from 60 to 30 seconds shifted Blackwood January runoff by −0.000021 mm and Cedar November by −0.000012 mm. Cedar October lateral export was 4.328775 mm at either clock. At 1 m soil, halving surface spacing changed Blackwood runoff by about 0.0011 mm.
- Cedar histories cover 1980–2003. October 26–27, 1994 lateral increments contract from +0.089 to +0.045 mm, with zero surface export. The conditional 200 mm perching indicator never occurs then. On November 25, 1999 it appears for two fine-grid column-hours only. The November surface increments reverse from +0.118 to −0.114 mm and centroid changes are −0.287 and −0.155 h. [Perching](../d5/profile.csv) is grid sensitive and cannot establish the cause of the autumn response.
- [Annual differences](../d5/increments.csv) use Cedar 1982–2002 and Blackwood 1982–2025. The final Cedar refinement changes annual surface, lateral, basal and ET by +1.526, +1.656, −2.600 and −0.616 mm/year. Blackwood lateral and ET change by +1.390 and −1.408. The terms exceeding 1 mm/year are contracting but unresolved. The physical grids change summertime moisture availability. Cedar July–September stock in the 20–40 m band drops from 248.27 to 237.21 to 231.95 mm.
- All [28 equivalent regroupings](../d5/regroup.csv) pass in both modes. Full and evaluation totals agree exactly. The largest individual year or July–September difference is 2.19 × 10⁻¹⁴%, below 0.1% with exact zero required at zero reference. Native duplicate traces and files match. The [audits](series_audit.csv), contact tests and matched repeats passed. Closure alone does not qualify either method.

For operator review, retain these tests and reject the fixed opening and midpoint multipliers. A future D5 study could reconstruct the integrated flux through field-capacity activation with a source-consistent bound and check the same recharge case before scheduling uninterrupted Cedar and Blackwood qualification. The current evidence does **not** warrant reopening D6. No candidate or grid is frozen.
