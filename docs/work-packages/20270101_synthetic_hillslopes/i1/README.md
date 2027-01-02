# How width and gradient change runoff and sediment delivery

**1 January 2027** · [Read the report](../geometry.html) · [Study](../package.md) · [Reader checks](review.md) · [Frozen inputs](../i0/manifest.json)

The narrowing hillside delivered 971.44 kg more sediment than the rectangle after one hour of rain on dry ground. The last 50 m contributed only 17.52 kg of that difference. Repeat the comparison at matched calculation intervals and the same contrast holds to the nearest kilogram.

## Follow the comparison

Use the uniform 30% gradient, severe burn and 60 mm storm from 06:00 to 07:00 on 7 January 1980. Compare six connected 50 m sections. The rectangle stays 100 m wide. The alternative narrows from 150 m to 50 m in 20 m steps. Both cover 30,000 m², drop 90 m and use the same 600 mm sandy loam. The [input notes](../i0/README.md) describe the mineral material, coarse fragments, initial wetness and restrictive contact. The dry lead-in specifies rain history. The soil starts with water in it.

In the [hourly file](hourly.csv), filter the production schedule to `straight-equal-BBB-C2` and `straight-inward-BBB-C2`. Each hour starts at the given time. Sum ground input and infiltration over the six sections, then take the direct and return volumes only at the outlet. Adding the flow at every section end would count upstream water repeatedly.

| 7 January | Rectangle | Narrowing |
| --- | ---: | ---: |
| Rain reaching ground, 06–07 (m³) | 1,793.46 | 1,793.46 |
| Infiltration, 06–07 (m³) | 1,058.45 | 1,058.45 |
| Infiltration, 07–08 (m³) | 187.21 | 183.64 |
| Discharge at outlet, 06–07 (L/s) | 138.397 | 133.324 |
| Discharge per meter, 06–07 (L/s per m) | 1.384 | 2.666 |
| Load at 250 m, 06–07 (kg) | 4,825.99 | 5,743.11 |
| Gain on last 50 m, 06–07 (kg) | 1,657.78 | 1,473.26 |
| Load at 250 m, 07–08 (kg) | 0.00 | 36.80 |
| Gain on last 50 m, 07–08 (kg) | 1.86 | 203.89 |
| Delivery through 13 January (kg) | 6,485.62 | 7,457.07 |

Neither case had soil return, downstream sediment loss or remaining surface or transit stock at week end. Subtract unrounded totals when comparing. The extra 953.92 kg crossing 250 m and the 17.52 kg net difference on the last section together account for the outlet change. The last section added less mass on the narrow slope during the rain and more afterward. The area of that section halves. Dividing each gain by 50 m and then its width distinguishes the mass per unit length from the mass per unit area.

## Which comparisons isolate geometry?

