# Synchronized D5 qualification

27 December 2026 UTC · [Campaign](../package.md) · [Plan](plan.md) · [Integration and arrival tests](integration.md) · [Methods and replay](methods.md)

**Hold D6–D8 for operator review.** The integrated calculation reduces the last Blackwood flood increment on the original grids. Even a further refinement to 0.25 m leaves 0.192 mm of January 1 sensitivity. Cedar’s November surface export and annual partition between surface water and groundwater also fail the numerical screens. Neither plane qualifies a grid. Keep the integrated method for investigation and the D4 cascade as the control and fallback.

The clearest explanation comes from the December 16 exchange. Two Blackwood profiles agree to 0.006 mm in total liquid. Replacing only the layers below 400 mm on the fine grid changes January 1 surface export by 0.410 mm. The 400–600 mm layer controls most of the December lateral difference in this intervention. Changes farther down largely survive until the storm. A similar plane mean hides the difference.

![Coupled soil-grid effects on Blackwood and Cedar, crossed liquid profiles and pulse timing](comparison.png)

## Blackwood

On the 80 m plane, keep surface strips at 0.5 m, atmospheric forcing hourly and the soil clock at 8/h. Use 1980 through December 1996 to build each opening. All depths below are mm over the plane. The [original cascade](../d5/half_events.csv) and integrated trial both see the live soil feedback to infiltration, evaporation and uptake.

| Soil spacing | December lateral | Dec 31 stock | Jan 1 cascade surface | Jan 1 integrated surface | Jan 1–7 integrated surface |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 2 m | 151.805 | 392.602 | 33.303 | 31.885 | 73.920 |
| 1 m | 152.862 | 391.553 | 32.687 | 30.730 | 73.822 |
| 0.5 m | 153.286 | 391.137 | 31.888 | 30.291 | 73.833 |

[Storms](storms.csv) · [Intake, return and band budgets](profile.csv). The integrated surface increments are −1.154 and −0.439 mm. The cascade gave −0.616 and −0.799 mm. Integration makes the first step larger and the second smaller. With 1 m surface strips the integrated 4 → 2 → 1 m changes are −0.767 and −1.154 mm. The direction of the trend depends on where refinement stops.

At **0.25 m surface spacing**, 1, 0.5 and 0.25 m soils yield 30.731, 30.292 and 30.100 mm. The last step adds 0.196 mm of December lateral export, lowers opening stock by 0.189 mm and increases storm intake by 0.161 mm. Changing the surface alone from 0.5 to 0.25 m at 0.5 m soil changes January 1 export by +0.0009 mm. The finer soil trend is encouraging but still exceeds the 0.1 mm event screen. These are successive grid increments. There is no independent runoff truth for this synthetic plane.

### Storm day or history?

The [nine December 31 liquid substitutions](swap.csv) in the figure retain all other state from the storm grid. On the 1 → 0.5 m refinement, changing the grid first contributes −0.00014 mm of surface export. Replacing the liquid then contributes −0.43913 mm. Changing the liquid first contributes −0.43502 mm, then the grid contributes −0.00425 mm. [Both paths](attribution.csv) implicate the antecedent liquid. The peak changes by −0.098 mm/h. Same-day lateral export changes by just +0.0058 mm.

The seven-day surface change is +0.011 mm on those two grids. A daily difference this large does not represent a comparable loss of water from the whole week. The 0.5 m grid admits 0.276 mm more on January 1 and returns 0.014 mm more from the soil. The surface and transit clocks continue past midnight.

### Which part of December matters?

[December 16 exchange](midmonth.csv) · [Liquid and flux windows](december.csv) · [Depth by band](layers.csv). The 1 and 0.5 m histories reach December 16 with 294.3836 and 294.3898 mm of liquid. Averaging the fine columns onto matched 1 m strips, then summing absolute layer differences, gives 1.335 mm over the plane. In the 20–40 m band alone the finer soil holds 1.755 mm more at 400–600 mm and 1.494 mm less at 600–800 mm. No ice remains at the substitution.

| Solver | December 16 liquid from | Dec 16–31 lateral, mm | Dec 31 stock, mm | Jan 1 surface, mm |
| ---: | ---: | ---: | ---: | ---: |
| 1 m | 1 m | 114.146 | 391.553 | 30.730 |
| 0.5 m | 1 m | 114.164 | 391.536 | 30.701 |
| 1 m | 0.5 m | 114.508 | 391.196 | 30.359 |
| 0.5 m | 0.5 m | 114.570 | 391.137 | 30.291 |

