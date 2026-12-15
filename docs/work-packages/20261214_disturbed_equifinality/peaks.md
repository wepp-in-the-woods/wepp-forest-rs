# Are the smaller Disturbed hillslope peaks reasonable?

[Storm intensity, previous and current peaks, and the code review](timing.md)

**The reduction is plausible. The size of the reduction remains uncertain.**
The largest changes occur when a small burst of storm runoff accompanies
a much larger volume returning from the soil. Separating those sources
avoids assigning all the water to the short burst. The current hourly
balance also spreads infiltration across an entire day. That suppresses
the return peak even when most of the water arrived in a few hours.

![Peak exceedance curves, source-specific medians and upper tails, annual maxima and 100-year maxima. The upper tail contracts most strongly for mixed-source days.](peak_distribution.png)

## Where the distribution moves

The [Disturbed experiment](package.md) used 60 distinct combinations of
soil and management on the same 87.9 m grade profile. All peaks are
hillslope rates in mm/h. These are matched synthetic days, with the same
weather repeated across cases. Counts measure model behavior and have
no interpretation as independent observations or flood frequencies.

| Sample | Count | Median, 260430 → Rust | 99th percentile, 260430 → Rust |
| --- | ---: | ---: | ---: |
| Positive in both | 121,730 | 0.87 → 0.95 | 46.74 → 20.53 |
| Storm runoff only | 10,372 | 4.06 → 3.96 | 52.92 → 52.68 |
| Soil return only | 108,484 | 0.78 → 0.84 | 6.44 → 4.72 |
| Both sources | 2,874 | 39.88 → 7.48 | 205.05 → 48.47 |
| Annual maximum, all dates | 6,000 | 5.62 → 4.39 | 169.86 → 67.55 |
| 100-year maximum, all dates | 60 | 184.30 → 48.53 | 512.37 → 124.34 |

Source groups use current Rust component depths. Storm runoff includes
rain or melt that runs off directly. Soil return is water overflowing the
soil column. Of the 1,218 paired days in the upper 1% of April peaks,
1,022 have both sources and the median soil-return fraction across all
1,218 is 97.4%. Using each model's own positive days gives a similar
shift at the 99th percentile, 45.71 → 19.94 mm/h. See the
[percentiles](percentiles.csv) and [annual maxima](annual.csv).

![Paired peaks by current runoff source. Storm-only points cluster near equality. Mixed-source points mostly fall well below it.](paired_peaks.png)

## A storm with almost identical runoff depths

On [Hill 42, 12 April 2065](days42.csv), the climate supplies 116.7 mm
in 12.76 hours with peak intensity 25.61 mm/h. Both models export
110.762 mm. Rust begins with 456.85 mm of soil water. Only 0.402 mm
runs off directly and 110.360 mm returns from the soil. The direct peak
is 0.346 mm/h. The largest hourly return is 5.091 mm/h.

The 260430 peak of 168.552 mm/h implies 0.657 hours at that rate for
the entire daily volume. The current 5.437 mm/h implies 20.37 hours.
These are equivalent durations. Neither is a measured hydrograph.
The older peak is 6.6 times the peak rain rate. A release from stored
water could exceed incoming rain, but the simulated hourly returns
provide no evidence of a burst that large. A subhourly peak cannot be
ruled out from hourly amounts alone.

![Hourly input and return on Hill 42. Constraining input to the storm raises peak soil return from 5.09 to 19.04 mm/h.](hourly_return.png)

## Independent check of the 24-hour assumption

Forest WATBAL_HOURLY divides daily FIN by 24. Rust does the same in
`src/continuous/mod.rs`. MIXPEAK adds the maximum hourly return rate
to the storm peak on this mixed day. That sum assumes simultaneous
maxima. A combined peak can be lower if the components peak separately.

The [scratch observer](timing.patch) cloned the entering profile for
each day. It replayed three schedules through the same percolation,
end-of-day evapotranspiration and drainage routines. Uniform input
reproduced all 24 production returns exactly. The other schedules weight
the same daily FIN by hourly increments in cumulative infiltration, or by
the supplied storm shape when GRNA has no interval series. We normalize
to FIN because the storm calculation also accounts for recession.
The early storm begins at midnight. The late storm starts at the latest
whole hour that fits its duration. The climate supplies no storm clock
time. Each alternate state is discarded after one day.

[Hill 42](hourly42.csv) supplies 114.285 mm to the soil in each schedule.
Early and late peak returns are both 19.04 mm/h. The respective daily
returns are 111.47 and 110.37 mm, against 110.36 mm under uniform input.
The 19.04 value is an hourly **return component**, before any hillslope
routing of the resulting hydrograph.

![Distributions of maximum hourly soil return for early, late and uniformly spread inputs. The two storm schedules produce substantially higher rates.](timing_distribution.png)

The [timing sample](timing.csv) contains 37,668 matched days with
positive return on the hourly MIXPEAK path, positive FIN, an available
storm profile, duration within a day and no melt flag. On 25,562 days
the early peak more than doubles. The late count is 24,164. Among 2,657
mixed days, median peak return rises from 2.21 to 11.74 or 11.55 mm/h.
Timing also changes total return by +8.2% or +3.3% across the sample.
These sums give equal weight to each slope-day. They do not predict
the long-term effect of carrying alternate states forward.

**Next test.** Carry actual infiltration timing through complete histories,
check water and sediment closure and compare routed peaks with measured
subdaily events before retuning erodibility. The [Blackwood gauge](../20261214_blackwood_floods/package.md)
constrains the routed watershed and cannot identify a hillslope peak.
Leave both implementations and the lookup unchanged pending that test.