[All 288 results](totals.csv) cover 9 six-section shapes and 3 single rectangles, 2 covers and [6 histories](../design.md#i0-construct-the-hillsides-and-weather), each on two schedules. Every run starts on 1 January and runs through 31 December 1980. Sum 7–13 January inclusive. This includes releases from earlier wetting. Use the no-new-rain history to check those. Changing from intact forest to a severe burn also changes the surface and erosion parameters. These synthetic simulations give no field error estimate.

| Timing | Surface movement | Exchanges with soil | Erosion |
| --- | --- | --- | --- |
| Production, rectangle with six sections | 10 min | Hourly | Hourly |
| Production, changing widths | 10 min | 10 min around rising input or outflow and for an additional hour, hourly otherwise | Hourly |
| Production, single section | Adaptive | Hourly | 1, 5 or 60 min |
| Common diagnostic schedule, all shapes | 10 min | 10 min | Hourly |

The common schedule uses two five-minute internal soil steps per exchange. The usual hourly exchange uses eight internal steps. The narrowing worked case used six exchanges per hour from 06:00 through 08:59. The rectangle used one. The [pilot](../i0/parity.csv) checked the two ways to specify constant width before we kept one rectangle.

- Across 108 six-section pairs the largest absolute change in weekly delivery from matching clocks occurred on the flattening rectangle after wetting and the six-hour storm, 3,175.63 to 3,166.79 kg. The largest change in water occurred on that burned rectangle under the wet 12-hour storm, 15.37 to 11.75 m³. Similar sediment totals can coexist with sensitivity in small water volumes.
- Across 36 single sections the wet one-hour storm on the uniform burn changed the most. Water fell from 622.12 to 561.56 m³ and delivery from 6,444.27 to 5,522.03 kg. Compare one and six sections under the common schedule. Even then, consolidating sections changes the soil columns, the erosion calculation length and the number of boundary transfers together.

## Read the evidence

- [Profiles](../i0/profiles.csv) and [weather and case identifiers](../i0/README.md) give the input definitions. In the six-section names, FFF denotes intact forest throughout and BBB the burn throughout. Single sections use F or B. C1 and C2 apply the 12-hour and one-hour storms after dry weather. C3 and C4 repeat them after wetting. C5 omits the final rain and C6 supplies 100 mm over six hours after wetting.
- [Daily budgets](daily.csv) give each section's surface, transfer and soil stocks and fluxes in cubic meters. The signed net evapotranspiration term includes carry and subtracts plant and residue interception because the surface budget starts with net rain. A negative term does not describe negative storage. The [pilot opening states](../i0/opening.csv) apply to production.
- [Hourly records](hourly.csv) cover the six-section cases with ground input, infiltration, runoff, return, incoming surface water or sediment activity. Omitted hours have zero for these fluxes. A blank hydraulic value means no calculation, including dry hours and early exits with no transport. For an internal boundary take the next section’s incoming volume. It receives direct flow in the same hour and local soil return over the next hour. At the foot of the hill add direct and return in the current hour. Divide m³ by 3.6 to get L/s. Peak means the highest hourly mean. Hour zero starts at midnight on 7 January.
- [Half-meter records](stations.csv) include both ends of each full spatial solve. The two records on either side of a width change belong to separate sections. The diagnostic rescales the model’s load and carrying capacity by the same transport, width and duration factors to give kg across the whole section during that hour. Each 50 m section has 100 intervals. Summing positive and negative load changes separately measures net detachment and deposition at that resolution. The [weekly totals](totals.csv) show zero deposition for every case here. The study cannot resolve opposing processes inside an interval.
- The [observer](trace.py) records the rill water depth that the erosion calculation used at the local end gradient. The [audit](analyze.py) checks shear from water’s specific weight, the sine of the angle, hydraulic radius and the ratio of soil to total friction. The critical stress uses the model’s daily adjustment. The worked case takes 2 Pa times 2. Depth describes water in a rill. We did not simulate a change in incision depth.

## Checks and reproduction

Use the [project Python environment](../../../python.md) with NumPy and PyArrow, a populated Cargo cache and GNU time. From the repository root run this manual replay with a fresh destination.

```sh
study=docs/work-packages/20270101_synthetic_hillslopes/i1
bash "$study/replay.sh" "$(mktemp -d)/i1"
```

The [replay](replay.sh) extracts Forest-RS `1872d0741c40138299178bd1e1627f0c7bbb04ce`. It applies the [pilot observer](../i0/observe.py) (SHA-256 prefix `dfe642a9e5ca`) and the [I1 diagnostic](trace.py) (`bed34d37691a`) in scratch. The trace mode adds records. The fixed mode adds connected routing for a single section and forces all six exchanges each hour. A first trial requested a rolling five-minute peak from a ten-minute single-section history. The model rejected that request. The fixed build turns off that reporting-only field for all cases. Neither the shipped model nor its run files change.

The [runner](run.py) verifies each profile and weather hash before launch. The production trace reproduced all 1,440 ordinary output files byte for byte against the [pilot hashes](../i0/hashes.csv). Each run retains its log, including the hourly water and daily stock records through 14 January. The [renderer](render.py) embeds all plot and explorer data. The replay compares the five scientific CSV files and HTML byte for byte. Elapsed times vary.

The [balance checks](balances.csv) cover five water ledgers over 366 days and nonnegative outlet sediment classes against total delivery every day. For 1–14 January the audit compares incoming surface water, all five particle classes across internal links, station gains and losses and daily outlet records. It checks the model’s reported water bounds and uses 10⁻⁸ absolute and 10⁻⁹ relative tolerances for mass and transfer comparisons, allowing 10⁻⁷ m³ absolute and 10⁻⁶ relative for reported water volumes. The maximum absolute water ledger residual reached 3.75 × 10⁻¹² m³. The largest link residual reached 1.14 × 10⁻¹³ m³ for water and zero for sediment classes. Maximum daily sediment imbalance reached 4.55 × 10⁻¹² kg.

[Per-run resources](timing.csv) include instrumentation. We ran eight processes at a time on two Xeon E5-2697 v2 processors with one worker per process. The production traces summed to 27.55 s elapsed and 26.60 s CPU with maximum resident memory 17,772 KiB per process. The common runs summed to 34.26 s and 33.20 s with maximum 17,804 KiB. Sums of individual elapsed times exceed concurrent batch duration. The traces and different peak reporting make these costs unsuitable as a production speed comparison.
