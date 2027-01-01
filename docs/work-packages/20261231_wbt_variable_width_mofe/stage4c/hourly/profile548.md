# Where hill 548 spends CPU time

1 January 2027 · [Five full hillslope pairs](five.md) · [Blackwood 4c](../../package.md) · [CPU estimates](profile548/budget.csv) · [Timings and output digests](profile548/timings.csv)

The Green–Ampt ponded-depth solve accounts for **45.74 of the 69.16 extra CPU seconds** on the mapped profile (66%). The next two largest differences are the rest of the kinematic-wave interval and erosion. The 1980–2025 histories used the corrected hourly model at `980fecd5` (model code `c5ee1260`). The earlier throughput trials used a different clock.

## Estimated CPU seconds for 46 years

| Calculation | G2 | Rectangle | G2 minus rectangle |
| --- | ---: | ---: | ---: |
| Green–Ampt inverse including its math calls | 52.40 | 6.67 | 45.74 |
| Remaining kinematic-wave interval | 8.69 | 1.89 | 6.81 |
| Erosion and sediment | 7.71 | 2.71 | 5.00 |
| D6 drainage and soil | 6.11 | 2.56 | 3.55 |
| Remaining strip intake and retention | 3.69 | 0.93 | 2.77 |
| Weather, snow and frost | 3.46 | 1.74 | 1.71 |
| Output and compression | 2.36 | 1.34 | 1.02 |
| Other and unresolved | 4.58 | 2.08 | 2.50 |
| System | 0.17 | 0.10 | 0.07 |
| **Measured total** | **89.18** | **20.02** | **69.16** |

The [inverse](../../../../../src/infiltration.rs) bisects to a relative depth interval of 10⁻¹². Of 19,193 G2 samples in that calculation, 11,541 landed in the SSE2 implementation of `log1p`. The table charges those samples to infiltration once. The independent [strip update](../../../../../src/continuous/wave.rs) also spends time on implicit discharge and transfers.

## Why the mapped profile costs more

| Count across 46 years | G2 | Rectangle | Ratio |
| --- | ---: | ---: | ---: |
| Surface strips across the hill | 261 | 112 | 2.33× |
| Strip visits in active intervals | 144,478,957 | 60,553,556 | 2.39× |
| Inverse requests | 35,087,835 | 4,155,101 | 8.44× |
| Inverse calls after reuse | 25,578,186 | 3,250,480 | 7.87× |

Each visit advances one strip for ten minutes. G2 both visits more strips and calls the inverse more often per visit (17.7% versus 5.4%). The resulting 7.87× call ratio closely matches the estimated 7.86× CPU ratio for this calculation.

[Element counts](profile548/elements.csv) locate **21.41 million solves on G2 OFEs 2–4**, 83.7% of all G2 solves. Both profiles start with 73% exposed rock on soil 1652106. G2 represents this material on four elements. The rectangle represents it on one. The first elements cost about the same in calls (1.88 versus 1.92 million). Comparing the first four G2 elements with the first rectangular element accounts for 95.7% of the difference in calls. This comparison includes flowpath length, width and upstream supply. It cannot isolate a width effect.

[Counts by month and water supply](profile548/forcing.csv) show that May and June together accounted for 52.8% of mapped solves. In 20.08 million mapped solves the receiving OFE had both local mineral input and clean upstream inflow. The clean category includes hourly rock bypass and soil return. Direct means upstream wave discharge. None means the interval had no new input at the OFE boundary. These labels describe concurrent supplies. They cannot establish the origin of water in an individual strip.

In 90.4% of G2 inverse calls, entry was below both available water and remaining soil room. Shortcuts that detect a binding supply or room limit alone would miss most solves. The counts refer to the first strip that required each solution. Subsequent reuse can have different limits.

## Next experiment

The [subsequent ponded infiltration study](intake.md) tested these alternatives over both full histories.

Replay the [bounded Green–Ampt increment](../speed/methods.md) in scratch against the corrected solver on both 548 profiles. Compare annual water and final stocks, hourly peak and recession, erosion and class balances, then check CPU and memory. The earlier study cannot predict the result under the corrected timing.

Even eliminating the measured inverse cost on both profiles would leave about 36.78 versus 13.35 CPU s, or **2.75×**. At that limit another 16.75 G2 CPU s would have to go to reach 1.50×. Also assess how much of the upstream cost is due to the number of rock-bearing OFEs. Preserve area, material, management and width changes when testing any coarser representation.

## Measurement

Replay the [frozen decks](../speed/decks.json) from initialization with the same unmodified executable as the five-hill benchmark, one worker per profile on cores 2 and 3 of the Xeon E5-2697 v2 host. Record Linux perf user CPU clock at 397 Hz with 8 KiB DWARF stacks. G2 produced 32,600 samples and the rectangle 7,513. Charge each sample to the first recognized calculation from the leaf outward. Keep unresolved callers, copies and general driver work in the residual. Optimized code can inline or obscure callers. Each profile is a single observation.

Multiply each share by the original benchmark's user seconds and add measured system time separately. This explains the original CPU gap. The new two-process runs took 82.51 and 19.09 wall s, 82.23 and 19.02 CPU s, with 86.80 and 68.79 MiB peak RSS respectively. The earlier benchmark ran ten processes concurrently. Use the timing CSV for unrounded observations.

Separately, a scratch build recorded work counts at each ten-minute step and isolated actual inverse calls after adjacent-strip reuse. The counters affect timing and supply no CPU estimates. Both profiled and counted runs matched the original output files byte for byte and reproduced all five balance checks for 16,802 days per profile.

The local archive `/home/workdir/scratch/blackwood-548-prof.SFQf8Gqq/profile548.tar.gz` contains scripts, sampled stacks, counters and logs. From a fresh extraction run `bash reproduce.sh /home/workdir/wepp-forest-rs /home/workdir/scratch/blackwood-five.rtSGqcLk` on the profiling host. The second argument selects the retained benchmark model, inputs and outputs. The production solver is unchanged.