With common 1 m opening liquid the December lateral increment is +0.0187 mm. With common 0.5 m liquid it is +0.0614 mm. Both are small compared with +0.4241 mm when each run builds its own profile. The difference grows mainly on December 21–28 (+0.200 mm) and December 30–31 (+0.216 mm). December 29 contributes only +0.0013 mm, unlike the [cascade diagnosis](../d5_spatial/README.md). The [prescribed experiment](../d5_integrated/README.md) used the earlier cascade history and different fixed inputs. Its −0.009 mm result concerned a matched opening. Extending that inference to independent histories would miss the inherited distribution.

[Selective exchanges](depth.csv) replace the specified layers on the 0.5 m grid with the 1 m opening on December 16. Values are differences against the unmodified fine history in mm. Each intervention changes the inventory by the amount shown. The full exchange almost cancels the two large, oppositely signed deep interventions.

| Layers changed | Applied liquid | Dec 16–31 lateral | Dec 31 stock | Jan 1 surface |
| --- | ---: | ---: | ---: | ---: |
| 0–400 mm | −0.01483 | −0.01482 | −0.00001 | −0.000005 |
| 400–600 mm | −0.43873 | −0.39087 | −0.04786 | −0.04753 |
| 600–970 mm | +0.44740 | +0.00040 | +0.44699 | +0.45704 |
| 400–970 mm | +0.00866 | −0.39056 | +0.39921 | +0.40959 |
| All | −0.00617 | −0.40538 | +0.39920 | +0.40959 |

The 400–600 mm exchange removes water that would largely have drained laterally during December. The deeper exchange adds water that largely remains stored. Together they leave more water entering the flood. The effects are conditional on the receiving history. This locates a consequential profile difference by December 16. Its formation earlier in the year remains unresolved.

## Cedar

On the same 0.5 m surface series at 8/h, October 26–27, 1994 lateral export is 4.500, 4.502 and 4.495 mm. The three histories admit 223.878 mm and export no surface water. Lateral increments reverse and grow slightly but remain below the event screen. The [200 mm screen](../d5/diagnosis.py) finds no qualifying column-hours in October.

| Soil spacing | November 25, 1999 surface, mm | Centroid, h | Lateral, mm | Seven-day surface, mm | Mean JAS stock at 20–40 m, mm |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 2 m | 1.727 | 13.533 | 7.673 | 4.516 | 236.13 |
| 1 m | 1.202 | 14.125 | 7.648 | 4.064 | 229.05 |
| 0.5 m | 1.028 | 14.111 | 7.651 | 3.565 | 227.78 |

November surface increments contract in one day but exceed the screen. The weekly changes grow in magnitude. The centroid changes by +0.591 and −0.014 h. Qualifying perching counts are 1, 0 and 2 column-hours with 0.065, 0 and 0.142 mm of associated gross lateral draw. This sparse, grid-dependent signal cannot establish perching as the cause of Cedar’s missing autumn response.

[Annual and summer contrasts](increments.csv). At 8/h on the last common 1 → 0.5 m soil step, Cedar mean ET falls by 0.150 mm/year. Surface export rises by 1.354, basal drainage falls by 1.553 and groundwater delivery falls by 1.554 mm/year. Total delivery rises by just 0.132 mm/year. The compensating changes fail the 1 mm/year component screen. The largest JAS band shift contracts from 7.088 to 1.401 mm. On Blackwood the corresponding ET increments are −0.753 and −0.241 mm/year, then −0.092 on the quarter-metre refinement. The management-only percentage test does not apply to any of these physical grid changes.

## Clock accuracy and cost

The finer clocks below are numerical references. Only the unit pulse has a known target. On 0.5 m soil the [pulse](../d5_integrated/transport.csv) centroid errors are +0.184, +0.080, −0.002, −0.048 and −0.077 h at 8, 16, 32, 60 and 120/h. Variance still falls from 3.704 to 3.224 h² between 32 and 120/h, far above the analytical 0.0833 h². The nearly exact 32/h centroid is consistent with cancellation between space and time errors. At 120/h the 0.5, 0.25 and 0.125 m centroids are 80.423, 80.484 and 80.520 h. The [two-delivery trial](integration.md) improves local arrival accuracy but fails 18 ordering checks. Continue to refresh all spatial openings together.

The [coupled reference runs](planes.csv) keep forcing hourly. At 0.5 m soil and surface, use 60/h for comparison. Surface depths are mm on January 1, 1997 and November 25, 1999. CPU seconds include diagnostics for the complete history.

| Intervals/h | Blackwood surface | Cedar surface | Blackwood CPU s | Cedar CPU s |
| ---: | ---: | ---: | ---: | ---: |
| 8 | 30.29109 | 1.02759 | 1,045 | 2,559 |
| 16 | 30.28216 | 1.02628 | 1,443 | 2,932 |
| 32 | 30.27805 | 1.02555 | 1,989 | 3,518 |
| 60 | 30.27630 | 1.02529 | 2,986 | 4,575 |

