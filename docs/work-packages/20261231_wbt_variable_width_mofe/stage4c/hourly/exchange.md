# When the soil and surface exchange water

1 January 2027 · Blackwood · Forest-RS `6c29f5d4` and scratch builds · [Work package](../../package.md) · [Earlier pore-space test](pore.md)

**Keep hourly erosion and reporting. Investigate a cheaper way to couple the water updates.** The hour at which the soil accepts water matters to both the flood peak and where sediment deposits. Spreading last hour's newly available space over this hour removes the visible drop on 581, but moves the 350 and 548 storm results farther from the coupled calculation. Direct coupling every ten minutes costs about 70% more CPU on this panel. Neither change is ready for production.

## Three events with matched opening stocks

All runs start in January 1980. For these comparisons only the indicated day changes. The first two columns of results use the current ten-minute surface step and hourly soil exchange. The third exchanges water every ten minutes and integrates D6 twice per exchange. The last uses a shared 30-second interval as a numerical reference. The observations here are model outputs. We have no field measurements that establish the correct partition.

| Mapped hillslope and result | Current | Spread over next hour | Coupled 10 min | Coupled 30 s |
| --- | ---: | ---: | ---: | ---: |
| 581 · 30 Jun 1980 · runoff, mm | 20.58 | 20.69 | 20.01 | 19.88 |
| 581 · delivered sediment, kg | 38.25 | 37.57 | 37.78 | 38.05 |
| 548 · 12 Nov 1981 · runoff, mm | 67.54 | 67.90 | 66.59 | 66.37 |
| 548 · delivered sediment, kg | 723.23 | 862.42 | 384.50 | 384.26 |
| 350 · 25 Oct 1982 · runoff, mm | 50.26 | 53.45 | 38.39 | 38.31 |
| 350 · peak hourly discharge, m³/s | 0.449 | 0.470 | 0.306 | 0.319 |
| 350 · delivered sediment, kg | 7,019.17 | 7,259.96 | 6,861.32 | 6,825.39 |

![On 581 the recurring drop almost disappears. The coupled calculation reduces the 350 peak and shifts most of the 548 sediment delivery from 01:00 to 02:00.](exchange/comparison.png)

**581.** In the first and last ten minutes of the 09:00 hour, direct outflow on overland flow element (OFE) 8 averaged 0.007 and 9.876 L/s under hourly exchange. With ten-minute exchange it averaged 5.971 and 6.401 L/s. The 30-second reference gave 5.925 and 6.393 L/s. Across the day, the sum of absolute first-to-last differences in ten-minute volume fell from 114.10 to 7.02 m³ in the reference. A perfectly flat trace is unnecessary.

**548.** At 01:00 the final OFE received 333.84 m³ in the current run and 72.13 m³ in the reference. At 02:00 it received 316.68 and 412.63 m³ respectively. Sediment delivery in those hours changed from 722.41 and 0 kg to 0 and 376.65 kg. Daily detachment fell by 107.29 kg and deposition rose by 231.68 kg. The reference deposited 124.67 kg on OFE 6 and 430.08 kg on OFE 7. Class 5 delivery fell from 346.29 to 183.78 kg. The peak remained at 02:00.

**350.** In the reference, OFE 11 received 106.89 m³ less runon and admitted 482.34 m³ more water into soil. The mapped peak stayed at 01:00. On the rectangle the reference peak moved from 00:00 to 01:00 and fell from 0.351 to 0.177 m³/s. Ten-minute coupling still peaked at 00:00 at 0.204 m³/s, 15.4% above the reference peak.

[Daily water and all five classes](exchange/events.csv) · [Hourly outlet and final OFE](exchange/hours.csv) · [OFE transfers and sediment](exchange/elements.csv) · [581 ten-minute means](exchange/trace.csv)

## Which clock matters?

The [surface](../../../../../src/continuous/hourly/connected.rs) normally accepts water against a fixed hourly budget. [D6](../../../../../src/continuous/d6.rs) already uses eight internal intervals. It receives one total from each OFE and distributes that input uniformly through the hour. Increasing only the internal count from eight to 60 changed mapped 548 delivery by 0.24 kg. Refining only the surface to one minute gave 820.06 kg. Neither resolves the delay in exchanging water.

