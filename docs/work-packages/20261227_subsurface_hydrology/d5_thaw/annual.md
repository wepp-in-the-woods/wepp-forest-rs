# Annual resolution differences before the thaw correction

27 December 2026 UTC · [D5 decision](README.md) · [Prior configurations](../d5_sensitivity/methods.md) · [Data](annual.csv) · [Individual years](years.csv)

The independent archive reduction reproduces the operator’s annual results. Compare 1 m minus 0.5 m soil spacing, both at 8/h with 0.5 m surface strips. Use synchronized integrated D4, five synthetic soil configurations and complete histories from January 1980. Blackwood contributes 44 evaluation years per configuration (1982–2025) and Cedar contributes 21 (1982–2002). The grids share the same forcing. Years retain memory and the profiles share climate. These are descriptive differences with no independence assumption.

Values are mm/year. The last column counts individual profile-years with absolute differences above 1 mm. It describes the distribution and does not change the pre-existing annual diagnostic.

| Plane | Flux | Signed mean | Mean absolute | Absolute P95 | Worst absolute | Above 1 mm |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Blackwood | Total delivery | −0.413 | 0.476 | 1.331 | 3.106 | 22/220 |
| | ET | +0.422 | 0.422 | 1.206 | 2.575 | 17/220 |
| | Lateral | −0.429 | 0.485 | 1.375 | 3.157 | 23/220 |
| | Surface | −0.009 | 0.015 | 0.113 | 0.467 | 0/220 |
| | Groundwater | +0.025 | 0.025 | 0.050 | 0.069 | 0/220 |
| Cedar | Total delivery | −0.213 | 0.933 | 2.273 | 4.516 | 41/105 |
| | ET | +0.233 | 0.250 | 0.974 | 1.436 | 4/105 |
| | Lateral | −0.810 | 1.218 | 2.843 | 5.018 | 55/105 |
| | Surface | −1.148 | 1.345 | 3.736 | 5.092 | 58/105 |
| | Groundwater | +1.745 | 1.745 | 2.972 | 3.515 | 100/105 |

The 95th percentile of the absolute annual difference divided by that year’s fine-grid delivery is **0.277% at Blackwood and 0.093% at Cedar**. Maxima are 0.739% and 0.174%. The worst absolute total occurs in 1996 with the alternate soil upslope at Blackwood and 1998 with that soil downslope at Cedar. Blackwood’s largest percentage occurs in 1994. The 1 m estimate has higher groundwater delivery in all 325 comparisons. The fine calculation also has numerical error.

## The earlier March intervention

[Recomputed intervention](intervention.csv). Inverting the March 1, 1997 winter decision for just one column is different from changing thaw wherever the condition arises. On the original 2 m soil plane the inversion produces the following changes from the unmodified calculation in mm.

| Intervals/h | March 2 surface | March 4–7 surface | Annual surface | Annual lateral | Annual delivery | Annual ET |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | +0.251930 | −0.252110 | −0.000047 | +0.000048 | +0.000002 | 0 |
| 16 | −0.284234 | +0.284355 | −0.000236 | +0.000235 | −0.000002 | 0 |

The largest daily shift reverses almost completely during March 4–7. Annual numbers this small describe cancellation in the archived output precision. Use the [full correction](README.md) to assess a change to the frost calculation.

## Implications for qualification

The [recorded decision](../package.md#current-handoff) retains 1 m and 8/h. Keep the original component screens visible as diagnostic benchmarks. Assess the intended use separately.

* **Annual water yield.** Report paired signed mean, absolute P95 and worst year in mm and as a fraction of the fine annual yield. Judge the differences against an independently specified effect size for the intended use. These observed percentiles should not set their own acceptance thresholds.
* **Water pathways.** Continue reporting surface, lateral, groundwater and ET separately in mm. A small delivery difference can hide substitutions among pathways. Percentages are unstable for very small components.
* **Event decisions.** Prioritize peak timing and magnitude and sign changes in paired responses. Record absolute effect sizes on both grids and whether the sign changes persist at the relevant accumulation period. The [existing soil contrasts](../d5_sensitivity/reversals.csv) apply to the parent calculation. Disturbance and sediment comparisons remain deferred.