The synchronized cascade at 8/h used 856 and 2,466 CPU s respectively. With soil spacing fixed at 2 m and surface at 1 m, 8 to 120/h increased CPU time from 281 to 1,496 s at Blackwood and 409 to 1,801 s at Cedar. The last 60 to 30 second refinement changed January surface export by −0.00022 mm and Cedar October lateral export by +0.000011 mm. The earlier October trigger jump did not recur. Across both clock sweeps the largest 8, 16 or 32/h discrepancy relative to the finer reference on the designated storms is 0.0148 mm in surface depth and 0.00544 h in a surface centroid. At 32/h the fine-grid 1 to 0.5 m soil changes remain −0.442 mm on Blackwood and −0.174 mm on Cedar.

### Daily exceptions

[Full-history daily maxima](daily.csv) show why the designated storms alone cannot qualify a clock. [Cedar daily context](exceptions.csv) records entering stocks, water supply, seven-day totals and the column with the largest closing soil difference against 120/h at 2 m soil. Numbers are mm.

- March 2, 1997 surface export increases from 4.2802 at 8/h to 4.7624 at 120/h. Three columns enter with snow and ice at 8/h, two at 120/h. Column 25 receives 14.012 versus 12.800 mm liquid and closes with 899.167 versus 890.411 mm. Seven-day export is much closer, 33.287 versus 33.298 mm. The entering states and supply have already diverged.
- January 9, 1997 surface export increases from 5.2944 at 32/h to 5.3948 at 120/h. Both give column 17 the same 13.9 mm supply, yet its closing profile differs by 3.80 mm. The 60/h result is 5.3944 mm. The initiating branch remains unresolved. This is a distinct sensitivity from the October 1994 test.
- Changing surface spacing alone shifts designated storm export by at most 0.00136 mm. A larger storage difference occurs on May 3, 1999 at Cedar. The 2 and 1 m surfaces at 8/h enter with three and four snow-covered columns. Their liquid supplies differ by 0.433 mm and closing soil by 0.899 mm. Do not generalize the small flood-day effect to all stocks.
- At 0.5 m soil the largest Cedar daily surface differences versus 60/h are 0.0993, 0.0224 and 0.0424 mm at 8, 16 and 32/h. They peak on different dates. Blackwood’s maxima are 0.0377, 0.0158 and 0.0050 mm, all on January 2, 1997. A faster clock does not guarantee a smaller worst-day difference.

**Adaptive stepping.** An [exact quiet-hour bypass](quiet.csv) preserves all checked trace and output bytes. At 32/h on 2 m soil it skips 152,033 of 403,248 Blackwood hours (37.7%) and zero of 210,384 Cedar hours. Blackwood CPU time falls from 556 to 512 s. Cedar varies from 739 to 712 s despite no skipped intervals. The timing comparison is noisy. A stationary-hour optimization is physically justified where it applies. The evidence does not support an active-flow adaptive rule or a universal clock. Nominal kh Δt never exceeds 0.199 on the planes. A stability limit alone would miss the inherited profile differences and daily exceptions. Further active refinement should be tested against error in both exports and stores, with synchronized clocks at shared faces.

## Verification and decision

[Schedule comparison](scheduling.csv) · [First differences](first.csv) · [Management checks](regroup.csv) · [Run manifest](manifest.csv). The four rescheduled cascade histories reproduce the archived daily surface and lateral depths. The largest difference in any checked daily field is 5.82 × 10⁻⁹ mm in Cedar soil on September 11, 1992. Archive files differ at finer precision after immediate volume transfer. All four same-build repeat controls reproduce HBP, WAT, PASS and the selected trace bytes. All 28 regroupings pass, with a maximum ET change of 2.19 × 10⁻¹⁴%. Full and evaluation differences are zero.

Across 360,960 traced distributed column-hours in the plane and control tables the largest link and column residuals are 6.75 × 10⁻¹⁴ and 1.47 × 10⁻¹³ m³. The largest absolute daily audit residual is 9.15 × 10⁻¹¹ m³ and absolute cumulative drift is at most 3.32 × 10⁻⁹ m³. Interior layers show no excess at the sampled closes. The peak top excess of 0.000987 mm lies inside the original 0.001 mm return deadband. All 76 histories together used 18.1 CPU hours.

**Recommendation for operator review.** Keep the synchronized experiment and the cascade available. Do not select a grid or reopen D6. The integrated correction improves spatial contraction on the finer Blackwood grids, but a faster clock does little to the December profile gap. The next useful test would trace formation of the 400–600 and 600–970 mm differences upstream of 40 m before December 16, and check the Cedar winter transitions at matched entry states. Decide whether to revise the spatial representation before another qualification. These synthetic experiments make no claim about field runoff or watershed performance.
