# Uniform planes and the meaning of the runoff screen

27 December 2026 UTC · [D5 decision](README.md) · [Methods](methods.md) · [Reproduction](reproduction.csv)

The operator’s 12 tables agree exactly with the reconstructed annual differences, daily exports, hourly maxima, peak hours and contiguous runoff periods. The Cedar 1 m extract also matches byte for byte across all 45,288 hourly records. These are [synchronized synthetic planes](../d5_sync/README.md) with a common 0.5 m surface. The comparisons below subtract the finer run from the coarser run. Percentages use the finer reference. Neither grid provides field truth.

## Cedar has a smaller daily sensitivity at 1 m

[Event statistics](events.csv) · [Dated exceptions](tails.csv). Screen evaluation days from 1982 through 2002 by daily surface export on either grid. The same dates apply to the hourly peak. The 5% line describes the tail of the distribution. No pass criterion uses that percentage.

| Soil pair | Intervals/h | Days ≥10 mm | Median absolute runoff difference | Largest | Days above 5% | Median absolute peak difference | Largest | Days above 5% |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 and 1 m | 8 | 342 | 1.14% | 11.86% | 13 | 1.52% | 14.40% | 28 |
| 1 and 0.5 m | 8 | 341 | 0.77% | 4.89% | 0 | 0.92% | 7.91% | 7 |
| 1 and 0.5 m | 16 | 341 | 0.78% | 4.88% | 0 | 0.93% | 6.21% | 6 |
| 1 and 0.5 m | 32 | 341 | 0.78% | 4.87% | 0 | 0.92% | 6.20% | 6 |
| 1 and 0.5 m | 8 and 60 | 341 | 0.78% | 4.95% | 0 | 0.95% | 6.25% | 6 |
| 0.5 m both | 8 and 60 | 339 | 0.018% | 0.86% | 0 | 0.019% | 3.52% | 0 |

![Runoff and hourly peak sensitivity on the same 343 Cedar days](distribution.png)

Fixing the sample at the union across all three 8/h grids leaves the counts above 5% unchanged. The median absolute runoff difference falls from 1.14% to 0.79% and the peak difference from 1.54% to 0.94%. This improvement survives both the change of sample and clock refinement.

The tail depends on the question. For 1 m and 0.5 m at 8/h,

* Lowering the threshold to 5 mm selects 569 days. Five exceed 5% by volume and nine by peak. Raising it to 20 mm selects 142 days. None exceed 5% by volume and one does by peak.
* Grouping contiguous positive days gives 119 periods of at least 10 mm. Two exceed 5% by volume and five by peak. The largest relative volume difference starts April 27, 1986, with 9.551 versus 10.545 mm. Such a period can include several small days. It can also join storms.
* On November 11, 1995 the 2, 1 and 0.5 m exports are 22.210, 19.855 and 19.110 mm. Hourly peaks are 6.890, 6.023 and 5.767 mm/h. The last increment amounts to 3.90% and 4.43% respectively. The largest relative peak difference occurs May 11, 2000, with 2.524 versus 2.741 mm/h. The largest absolute peak difference occurs April 27, 1990, with 19.263 versus 19.607 mm/h.

Blackwood has only two days of at least 10 mm in 1982–2025 on either original grid pair. Both belong to the January 1997 flood. Its small sample cannot support a similar inference about event frequencies. The January 1 volume difference of +0.439 mm remains a [diagnostic failure](../d5_sync/README.md).

## Annual components move in opposite directions

[Partition statistics](partition.csv). Mean annual depths in mm/year. The reference uses 0.5 m, and the difference is 1 m minus 0.5 m, both at 8/h. The last column for each basin counts years when the coarser grid gives more.

| Component | Blackwood reference | Difference | Higher / 44 | Cedar reference | Difference | Higher / 21 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| ET | 514.832 | +0.241 | 43 | 685.765 | +0.150 | 18 |
| Surface runoff | 2.337 | −0.010 | 1 | 558.905 | −1.354 | 6 |
| Lateral drainage | 551.462 | −0.236 | 4 | 1715.724 | −0.332 | 9 |
| Groundwater delivery | 3.240 | +0.018 | 44 | 368.306 | +1.554 | 21 |
| Total delivery | 557.040 | −0.227 | 5 | 2642.935 | −0.132 | 11 |

The groundwater increment is positive in every year on both planes. Its range is +0.005 to +0.034 mm/year on Blackwood and +0.807 to +2.214 mm/year on Cedar. The direction persists against the 0.5 m, 60/h reference. The mean increment is about 0.56% of Blackwood groundwater delivery and 0.42% of Cedar’s at the matched clock. This is a directional difference between simulations. Years share antecedent storage and forcing within each history.

Cedar total delivery differs by about 0.005% in the mean. Surface and groundwater changes each exceed the 1 mm/year benchmark. A near-zero total alone would hide both shifts. Total delivery also varies by −2.149 to +2.299 mm in individual years. The [March 1997 example](winter.md) falls below the daily 10 mm cutoff, demonstrating a different limitation of the screen.
