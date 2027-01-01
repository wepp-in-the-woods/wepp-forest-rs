# Bounded infiltration and direct discharge on five Blackwood hills

1 January 2027 · Forest-RS · 1980–2025 · [Work package](../../package.md) · [Hourly release](five.md) · [Infiltration](intake.md) · [Discharge](discharge.md)

**Keep the lookup and bounded infiltration together for further testing.** They reduced G2 CPU by 58.7% and rectangular CPU by 47.2% against the corrected hourly release. No annual peak changed hour. No reported hour changed between zero and positive surface flow. The combined cost is still **1.805 times rectangular CPU**, above the 1.10 target. Keep the watershed on hold.

## Cost of complete histories

The [same-core comparison](lookup/paired.csv) uses cores 0–9 for each method, one process per core. Pairs give G2 / rectangle. The last three columns describe the combined candidate.

| Hill | Release CPU s | Bounded Newton CPU s | Lookup CPU s | CPU ratio | Wall s | Peak RSS MiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 547 | 101.38 / 66.85 | 49.18 / 35.94 | 37.01 / 27.01 | 1.37 | 37.03 / 27.01 | 95.85 / 75.61 |
| 548 | 89.56 / 20.14 | 36.82 / 13.51 | 30.61 / 12.53 | 2.44 | 30.69 / 12.54 | 87.25 / 68.69 |
| 549 | 110.45 / 55.38 | 48.41 / 30.88 | 36.95 / 25.91 | 1.43 | 36.97 / 25.92 | 99.99 / 79.55 |
| 350 | 83.83 / 26.05 | 63.62 / 21.16 | 46.41 / 19.05 | 2.44 | 46.43 / 19.05 | 94.27 / 74.29 |
| 581 | 48.79 / 19.75 | 34.55 / 15.66 | 28.27 / 14.83 | 1.91 | 28.27 / 14.90 | 85.14 / 68.38 |

Total CPU went from 434.01 / 188.17 s on release to 232.58 / 117.15 s with bounded infiltration and 179.25 / 99.33 s with both changes. With rectangular cost held fixed, G2 still needs to save 69.99 s to reach the aggregate target.

Across the two rounds that exchanged sockets, lookup alone reduced summed CPU by 23.2% on G2 and 15.7% on rectangles relative to bounded Newton. Across all three lookup rounds the paired total ranged from 1.786 to 1.815. Only 547 and 549 met the 1.50 per-hill target in every round. G2 350 and 548 together accounted for 45.44 of the 79.92 additional CPU seconds in the same-core comparison. See the [paired profile and Wave-1 tests](profile-pair.md) with both changes in place.

Median, 95th percentile and maximum lookup wall times on cores 0–9 were 36.97, 44.55 and 46.43 s for G2, and 19.05, 26.79 and 27.01 s for the rectangle. G2 missed the 30 s median target. Both geometries met the 90 s and 180 s targets for the other two measures. Maximum worker RSS across all lookup rounds was 100.37 MiB.

## Separating the two changes