Hold the surface at ten minutes and D6 at 60 internal intervals per hour. On 548, moving from two to three exchanges per hour changed daily delivery from 796.20 to 382.14 kg. Deposition rose from 182.85 to 583.41 kg. Six exchanges gave 384.51 kg. With six exchanges, reducing D6 to 12 internal intervals changed delivery by less than 0.03 kg on each mapped event. The large change between two and three exchanges argues against selecting a half-hour interval solely for speed.

With a common one-minute step the absolute hourly flow differences summed to less than 0.5% of the 30-second volume on all six profiles. The largest difference in daily delivery was 2.40 kg or less. A further 15-second check changed the 30-second daily delivery by at most 1.37 kg. Internal redistribution was more sensitive. On rectangular 548, ten-minute, one-minute, 30-second and 15-second coupling delivered 192.70, 193.16, 192.91 and 192.76 kg. Deposition was 34.52, 11.16, 0.363 and 0.363 kg respectively.

Starting the one-minute treatment in January 1980 instead of on the event day gave 385.15 kg on 548 and a 0.320 m³/s mapped peak on 350. The earlier history matters more on the 581 melt day, where delivery rose from 38.03 to 40.21 kg. The [period totals](exchange/periods.csv) include the following day. The event trials resume the original solver after the event.

[Differences from 30 seconds](exchange/scores.csv) · [15-second check and repeated 30-second control](exchange/micro_events.csv)

## Four complete years, 1980–1983

These trials use one schedule throughout. Each number below is the change in mean annual outlet delivery relative to continuous one-minute coupling, in kg/year. The one-minute solution is a refinement check. It carries uncertainty of its own.

| Profile | Current | Coupled 30 min | Coupled 20 min | Coupled 10 min |
| --- | ---: | ---: | ---: | ---: |
| Mapped 581 | +85.66 | +53.38 | +42.92 | +32.31 |
| Mapped 548 | +543.62 | +47.88 | −23.42 | −8.39 |
| Mapped 350 | +50.11 | +34.36 | +7.20 | −12.49 |
| Rectangle 581 | +66.21 | +22.41 | +9.60 | −4.35 |
| Rectangle 548 | +213.79 | +13.09 | +19.30 | +11.93 |
| Rectangle 350 | +355.26 | +72.12 | +34.40 | +12.81 |

On mapped 548, total surface runoff over four years was 6,917.03 mm under the current rule and 6,918.46 mm with one-minute coupling. The delivery difference was 2,174.50 kg. The largest daily delivery change against the current rule occurred on 25 October 1982 for all six profiles in the ten-minute and one-minute trials. Small cumulative runoff differences conceal large timing effects.

### Release cost

One worker per profile, six concurrent jobs pinned to CPUs 0–5 on the same dual Xeon E5-2697 v2 host. Each row gives median summed wall and CPU seconds across three runs per geometry and maximum resident MiB for one worker. The first timing round overlapped another experiment on the same cores and was repeated. All repeat outputs and logs matched. The single one-minute run used CPUs 12–17. The scratch versions include extra checks and daily mass logging. The instrumented hourly control quantifies part of that overhead.

| Geometry | Schedule | Wall s | CPU s | Peak MiB |
| --- | --- | ---: | ---: | ---: |
| Mapped | Production | 7.75 | 7.74 | 44.31 |
| Mapped | Instrumented hourly | 8.06 | 7.98 | 44.32 |
| Mapped | 30 min | 9.20 | 8.89 | 43.95 |
| Mapped | 20 min | 10.67 | 10.64 | 44.32 |
| Mapped | 10 min | 13.21 | 13.14 | 44.32 |
| Mapped | 1 min | 86.37 | 86.26 | 44.73 |
| Rectangle | Production | 3.64 | 3.62 | 31.19 |
| Rectangle | Instrumented hourly | 3.77 | 3.70 | 30.82 |
| Rectangle | 30 min | 4.19 | 4.14 | 31.23 |
| Rectangle | 20 min | 4.96 | 4.94 | 31.22 |
| Rectangle | 10 min | 6.24 | 6.17 | 31.20 |
| Rectangle | 1 min | 38.33 | 38.21 | 31.20 |

