# Reducing the cost of coupled D6 updates

1 January 2027 · Blackwood · Forest-RS `6c29f5d4` and scratch builds · [Work package](../../package.md) · [Soil exchange experiments](exchange.md)

**Retain both optimizations in the experimental solver.** On five mapped hillslopes over 46 years, preparing drainage rates and overlap maps once a day and skipping unnecessary surface updates reduced CPU time by 30.7%. The reduction on rectangles was 34.5%. All ten output files per profile and the internal sediment records matched the original coupled solver byte for byte. The optimized experiment still costs 15.6% more mapped CPU and 12.6% more rectangular CPU than production. The scientific decision about coupling remains open.

## Where the time went

The [soil column](../../../../../src/continuous/soil.rs) built a new batch for every exchange. The [D6 sweep](../../../../../src/continuous/d6.rs) recomputed the receiving fractions between layers and checked whether adjacent elements could share an integrated face calculation. Neither the layer geometry nor the conductivities change within these days. The scratch solver now builds each overland flow element's batch on the first exchange of the day. It reloads liquid stocks and input, resets flux totals and retains the rounding correction within the hour. It uses the same rates, overlap maps and face choices until the next daily preparation.

On the three mapped four-year runs, rate preparation and batch submission accounted for 11.3% and 6.4% of sampled CPU time. The optimized version spent 0.2% in preparation and no longer submitted a copy. Samples in memory copy routines fell from 12.0% to 2.4%. Copy samples overlap the preceding categories. The remaining leading costs included D6 integration at 25.5%, surface routing and entry at 23.3%, and erosion at 11.9%.

[CPU samples by profile](reuse/profile.csv) come from separate Linux perf runs at 997 Hz, user CPU clock, DWARF stacks. Each sample counts in one category according to the first matching operation in the analysis script. The separate memcpy count uses the sampled instruction. Optimizations can change inlining. Use release replays for elapsed times.

### When surface synchronization can wait

In the ten-minute trial each exchange includes two D6 integration intervals. At the start of the hour, require every surface to be inactive with no wet forcing, net input, bypass or queued receipt. After the first exchange, continue in D6 only while all layers remain within their ice-adjusted limits and no water has been diverted. As soon as a post could redistribute or return water, resume all elements. This test relies on the tile-free study decks. It never omits a drainage interval.

The implementation saves each intermediate basal and lateral flux and accumulates it in the original order. It retains the hourly return schedule, final settlement after evaporation and hourly erosion. Of 2,016,240 mapped hillslope-hours, 1,129,578 needed only one surface synchronization. Another 85,451 initially inactive hours required an immediate soil post after the first exchange, and 327 allowed a partial advance. The shortcut removed 46.7% of synchronizations on mapped hillslopes and 56.4% on rectangles.

[Four-year counts](reuse/short_idle.csv) · [46-year counts](reuse/long_idle.csv)

## Matched release runs

Each entry gives **wall seconds / CPU seconds / maximum MiB per worker**. Wall and CPU times sum the individual hillslope runs. The four-year comparisons use three rounds with varied order and report median sums and maximum resident memory across rounds. One job per profile, one worker per job on the same dual Xeon E5-2697 v2 host, CPUs 0–5. The coupled trials use six surface exchanges and 12 D6 intervals per hour. The hourly scratch control includes diagnostic overhead.

| 1980–1983 · 581, 548, 350 | Mapped | Rectangle |
| --- | ---: | ---: |
| Production | 7.88 / 7.83 / 44.31 | 3.64 / 3.61 / 31.19 |
| Hourly control with checks | 8.12 / 8.11 / 44.32 | 3.73 / 3.71 / 30.82 |
| Original coupled | 13.44 / 13.43 / 44.32 | 6.21 / 6.17 / 31.19 |
| Reuse batches and rates | 10.78 / 10.74 / 44.69 | 4.85 / 4.79 / 31.19 |
| Also reuse layer maps and face choices | 9.83 / 9.79 / 44.32 | 4.43 / 4.40 / 31.19 |
| Also skip inactive surface updates | 9.11 / 9.08 / 43.94 | 4.04 / 4.02 / 30.81 |

The longer comparison adds 547 and 549. Each version ran once per profile. The original coupled and fully optimized trials ran together on CPUs 0–9 and 12–21 respectively. Reuse alone and production formed the second pair on those same sets of cores. The exact size of the speedup is subject to run and socket variation.

| 1980–2025 · all five | Mapped | Rectangle |
| --- | ---: | ---: |
| Production | 144.64 / 144.43 / 99.41 | 82.17 / 82.01 / 79.70 |
| Original coupled | 241.84 / 240.90 / 99.30 | 141.45 / 141.03 / 78.54 |
| Reuse rates and maps | 178.07 / 177.20 / 100.88 | 100.34 / 99.98 / 78.73 |
| Also skip inactive surface updates | 167.83 / 166.90 / 100.79 | 92.55 / 92.32 / 79.83 |

[Four-year timings](reuse/short_timing.csv) · [46-year timings](reuse/long_timing.csv) · [Short output hashes](reuse/short_parity.csv) · [Long output hashes](reuse/long_parity.csv)

## What changed when the clocks changed

The following differences compare ten-minute coupling with production hourly exchange. All three coupled implementations give the same numbers. Each geometry ran from January 1980 through December 2025. Peak is the maximum hourly outlet discharge over the history.