Each of ten profiles started in 1980 from its own original initialization. The [release](five.md) uses bisection for ponded infiltration and Newton for discharge. The second executable (`base`) substitutes the [bounded increment](intake.md) for bisection. The third (`direct`) also substitutes the [universal lookup](discharge.md#what-the-alternatives-compute) for Newton. All profiles used the same table. Geometry, 2 m strip spacing limit, six hydraulic steps per soil hour and hourly erosion stayed fixed within each comparison.

The table gives the largest absolute change across both geometries and all five hills. The [per-profile comparison](lookup/comparison.csv) separates intake (`base` versus release), lookup (`direct` versus `base`) and combined (`direct` versus release). Annual water covers surface, lateral and basal export, their sum, evapotranspiration and year-end soil water. Class changes compare full-period delivery for each of five classes.

| Quantity | Intake alone | Lookup after intake | Combined |
| --- | ---: | ---: | ---: |
| Annual water, mm | 0.000248 | 0.000124 | 0.000287 |
| Daily surface runoff, mm | 0.000478 | 0.000124 | 0.000497 |
| Hourly discharge, L/s | 0.00717 | 0.00253 | 0.00791 |
| Annual peak magnitude, % | 0.002743 | 0.000640 | 0.003002 |
| Volume in 24 hours after annual peak, L | 11.17 | 9.03 | 11.78 |
| Sediment, % | 0.000142 | 0.000116 | 0.000187 |
| Individual sediment class, % | 0.000182 | 0.000140 | 0.000262 |

All three methods agreed on all **460 annual peak hours** and [30 storm peak hours](lookup/storms.csv). The largest combined annual water change was surface runoff on rectangular 581 in 2016, from 208.137354 to 208.137642 mm. The practical annual screen is 5 mm. The largest daily runoff change was on G2 548 on 5 December 2012, from 54.401365 to 54.401862 mm. The largest daily sediment change was on G2 350 on 16 October 2016, from 10,459.283 to 10,459.369 kg.

### Persistence and recession

All three runs identified the same 906,323 hours with positive reported outlet surface flow out of 4,032,480 profile-hours. The longest continuous stretch lasted 2,948 hours on G2 547. For each profile we also compared every positive hour with flow no higher than the preceding hour in the reference. The sum of absolute volume differences in these hours was at most 0.000166% of their reference volume for the combined change. May–June differences over all hours stayed below 0.000125% by the same measure.

The longest unbroken sequence of these falling or flat hours in the release lasted 98 hours on G2 549 from 22 January 1981 at 23:00. Its volume changed from 1,103.06369 to 1,103.06154 m³. These [duration checks](lookup/tails.csv) include ongoing forcing and soil return. The [isolated recession test](discharge/decay.csv) covers drainage without new inputs.

### Cases flagged in the earlier screen

- **350 short storm.** At 01:00 on 25 October 1982 the G2 [peak](lookup/october.csv) changed from 0.44864491 to 0.44864458 m³/s. The rectangle still peaked at midnight. Its 02:00 rate stayed near 0.0003515 m³/s. The [earlier one-minute refinement](../hourly.md#flood-timing-and-recession) gave 0.50210 m³/s at the G2 peak. The sensitivity to hydraulic step length remains.
- **581 wet profile.** During [1980–1983](lookup/wet.csv) G2 sediment changed from 12,580.254 to 12,580.251 kg. Rectangle surface runoff changed from 705.885125 to 705.885186 mm. The two optimizations preserve the earlier hourly model response. The large sediment change when the hourly schedule was introduced still needs a separate erosion assessment.
- **549 class allocation.** On [30 November 2012](lookup/allocation.csv), release and combined OFE 6 sediment leaving per unit width were 25.897337 and 25.897339 kg/m. Outlet delivery went from 3,174.113524 to 3,174.111856 kg. All five class loads were positive. The earlier deficit occurred within a one-minute Wave-1 transfer. The hourly replay cannot reproduce that particular request or establish its cause.

## Methods and evidence

Each round used two groups of ten single-worker processes on separate sockets of the same Xeon E5-2697 v2 host. Core assignments within a socket followed 547, 548, 549, 350, 581 with G2 first in each pair. The first two rounds exchanged the bounded Newton and lookup executables across sockets. In the third round the release used cores 0–9 and lookup used 12–21. All processes had a 180 s timeout. GNU time supplied elapsed time, user plus system CPU time and peak resident memory. [Individual measurements](lookup/timings.csv) include assigned cores and cumulative hill drift. [Round summaries](lookup/summary.csv) use linear interpolation for the 95th percentile. Five selected hills give a limited estimate of that percentile.

The release was the earlier binary built at `d2471194`. Both experimental binaries were the unchanged [548 study](discharge.md#verification-and-replay) builds from `8fdb895a` with scratch substitutions. The two revisions had identical model source. All 70 input files matched the [frozen inventory](../speed/decks.json). All 60 runs completed 16,802 days and passed the five balance checks. The largest absolute cumulative hill drift was 4.59 × 10⁻⁹ m³. The ten output files and log for each profile matched byte for byte across repeats of the same executable. The fresh release runs also matched the earlier five-hill benchmark and the two scratch binaries reproduced their earlier 548 outputs.

[Totals](lookup/totals.csv), [annual differences](lookup/annual.csv), [daily and hourly differences](lookup/daily.csv), [OFE checks](lookup/ofe.csv) and [annual peaks](lookup/peaks.csv) give paired values and dates. Independent pass decoding checked finite nonnegative interval water and classes, interval sums against daily surface volume and class totals, bottom drainage and total sediment against recharge records. Tolerances were 10⁻⁹ relative and 10⁻⁸ absolute in m³ or kg.

The archive `/home/workdir/scratch/blackwood-five-lookup.041pj3FR/five-lookup.tar.gz` holds decks, hashes, source substitutions, analysis, logs and measurements. From a fresh extraction on the study host run `bash reproduce.sh /home/workdir/wepp-forest-rs` with the project Python environment and cached Cargo dependencies.