[Four-year fluxes, classes, largest daily changes and individual runs](exchange/cost.csv) · [Retained timing rounds](exchange/timings.csv)

## Method and verification

The scratch [driver](../../../../../src/continuous/driver.rs) synchronizes all OFEs after each group of surface steps. It sends direct flow downstream on the shared interval, supplies actual entry and the interval share of mineral bypass to D6 at the corresponding hourly rate, then settles vertical and lateral transfers. The next group can use the free space in the top two layers after redistribution. Exposure therefore lags actual drainage by at most one exchange interval within the hour. The trials preserve hourly width, erosion, reports and the next-hour return schedule. They sum soil overflow and lateral export once per hour, keep final settlement after evaporation and exclude tile systems.

Within an hour each strip retains unused capacity. A net gain in mean free depth adds the same depth to every strip. A decrease scales unused capacity proportionally. This preserves the mean budget of the shared soil column. The alternative reset fills every strip with the new mean. At the hour boundary both restore the existing uniform assignment. Neither treatment represents separate soil columns under the strips.

The unchanged scratch control matched all ten production output files per profile. The event comparisons matched earlier daily fields and pass bins exactly and compared hashes of the opening layer and strip states, transit and selected forcing parameters. Five water ledgers passed. In the main 144 histories the largest local surface residual was below 6e−16 m. All pass class sums matched their daily exports. The largest daily detachment minus deposition minus delivery residual was below 5.5e−12 kg.

Splitting D6 into individual exchanges initially lost its compensated summation across posts. On mapped 548 on 12 November 1981 the 30-second trial exceeded the OFE 9 soil bound with −6.55e−11 m³ against 5.30e−11 m³. Carrying the rounding correction for positive layer stocks through the hour resolved this and the other initial failures. The additional 15-second trial on rectangular 581 exposed another rounding loss on 30 June 1980, OFE 3, −1.49e−10 m³ against 6.78e−11 m³. The 15-second build also preserves the low-order part of upward redistribution. Repeating the 30-second runs with this build changed delivery by less than 6e−11 kg. All accepted runs use unchanged ledger tolerances.

[Opening hashes and balance checks](exchange/checks.csv) · [Additional refinement checks](exchange/micro_checks.csv)

### Reproduction

The study-host archive `/home/workdir/scratch/blackwood-exchange.hqZ1BZss/exchange.tar.gz` contains input decks and hashes, scratch substitutions, failure logs, analysis and results. From a fresh extraction run `bash reproduce.sh /home/workdir/wepp-forest-rs`. The script uses the project Python environment and rebuilds from `6c29f5d4`.

In the event tables, `water_steps`, `exchanges` and `soil_bins` are counts per hour. `base` is production timing, `pace` spreads the prior net gain, `coarse` exchanges every ten minutes with 12 soil intervals, `one` and `finer` use one minute and 30 seconds. `quarter` is 15 seconds. The prefix `long` starts the treatment at initialization. The hourly controls `soil`, `fine`, `fsoil` and `fcontrol` vary the internal and surface resolution. `fpace` and `fspread` spread access at finer resolution. `reset` and `freset` homogenize strips at each exchange. Other rows vary exchange frequency while retaining strip differences. The cost tables use `stock` for production and `half`, `third`, `ten` and `minute` for 2, 3, 6 and 60 exchanges with 8, 12, 12 and 60 soil intervals per hour respectively. Element `kg` is outgoing mass. Detachment already includes interrill supply.

## Next experiment

The [D6 reuse study](reuse.md) completed these trials and extended the comparison to all ten 46-year histories.

Keep the coupled runs as a reference. Profile the cost of rebuilding soil batches and synchronizing OFEs, then test reusing layer rates and overlap maps across exchanges and retaining hourly work when no surface water can enter. Check the wetting transition at 01:00 on 548, deposition on rectangular 548, peak hour on rectangular 350 and sustained runon on 581. Compare all six four-year histories before pricing a larger panel. Keep production, the H roadmap and watershed runs unchanged.
