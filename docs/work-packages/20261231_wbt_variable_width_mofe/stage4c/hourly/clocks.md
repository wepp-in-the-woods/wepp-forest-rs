# Event, hourly and ten-minute erosion on identical Blackwood water

1 January 2027 · Forest-RS `6c29f5d4` · [Interactive profiles](clocks.html) · [Work package](../../package.md) · [Earlier water experiments](length.html)

**Keep hourly erosion as the production baseline.** The event calculation costs less, but its single hydraulic condition misses deposition on all three mapped storms. Refining erosion to ten minutes changes both the amount deposited and the location. The four days show sensitivity, with no field observations to establish which resolution predicts erosion best.

## What changes with the sediment clock?

The table gives delivery in kg from mapped hillslopes. Each row uses the same accepted water and initial sediment state. The two event columns use the same erosion calculation with different estimates of the peak used to derive duration.

| Hill and day | Event with ten-minute peak | Event with hourly peak | Hourly erosion | Ten-minute erosion |
| --- | ---: | ---: | ---: | ---: |
| 350 · 13 Oct 2009 | 4,628.71 | 5,312.65 | 5,010.95 | 3,864.61 |
| 548 · 12 Nov 1981 | 1,248.59 | 1,022.53 | 723.23 | 414.71 |
| 350 · 25 Oct 1982 | 6,625.34 | 7,167.32 | 7,019.17 | 5,943.02 |
| 581 · 30 Jun 1980 | 320.46 | 151.96 | 38.25 | 96.15 |

The event calculation with a ten-minute peak delivers 31.49 kg more than hourly erosion in aggregate, a difference of 0.25%. The sum of absolute differences is 1,583.64 kg. Changing to the hourly peak reverses the sign of the event versus hourly difference on both 350 storms. These four selected days cannot estimate an annual bias.

On **548**, hourly erosion deposits 323.07 kg on OFE 7. Ten-minute erosion deposits 674.24 kg across OFEs 5–8. Detachment increases by 42.65 kg and delivery drops by 308.52 kg. On **350 in 2009**, ten-minute erosion adds 914.26 kg of deposition and reduces detachment by 232.08 kg. Those two changes explain the 1,146.34 kg drop in delivery. Both use production water. The [earlier zero-delivery result](transfer.md) required changing the soil exchange schedule.

On **581**, both timed runs detach all their sediment on OFE 8. None settles. The event calculation with the ten-minute peak puts 10.2 kg of detachment on OFE 5 and 310.3 kg on OFE 8. A simple switch to one representative flow for a long melt day could change delivery severalfold.

[Daily totals and five classes](clocks/comparison.csv) · [Element balances and durations](clocks/elements.csv) · [Accepted ten-minute water](clocks/water.csv) · [Elapsed times](clocks/timing.csv)

## What the event comparison represents

The [pinned Forest source](https://github.com/wepp-in-the-woods/wepp-forest/blob/b96bfced25b7388e930100693f5549df93375a99/src/irs.for#L699-L800) computes an effective duration from the runoff and peak on the controlling plane, caps it at one day and shares it across the connected runoff group. It rescales peak rates for noncontoured slopes. [XINFLO](https://github.com/wepp-in-the-woods/wepp-forest/blob/b96bfced25b7388e930100693f5549df93375a99/src/xinflo.for) carries the upstream flow into the next spatial calculation. [ROUTE](https://github.com/wepp-in-the-woods/wepp-forest/blob/b96bfced25b7388e930100693f5549df93375a99/src/route.for) resolves the spatial load. An event calculation still has a detailed spatial profile.

Running native Forest hydrology would change the water being compared. Instead, the study calls the [Rust port of event erosion](../../../../../src/continuous/erosion.rs) on the original distributed solver's accepted volumes. This is a reconstruction of event erosion under imposed water. It does not recreate the Fortran equivalent-plane peak solve. The following choices make the comparison reproducible.

- Use direct mineral outflow at each toe. Exclude the local clean bypass and completed return there. Include clean water in the receiving element's accepted runon when it arrives. Convert total mass and water to per-width inputs using the receiving width. Use the local plane length and the day's accepted rainfall and excess rows.
- End a connected group at the last OFE with direct outflow before a dry toe or the outlet. Divide that OFE's daily direct volume by its largest ten-minute mean discharge. Apply the Forest small-peak rule and one-day cap. Assign the same duration to a dry receiving toe. For isolated clean inflow with no outflow or upstream direct donor, use the inlet volume and peak. The separate hourly-peak control changes the averaging interval to one hour. The 24-hour control spreads volume over the day.
- The hourly and ten-minute schedules use the [timed route](../../../../../src/continuous/erosion/timed.rs). The latter reuses the [earlier clock experiment](sediment.md) with actual surface steps, hourly width updates and clean supply spread over its receiving hour. Direct transfers stay in their accepted ten-minute intervals. Event erosion starts at the day's opening width and evaluates width under the representative flow. The comparison includes those differences in how the clocks use hydraulic inputs.
- All runs use the mapped and rectangular decks from the [profile study](length.md). They start in January 1980. The three early histories end in December 1983 and the 2009 histories in December 2025. Each geometry has its own water history. Copy the opening sediment state before timed replays, restore the event input fields after each call and advance history with production alone.

## Checks and cost

All 80 production output files matched the earlier histories byte for byte. Each hourly profile matched its independent station trace. The absolute daily residual of detachment less deposition and delivery stayed below 5 × 10⁻¹² kg. The checks covered both signs at the 100 native intervals per OFE, each element's input and output, five-class exit fractions and water ledgers. Replacing the event continuity kernel with the distributed kernel left every recorded profile, boundary class fraction and water record identical. The difference here comes from the hydraulic conditions supplied to the spatial calculation.

| Four mapped days combined | Detachment, kg | Deposition, kg | Outlet, kg | Wave-1 solves | Sediment time, ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| Event, ten-minute peak | 12,823.09 | 0 | 12,823.09 | 38 | 1.27 |
| Hourly | 13,520.98 | 729.38 | 12,791.60 | 158 | 7.06 |
| Ten minutes | 13,149.61 | 2,831.12 | 10,318.49 | 763 | 31.31 |

The last column sums per-day median elapsed times from 15 rotated repetitions after one trace pass in a single-thread release build. Independent histories ran concurrently on pinned CPUs 8–15. Timing covers sediment routing with the water summaries available. It excludes copying the entering state, hydrology and files. Event routing does less time and source bookkeeping. These are diagnostic costs. They cannot predict an end-to-end speedup.

The study-host archive `/home/workdir/scratch/blackwood-clocks.g66AVe58/clocks.tar.gz` includes the inputs, patches, controls, original output hashes, analysis and report generator. From a fresh extraction use `bash reproduce.sh /home/workdir/wepp-forest-rs` with the project Python environment, cached Cargo dependencies and CPUs 8–15. It compares physical outputs separately from machine-dependent timings.

**Next test.** Keep hourly erosion while testing first-arrival water refinement on both geometries. Evaluate recession aggregation separately on fixed water. In addition to outlet delivery, check the sum of absolute profile differences and each class before considering any speed saving. The existing annual studies remain the basis for judging long-term effects.
