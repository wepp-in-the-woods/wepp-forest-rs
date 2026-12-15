# Does Yalin capacity limit Blackwood sediment export?

[Direct capacity measurements in the solver and event flow distributions](flow/README.md) confirm that the channel transport limit did not explain the Blackwood misses.

## Physical basis

[Yalin (1963)](https://ascelibrary.org/doi/10.1061/JYCEAJ.0000874) modeled near-bed grain motion under steady, uniform turbulent flow over loose material of uniform grain size and shape. He used the Shields threshold for initial motion and reported agreement for 0.3–28.6 mm grains. [Nordin and Beverage (1964)](https://ascelibrary.org/doi/10.1061/JYCEAJ.0000996) traced most of the empirical calibration to [Gilbert's 1914 experiments](https://www.usgs.gov/publications/transportation-debris-running-water) and questioned the absence of a separate validation dataset in the original study. They subsequently checked field observations. In [his response](https://ascelibrary.org/doi/10.1061/JYCEAJ.0001052), Yalin stressed the assumption that the moving sediment stays close to the bed. Predicting the suspended fraction of a mixed load requires additional information.

WEPP extends this approach to mixtures. [USDA chapter 13, §13.5.6](https://www.ars.usda.gov/ARSUserFiles/50201000/WEPP/chap13.pdf#page=14) describes class capacities, iterative adjustment of detachment and deposition. [Chapter 11](https://www.ars.usda.gov/ARSUserFiles/50201000/WEPP/chap11.pdf#page=3) describes separate hillslope adaptations. In steep shallow-flow flume tests, [Zhang, Liu and Zhang (2008)](https://doi.org/10.13031/2013.25325) found the Yalin estimate 109% high and the WEPP hillslope approximation 65% low. These are specific flume results. Neither error is a correction factor for Blackwood channels.

## Application to Blackwood

In [the channel calculation](../../../src/channel_capacity.rs), each class gets its own critical Shields parameter from the particle Reynolds number. For excess dimensionless shear δ above that threshold and σ proportional to δ, the dimensionless transport term is 0.635 δ [1 − ln(1 + σ)/σ]. WEPP then distributes capacity among classes using the available load. The Blackwood channel records all specify 7% clay. The [texture routine](../../../third_party/openwepp/erosion/erosion_operands.rs) gives representative diameters of 0.002, 0.010, 0.030, 0.300 and 0.200 mm. Four are below the original study's reported size range. These represent eroded soil and aggregates. They are not measurements of bed pavement or a gravel size distribution.

The separate [bed erosion calculation](../../../src/channel.rs) uses K and the 19 Pa channel threshold. Daily routing uses peak discharge for the sediment hydraulics and volume divided by peak for effective duration. The daily exposure time for detachment above threshold is twice that duration times (1 − critical shear / applied shear). Increasing peak at fixed volume can both increase stress and reduce exposure time. An outlet mass alone cannot distinguish those effects.

## Matched dates

The four observed [Tahoe overlap events](tahoe.csv) are numbered 33–36. The last row is an unmatched modeled window. Percentages are modeled quantities divided by measurements. The last column compares integrated modeled sediment per cubic metre to gauge suspended sediment per cubic metre. It does not measure suspended concentration bias directly.

| Window | Hillslope input (t) | Channel detachment (t) | Outlet mass | Water volume | Mass per water volume |
| --- | ---: | ---: | ---: | ---: | ---: |
| 3–6 March 1991 | 65.55 | 11.21 | 74% | 38% | 1.95× |
| 6–8 May 1991 | 0 | 9.22 | 46% | 35% | 1.31× |
| 22–26 May 1991 | 3.90 | 21.11 | 45% | 35% | 1.29× |
| 16–18 April 1992 | 0.04 | 14.95 | 49% | 39% | 1.25× |
| 27 May–17 June 1991 | 36.12 | 285.59 | 565% | 104% | 5.45× |

The smaller observed windows are deficient in water, with higher modeled sediment per unit water. The following melt period has almost the measured volume but substantially more sediment. The highest daily mean discharge in that period occurred on 11 June in the model and 3 June at the gauge. Measured daily means cannot validate simulated instantaneous peaks. These four windows omit the two very large 1986 floods, which also have severe mass deficits per unit water.

## Capacity sensitivity

[Replay](capacity.sh) the 1980–1992 Blackwood forest assignment with the existing calibration, daily sediment and α = 0. Pass the completed scratch directory from [run.sh](run.sh) as the only argument. [Scoring](capacity.py) reads the same histories and fixed dates as the armoring study. Only the channel Yalin coefficient changes, by factors of 0.1, 0.5, 1, 2 and 10 around 0.635. These are sensitivity bounds. The experiment does not alter the shape of the Shields relation, channel detachment parameters, hillslope transport, timing or water delivery.

Apply the factor before class redistribution. A preliminary scratch test scaled the final vector after redistribution, which can cut an allocation already matched to the supplied class load and trigger a different routing branch. That test produced large increases in calculated detachment at reduced nominal capacity. It does not isolate the Yalin coefficient and is excluded from the results. The standard run has no such postprocessing.

The distinction between potential entrainment and net erosion matters. The daily model computes potential incision from excess shear above the channel threshold and erodibility. At the inlet the least remaining fractional capacity among the five classes can reduce the detachment rate. Farther downstream it tries potential detachment and iterates when the class loads exceed capacity. Deposition is also handled. This lets Yalin constrain net exchange. High capacity alone cannot supply sediment to a reach with no incoming load and no erodible source.

## Result

**Capacity had little leverage on outlet loads.** All five runs gave 8 of 17 observed events within ±50% and eight unmatched simulated events on later dates. The full range of the 13-year cumulative exports was 0.56% of the reference. The largest individual daily reduction was 2.88 t on 3 March 1991 when the coefficient was divided by ten. The water files matched byte for byte in every run. The unscaled control also reproduced the production outlet file byte for byte. Maximum absolute daily network imbalance was below 0.093 kg. [Results in kg and m³](capacity.csv) include full histories, window totals and largest daily differences.

| Channel coefficient factor | 1980–92 export (t) | 17 later observed windows (t) | Later dates outside windows (t) | 27 May–17 June 1991 (t) |
| --- | ---: | ---: | ---: | ---: |
| 0.1 | 18,502 | 1,362 | 5,224 | 319.5 |
| 0.5 | 18,580 | 1,370 | 5,247 | 321.4 |
| 1 | 18,593 | 1,371 | 5,250 | 321.7 |
| 2 | 18,600 | 1,371 | 5,252 | 321.8 |
| 10 | 18,606 | 1,372 | 5,254 | 322.0 |
| Measured suspended load | — | 6,655 | 831 | 57.0 |

Next, separate the effect of hydrograph shape from cumulative exposure. Compare the calibrated hydrograph with a flattened within-day profile at identical daily water volume and sediment input, preserving combined outlet discharge. Track gross channel detachment and remaining erodible material during spring melt. A capacity multiplier offers little scope to fix this mismatch.
