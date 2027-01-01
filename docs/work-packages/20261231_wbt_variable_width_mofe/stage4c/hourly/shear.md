# Mean-slope shear at hour close and on dry outlets

1 January 2027 · Blackwood · 1980–2025 · [Work package](../../package.md) · [Earlier sediment profile](deferred.md)

**Adopted at `6c29f5d4`.** Skipping 8,490,577 unused depth calculations saved 1.76% of mapped CPU time and 0.88% on rectangles. The change preserves width, peak shear and sediment results.

## Where the second slope matters

The [hourly rill update](../../../../../src/continuous/erosion/timed.rs) grows the width at the current discharge and carries that width into the next hour. It also keeps the day's maximum shear on the average slope to calculate the hydraulic radius used for the hillslope pass. The second depth calculation used the slope at the toe. Neither the width nor the daily maximum used that second result.

The [dry-outlet screen](../../../../../src/continuous/erosion/timed/distributed.rs) also needs only the average shear. Its unused second depth calculation used the inlet slope because the outlet was dry. The screen still checks the adjusted shear on every segment for interior erosion. The full solve and the flowing screen still use both slopes for sediment transport. The experimental radius bound remains off.

The [shared mean-slope calculation](../../../../../third_party/openwepp/erosion/erosion_operands.rs) retains input checks, Gilley width growth and spacing cap, the original depth iteration, friction and the shear floor. The eliminated second depth iteration could previously report a numerical failure at a slope that these two callers never use. Both slope inputs still have to be finite. The two-slope calculation still propagates its own errors.

## Measurement

The baseline is `af3cfcf9` with deferred transport. Four release rounds replayed the same 70 input files for 547, 548, 549, 350 and 581 in mapped and rectangular geometry. Each build used ten single-threaded workers on one socket of a dual Xeon E5-2697 v2 host. Each pair swapped sockets. The second pair reversed the initial assignment. Compilation, tests and diagnostic runs used spare cores. [Individual jobs](shear/timing.csv) record the assignments.

CPU includes user and system time. CPU and wall seconds are sums across the five histories in each geometry, averaged over four rounds. Peak RSS is the largest single process. These sums measure the cost of the individual hills. [Totals](shear/totals.csv)

| Geometry | Build | CPU s | Wall s | RSS MiB |
| --- | --- | ---: | ---: | ---: |
| Mapped | Deferred | 146.61 | 147.83 | 99.41 |
| Mapped | Mean shear | 144.03 | 145.29 | 99.42 |
| Rectangle | Deferred | 83.16 | 83.88 | 79.46 |
| Rectangle | Mean shear | 82.43 | 83.23 | 79.46 |

Mapped CPU fell 2.02% in the first pair and 1.50% in the second, averaging 1.76% across all four rounds. All five mapped histories improved in both pairs. On the wet 350 profile the four-round mean fell from 37.59 to 36.96 CPU seconds. On mapped 548 it fell from 25.47 to 24.91 seconds. The mapped to rectangular CPU ratio moved from 1.76 to 1.75. The paired goal remains 1.10.

Rectangular CPU fell 2.15% in the first pair and increased 0.40% in the second, for a net reduction of 0.88%. One mean-shear run of rectangular 548 on core 15 took 13.96 CPU seconds in round 2. The other three took 10.24 to 10.60 seconds. The table retains all four measurements. A [separate check of 548](shear/rect548.csv) used only that profile, swapping cores 3 and 15 across four paired rounds.

The slowdown did not recur. The isolated mean was 9.75 CPU seconds with the change and 9.97 seconds on the baseline. These eight histories were excluded from the main timing comparison. We have no independent explanation for the 13.96-second run.

## Verification

A separate release build evaluated the original two-slope function from `af3cfcf9` alongside each changed call. Width and mean shear matched bit for bit on all 8,490,577 calls. This preserves the full sequence entering the daily maximum, including the width carried to the next hour. [Counts by profile](shear/checks.csv) include every invocation of the dry screen, including intervals that then needed a full solve.

| Geometry | Hourly width updates | Dry screens | Unused depth solves removed |
| --- | ---: | ---: | ---: |
| Mapped | 3,970,714 | 1,428,137 | 5,398,851 |
| Rectangle | 2,110,609 | 981,117 | 3,091,726 |

The two slopes differed on every one of these calls. The observer also checked the upstream boundary calculation. None of its 1,745,788 calls received equal slopes, so a special case for equal slopes there would save no work in this panel.

The ten output files per history and model logs matched the baseline byte for byte across 80 timed histories, ten diagnostics, ten sampled histories and eight isolated checks after removing observer and perf messages. These include element delivery, detachment, deposition, the five-class recharge series and hillslope pass. Formatting passed. The workspace suite passed 775 tests with six ignored. The existing two-depth regression now checks the mean result independently across equal and unequal slopes, fixed and growing widths and the spacing cap.

## Remaining shear cost

Linux perf sampled the new release once per profile at 499 Hz on the user CPU clock with DWARF call stacks. The [sample estimates](shear/profile.csv) multiply each stack fraction by its profile's mean CPU time from the four uninstrumented rounds. Inlining limits separation of individual callers. Mapped SHEARS fell from about 5.56 to 2.91 seconds, including 1.51 seconds under hourly routing, 1.25 under the distributed sweep and 0.16 under the full solve. Total erosion and sediment now account for approximately 21.82 mapped CPU seconds (15.2%) and 9.44 rectangular seconds (11.5%).

Keep the hourly clock and the current positive-load calculation. The next physical question is [pore-space timing on 581](sediment.md#next-test). The 2012 class allocation question on 549 remains open. The H roadmap and watershed replays remain deferred.

## Reproduction

Extract `/home/workdir/scratch/blackwood-shear.oaTx4EJ6/shear.tar.gz` into a fresh directory on the study host and run `bash reproduce.sh /home/workdir/wepp-forest-rs`. The archive includes the 70 inputs and their hashes, the scratch observer, verification and sampling scripts and the measured results. Use the project Python environment, cached Cargo dependencies, Linux perf and physical cores 0–23. The baseline is labeled `defer` and the adopted version `mean`.
