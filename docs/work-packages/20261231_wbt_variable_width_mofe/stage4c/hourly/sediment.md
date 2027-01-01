# What controls sediment after the hourly correction?

1 January 2027 · Blackwood · Forest-RS `08d80fcc` · [Work package](../../package.md) · [Production adoption](adoption.md) · [Original timing change](../hourly.md)

The [follow-up on sediment mass and cost](transport.md) tests whether an analytical shortcut can avoid work while preserving internal redistribution.

**Keep hourly erosion while testing how the soil column makes pore space available.** With identical water, ten-minute erosion increased four-year sediment delivery by 24.4% on mapped 581 and decreased it by 10.0% on mapped 548. It reduced delivery by 15.3% during the short October storm on 350. The shorter interval resolves a strong cycle synchronized to the soil update on 581. We have no independent evidence that this within-hour cycle represents real flow.

The [matched event profiles](clocks.html) compare event, hourly and ten-minute erosion on identical water for four Blackwood days.

## The 581 summer response

The earlier [hourly correction](../hourly.md) reduced four-year delivery from 20,563.68 to 12,580.25 kg. The [adopted optimizations](adoption.md) changed that result by 0.0032 kg. In May–July alone, delivery fell from 11,884.42 to 3,714.98 kg while surface runoff changed from 1,765.45 to 1,763.24 mm. Gains in other months offset part of this loss. The older comparison changed both water and erosion. To separate them, replay the current water with shorter erosion intervals.

| May–July 1980–1983 on mapped 581 | Earlier model | Hourly | 30 min | 10 min |
| --- | ---: | ---: | ---: | ---: |
| Net gain across OFE 5, kg | 4,666.7 | 55.4 | 60.3 | 60.5 |
| Net gain across OFE 8, kg | 8,026.8 | 3,443.8 | 6,055.2 | 6,513.3 |
| Outlet export, kg | 11,884.4 | 3,715.0 | 6,342.8 | 6,813.1 |

[Net gain](adoption/elements.csv) is the change in transported mass from inlet to outlet. Multiply each element’s daily SedLeave in kg/m by its own width before differencing. The terminal load agrees with the daily recharge report. OFE 5 stays near the hourly result when the erosion interval shrinks. The last element, OFE 8, accounts for 3,069.48 kg of the 3,098.10 kg increase. Of the total increase, 695.03 kg came from 796 hours with no export on the hourly clock. The other 2,403.07 kg came from hours with positive delivery on both clocks.

### Why the first ten minutes differ

The [soil update](../../../../../src/continuous/driver.rs) computes remaining pore space in the top two layers after hourly drainage and redistribution. The [connected wave](../../../../../src/continuous/hourly/connected.rs) makes that depth available to every strip for the next hour. Infiltration can spend it immediately. The next soil update occurs an hour later.

On **30 June 1980 at 09:00**, the last element had 4.499 mm of room and 3.675 mm of mobile water. The first step used all that room. Local supply and clean inflow stayed constant. Direct inflow from upstream also changed within the hour. The [trace](adoption/trace.csv) gives mean rates over each ten-minute interval and the entering and closing water stocks.

| Start | Local L/s | Direct in L/s | Clean in L/s | Entry L/s | Direct out L/s | Mobile at close mm |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 09:00 | 0.997 | 4.545 | 0.252 | 13.496 | 0.007 | 1.105 |
| 09:10 | 0.997 | 6.130 | 0.252 | 0 | 3.225 | 2.490 |
| 09:50 | 0.997 | 8.884 | 0.252 | 0 | 9.876 | 3.819 |
| 10:00 | 1.055 | 4.934 | 0.265 | 13.496 | 0.290 | 1.308 |

Stored moving water supplied the difference between entry and current inflow. The largest absolute step balance error on this day was 2.2 × 10⁻¹⁷ m³/s. The hour starting at 09:00 delivered 0.896 kg with hourly erosion and 5.952 kg with ten-minute erosion.

Across the four May–July periods, [2,200 of 8,832 hours](adoption/phase.csv) opened with new soil room after the previous step ended with zero room and moving water. This grouping excludes midnight. Those hours account for **3,080.52 kg, or 99.4%**, of the increase. In 430 of them the first step used all the room. In the other 1,770 hours the first step left some room, and direct outflow summed to zero in the first ten minutes versus 7,125 m³ in the final ten minutes. This association identifies where to test the timing. It does not isolate local intake from changes in upstream direct flow.

## Storms and full periods

All 33 four-year runs passed the five water ledgers. The decoded ten-minute outlet water volumes and daily water and stock series matched exactly across erosion clocks. Five class loads were nonnegative and reconciled with daily sediment. The [period totals and classes](adoption/sediment.csv) cover 1980–1983 from initialization. The percentage uses hourly erosion as the denominator.