| Mapped profile | Surface runoff | Peak | Mean annual delivery, kg/year | Delivery |
| --- | ---: | ---: | ---: | ---: |
| 547 | +0.009% | +1.42% | −225.88 | −3.56% |
| 548 | +0.025% | −1.25% | −169.55 | −6.63% |
| 549 | −0.010% | +0.31% | −189.58 | −1.88% |
| 350 | −0.385% | −21.51% | −679.74 | −5.34% |
| 581 | −1.635% | −1.14% | −30.63 | −1.42% |

The annual peak hour changed in 57 of 460 profile-years. The six shorter histories matched the [earlier coupled replays](exchange.md), including the 581 melt response. On 12 November 1981, mapped 548 delivered zero at 01:00 and 381.09 kg at 02:00. Rectangular 548 still deposited 34.58 kg that day. On 25 October 1982, rectangular 350 still peaked at midnight, an hour ahead of the earlier fine reference. Reuse preserves these known resolution sensitivities.

[Totals and five classes](reuse/totals.csv) · [Annual results](reuse/annual.csv) · [Largest daily and hourly changes](reuse/changes.csv) · [Three earlier storms](reuse/storms.csv) · [Balance checks](reuse/checks.csv)

### The largest daily difference on mapped 350

On 13 October 2009 production delivered 5,010.95 kg and the continuous coupled run delivered zero. To isolate the day, repeat the entire production history to that morning. Check the previous daily outputs, layer and strip states, transit and forcing before varying the water calculation for one day. Erosion remains hourly.

| Surface step | Soil exchange | Surface volume, m³ | Detachment, kg | Deposition, kg | Delivered, kg |
| --- | --- | ---: | ---: | ---: | ---: |
| 10 min | Hourly | 1,144.84 | 5,292.06 | 281.11 | 5,010.95 |
| 1 min | Hourly | 1,297.47 | 5,270.73 | 1,392.57 | 3,878.16 |
| 10 min | 10 min | 20.85 | 3,880.34 | 3,880.34 | 0 |
| 5 min | 5 min | 20.85 | 3,818.74 | 3,818.74 | 0 |
| 1 min | 1 min | 20.85 | 3,746.60 | 3,746.60 | 0 |
| 30 s | 30 s | 20.85 | 3,733.97 | 3,733.97 | 0 |
| 15 s | 15 s | 20.85 | 3,726.73 | 3,726.73 | 0 |

Under ten-minute coupling, OFEs 8 and 9 admitted an additional 547.18 and 265.58 m³ respectively. Direct runon to OFE 11 fell from 1,324.54 to 152.62 m³. The last OFE absorbed the remaining direct flow. The shift persists with identical opening conditions and all finer coupled steps. Field accuracy remains unknown.

Internal deposition still changes markedly. At ten minutes OFEs 9 and 10 deposited 268 and 1,668 kg. At 15 seconds they deposited 1,566 and 65 kg. Zero export alone would miss this difference. Determine which hourly load and transport capacity changes move deposition across this boundary before selecting a production exchange interval.

[Matched day and opening hashes](reuse/october.csv) · [Hourly outlet](reuse/october_hours.csv) · [Element water volumes in m³ and masses in kg](reuse/october_elements.csv)

## Verification and replay

All five water ledgers passed their existing bounds. Pass bins were finite and nonnegative. All five sediment classes reconciled to daily totals. Across the 46-year coupled runs the largest daily residual of detachment minus deposition minus delivery was below 7.3e−12 kg. For each optimized run compare all ten files and model logs, excluding only profiler messages and the added count of inactive hours. The gross sediment log includes internal movement on days with no outlet delivery. Production gross quantities absent from these logs are left blank.

Two scratch checks affected the 2009 investigation.

- The in-place experiment targets multiple exchanges per hour. When used outside that scope for an hourly prehistory it retained a rounding correction between hours. The largest daily sediment change was 1.82e−12 kg. Discard those runs. All accepted event replays use the original hourly batch construction for the prehistory. The repeated control matched all ten production files.
- At 30 seconds, the OFE 7 daily soil residual was 3.93e−11 m³ against a bound of 3.76e−11 m³. Summing the recorded soil inputs in posting order instead of using an accurate sum accounted for 3.93e−11 m³. Compensating basal drainage alone did not resolve it. The fine build carries a compensation for soil entry and uses the earlier upward redistribution correction. The repeated minute trial agreed at report precision and both finer trials passed. The timed ten-minute runs required neither change.

The study-host archive `/home/workdir/scratch/blackwood-reuse.OVyZdTCX/reuse.tar.gz` contains the inputs, scratch patches, analysis and evidence. From a fresh extraction run `bash reproduce.sh /home/workdir/wepp-forest-rs`. It rebuilds from `6c29f5d4`, needs Linux perf and the project Python environment, and compares the numerical tables with the archived results. No scientific or diagnostic switches were added to production.

In the timing tables `stock` is production, `hour` the hourly scratch control, `coupled` the original coupled solver, `rates` in-place preparation, `reuse` preparation plus map reuse, and `idle` both plus inactive hours. In the October tables `water` refines only the surface, `ten`, `five` and `one` couple at the named minutes, and `entry1`, `entry30` and `entry15` use compensated entry at one minute, 30 seconds and 15 seconds. The timing and event trials keep the two-metre grid, hourly reporting and the next-hour return schedule.
