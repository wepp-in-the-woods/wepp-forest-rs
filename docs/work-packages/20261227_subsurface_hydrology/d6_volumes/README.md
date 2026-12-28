# D6 · How much soil detail can we afford?

28 December 2026 UTC · [Campaign handoff](../package.md#current-handoff) · [Source geometry benchmark](../d6_speed/README.md) · [Methods and replay](methods.md)

**Keep compact D6 with one soil volume per source OFE.** Even doubling the volumes missed the [runtime requirement](../controls.md#d6-performance-requirement) on all four test hills. The experiment also shows why some hills are sensitive to the simplification. On Blackwood 101 the number of soil volumes changes antecedent water. On Blackwood 561 the location of the flatter terrain controls how much of the simulated discharge leaves at the surface.

The original surface strips, management, forcing, sediment domains and hourly exchange stayed fixed. We varied the number of liquid stores along the slope within each overland flow element (OFE). Each store has the original vertical soil layers. All builds are experimental. The comparisons assess the model's sensitivity to spatial representation. We have no measured hydrographs at these individual hillslope outlets.

## Cost of the first subdivision

Median elapsed seconds over three full histories per case, rotating processor assignments. Each executable used one worker. The original D6 driver sets the budget. Compact D6 retains the same results with smaller hydraulic histories.

| Hillslope | OFEs | Surface strips | Original D6 | Compact D6 | Two volumes per OFE | Over budget |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Blackwood 101 | 1 | 13 | 5.02 | 4.82 | 5.83 | 16.1% |
| Blackwood 561 | 1 | 27 | 6.23 | 6.17 | 6.63 | 6.4% |
| Blackwood 581 | 5 | 150 | 56.75 | 53.84 | 64.78 | 14.1% |
| Cedar 381 | 1 | 3 | 3.05 | 2.73 | 3.79 | 24.3% |
| Sum of medians | | | 71.05 | 67.56 | 81.03 | 14.0% |

[Timing](timing.csv) · [First runs and pilot](runs.csv) · [Repeats](repeat.csv)

The highest resident memory across these repeats was 92.2 MiB for original D6, 71.3 MiB for compact D6 and 74.3 MiB for two volumes. Independent soil storage avoided the multi-gigabyte [U5 cost](../u5/README.md#long-profile-cost). On 581 the first four- and eight-volume runs took 83.69 and 108.84 s. Their January 1, 1997 peaks were both 28.32 mm/h, the same as the one-volume peak to two decimals. These four selected hills cannot predict a watershed runtime.

## Storage and flood response

At the mean OFE grade, increasing soil resolution alone drained Blackwood 101 more rapidly. It reduced annual ET and left less water in the profile before the January 1997 flood. The original D6 rule for applying the integrated correction stayed fixed. Its three-column stencil becomes available inside this OFE at four and eight volumes.

| Volumes in Blackwood 101 | Annual ET, mm | Opening soil water, mm | January 1 surface export, mm | Hourly peak, mm/h |
| --- | ---: | ---: | ---: | ---: |
| 1 | 586.21 | 491.81 | 32.73 | 16.76 |
| 2 | 563.47 | 447.21 | 28.95 | 9.28 |
| 4 | 543.08 | 412.80 | 23.31 | 6.98 |
| 8 | 533.73 | 394.18 | 18.75 | 5.70 |
| Earlier [fine-grid study](../d6_speed/floods.csv), both grids changed | 513.84 | 385.35 | 13.24 | 2.47 |

The first split removed 44.60 mm from opening storage and cut the peak by 44.6%. It left most of the daily surface volume intact. In a separate test at two volumes, using the actual mean grade of each half gave 13.47 mm surface export and a 5.75 mm/h peak. The daily total approaches the older fine-grid result while the peak remains more than twice as high. At four and eight mapped grades, daily export moved to 6.13 and 13.56 mm. This sequence does not establish convergence.

On Cedar 381 the mean-grade series reduced July–September ET from 180.96 to 164.76 mm and annual groundwater delivery from 872.42 to 767.19 mm. Annual lateral export increased from 2,330.91 to 2,450.87 mm. Surface export remained zero. Those shifts matter for water supply even where the surface hydrograph gives no indication of change.

## Where the flatter terrain sits

Blackwood 561 descends at an average grade of 32.87%. Over the final eighth of its length the grade averages 9.32%. At the same liquid content the gradient term there gives only 29.7% of the mean-grade lateral rate. To isolate that effect we used the analytical cascade in both arms. Only the slope factor in lateral drainage varied. The surface routing calculation continued to use the source geometry.

| Eight soil volumes, Blackwood 561 | Annual surface, mm | Annual lateral, mm | Annual delivery, mm | January 1, 1997 surface, mm |
| --- | ---: | ---: | ---: | ---: |
| OFE mean throughout | 23.41 | 1,727.12 | 1,750.53 | 178.63 |
| Mapped grades in order | 138.62 | 1,610.05 | 1,748.67 | 272.14 |
| Exchange first and last grades | 65.14 | 1,684.10 | 1,749.24 | 216.25 |
| Reverse all grades | 33.44 | 1,715.78 | 1,749.23 | 178.57 |

[Input grades and projections](grades.csv) · [Annual, seasonal and event values](profiles.csv) · [Daily differences and full-period totals](differences.csv)

The mapped grades redirected 115.20 mm/year to the surface while total delivery fell only 1.86 mm/year. The two artificial reorderings keep the same set of lateral rate factors. They show that their position along the flow path matters. The effect is consistent with slower drainage near the toe receiving water from steeper ground. We did not measure local saturation or verify the subsurface gradient against bedrock. A correction using just the mean or distribution of grades would discard the observed ordering effect.

## Decision

Retain the source domains and compact records. Reject routine subdivision with the tested implementation. Preserve the mapped grades as evidence when interpreting erosion forcing and management comparisons, particularly on hills with a flatter toe. No new threshold, grid selector or calibration parameter follows from these tests.

The [archived source-grid comparison](../d6/annual.csv) puts these sensitivities in context. On Blackwood 561, replacing the inherited drainage calculation changed annual surface export by only −0.05 mm and ET by −28.07 mm. The mapped-grade experiment shifted surface export by +115.20 mm at eight volumes. These are separate experiments. They do not tell us whether the two drainage laws respond equally to slope order.

The [paired layer audit](../d6/closure.csv) already covers six source hills, including 581 and Cedar 381. The [trace selection](../d6/histories.py) omitted source-grid Blackwood 101 and 561. If additional attribution is needed, target those two gaps under both drainage calculations. Hold finer exchange clocks, adoption and production changes.