| Hill | G2 hourly kg | G2 30 min kg | G2 10 min kg | G2 change at 10 min | Rectangle change at 10 min |
| --- | ---: | ---: | ---: | ---: | ---: |
| 547 | 37,067 | 36,876 | 36,470 | −1.6% | −1.2% |
| 548 | 16,876 | 15,866 | 15,194 | −10.0% | −1.5% |
| 549 | 55,944 | 56,694 | 56,540 | +1.1% | −3.4% |
| 350 | 68,717 | 67,101 | 65,886 | −4.1% | −5.7% |
| 581 | 12,580 | 15,193 | 15,647 | +24.4% | −0.5% |

- **350 on 25 October 1982.** The [daily export](adoption/events.csv) was 7,019, 6,128 and 5,943 kg at 60, 30 and 10 minutes. The first hour accounts for 1,026 kg of the 1,076 kg decrease. Its ten-minute outlet rates ranged from 0.0031 to 0.6924 m³/s. Refining only the water clock to one minute in the earlier study gave 6,986 kg with hourly erosion, despite a larger hourly peak of 0.5021 versus 0.4486 m³/s.
- **548 on 12 November 1981.** The [largest daily change](adoption/daily.csv) was a drop from 723.23 to 414.71 kg. The [hour beginning at 01:00](adoption/hours.csv) alone dropped from 722.41 to 402.98 kg. Later hours partly offset it.
- **549 on 30 November 2012.** The 46-year production replay passed and matched the approved run, including 3,174.11 kg at the outlet that day. The earlier one-minute OFE 6 case at minute 115 requested 4.2082195345357154 × 10⁻⁵ in normalized load against 4.2082195343853555 × 10⁻⁵ available. The [class allocator](../../../../../third_party/openwepp/erosion/erosion_enrichment.rs) checks supply before redistributing classes. The old trajectory remains unresolved. These four-year refinements do not reach that event.

## How much time goes to sediment?

The [sample profile](adoption/profile.csv) attributes **39.33 of 164.07 mapped CPU seconds** and **19.46 of 91.42 rectangular seconds** to erosion and sediment over 1980–2025. The estimated difference is 19.87 s of the 72.65 s gap. Eliminating every mapped sediment calculation while keeping the rectangular cost fixed would still leave a ratio of 1.36. Sediment alone cannot meet the 1.10 target.

| Hill | G2 CPU s | G2 share | Rectangle CPU s | Rectangle share |
| --- | ---: | ---: | ---: | ---: |
| 547 | 8.30 | 25.0% | 6.04 | 25.2% |
| 548 | 6.40 | 22.6% | 2.53 | 21.7% |
| 549 | 9.87 | 29.2% | 4.41 | 18.4% |
| 350 | 9.17 | 21.5% | 4.02 | 22.6% |
| 581 | 5.60 | 21.5% | 2.45 | 17.5% |

Wave-1 continuity and station totals account for about 12.20 mapped seconds. Transport capacity accounts for another 8.52 s. These estimates include work within the sampled call stacks. Inlining limits separation of individual routines.

## Next test

The [pore-space study](pore.md) completed the OFE 8 replay and both storm comparisons. The historical 549 allocation remains open.

In scratch, hold the opening water and upstream arrivals fixed on OFE 8. Compare immediate access to renewed pore space with a rate derived from the previous completed drainage budget. Preserve pre-existing pore space, honor actual soil and water limits, and reconcile the hourly stock before propagating a change downstream. Compare the June trace, the 350 and 548 storms, annual runoff, deposition and class export. Keep the production hourly sediment clock during this test. Separately replay the old 549 deposition region and check its entrance mass and interrill supply against the routed terminal load before changing any allocation tolerance.

## Reproduction

Use `08d80fcc` for the adoption and the two erosion experiments. Use `9ee27ee9`, `d9a8422d` and its water refinement for the archived original, corrected and refined comparisons in the [hourly study](../hourly.md). In scratch, retain the accepted two-metre grid, hydraulic faces, hourly Gilley width updates, soil posts and forcing. Record rain, excess and direct water per hydraulic step. Group one or three consecutive steps per Wave-1 solve. Assign left-edge crossings to their supplying interval. Apportion clean hourly arrivals at a constant rate. Verify intake and outflow volumes against the accepted water. Both experimental schedules keep the existing hourly width state, so they measure sensitivity to changing the erosion integration interval alone. They are not independent observations.

For the trace, repeat the production run with an observer on the last element. All ten files matched. Direct outflow excludes local clean bypass and soil return. Check the remaining within-hour variation after subtracting direct flow from the pass against single-precision reporting. For CPU attribution sample one additional release replay per profile with Linux perf at 499 Hz, user CPU clock and DWARF stacks. Verify all files and model logs against the plain runs. Multiply each stack fraction by the corresponding plain CPU time from round 1 of the [adoption benchmark](adoption.md). Do not use instrumented elapsed times as baseline timings.

The local archive `/home/workdir/scratch/blackwood-adopt.XiTanjzV/adoption.tar.gz` contains the decks, baseline and approved binaries, scratch substitutions, analysis scripts and evidence. From a fresh extraction on the study host, run `bash reproduce.sh /home/workdir/wepp-forest-rs /home/workdir/scratch/blackwood-return.5fv2Wzaw`. The second argument supplies the archived four-year histories from the hourly study. Production has no experimental clock or trace option.
