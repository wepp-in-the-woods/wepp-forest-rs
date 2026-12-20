# Default sediment report qualification

The native Parquet candidate at `a3fcb09` emits daily channel exchange and annual hillslope outlet attribution by default. The [output contract](../../requirements/watershed-sediment-outputs.md) describes the keys, units, stock carryover and two ratio denominators.

| Watershed and mode | Elapsed, main → candidate | Peak RSS, main → candidate | New daily / annual file |
| --- | ---: | ---: | ---: |
| 1,000 hills, 400 reaches, 3 years, daily | 10.38 → 10.19 s | 145.4 → 146.7 MiB | 145 / 32 KiB |
| Same watershed, hourly | 16.50 → 17.40 s | 160.6 → 181.0 MiB | 216 / 36 KiB |
| 50,000 hills, 20,000 reaches, 3 years, hourly | 628.46 → 725.42 s | 4.62 → 5.90 GiB | 122.7 / 2.23 MiB |
| 1,740 hills, 723 reaches, 46 years, hourly | 624.57 → 1,166.65 s | 1.17 → 1.26 GiB | 410.1 / 1.52 MiB |

The [paired comparisons](comparison.md) separate channel publication, source computation and annual publication. The [methods](methods.md) identify the inputs, builds, CPU affinity, memory targets and shared-host conditions. Nominal results are medians of three runs. Each large result is a single full run per build.

## Cost of the default

The daily solver traces accepted class transfers backward once per active day. Its 0.19 s elapsed difference was inside the three-run spread. The hourly solver keeps per-source class stocks and preserves their identity through deposition and pickup. On the nominal hourly case, adding that computation to the channel writer cost 4.94 CPU seconds (+5.0%). The largest elapsed penalty was the long archive (+9m 02s, +86.8%). Its CPU usage increased by 51.3%. The wide fixture cost an additional 1m 37s (+15.4%) and 1.29 GiB of peak RSS. Network size alone cannot predict attribution cost.

The [occupancy measurements](source-occupancy.csv) show 76,021 occupied reach–hill pairs at the end of the archive, from 104,521 possible along the actual upstream paths. A single reach carried up to 1,318 source IDs. The eight-worker replays reproduced the complete 16-worker output on both large watersheds. The archive’s annual Parquet writer took 0.031 seconds across all 46 years. On the wide fixture, years one and two had zero occupied pairs and zero visits. The synchronized wet period in year three left 678,063 pairs occupied, with 50,000 sources present in one reach. Annual publication took 0.029 seconds. The [instrumented replay timings](profile-timings.csv) are separate from the production comparison.

Both tested native processes fit the previously documented 12 GiB worker limit. The wide process exceeded the 4 GiB worker request with both builds, and the candidate used 5.90 GiB with a 4 GiB pass-memory target. These measurements support default reporting on a worker with room for the measured process and its wrapper. Budget roughly twice the previous elapsed time for a history like this archive. Concurrent jobs and wrapper RSS require a separate worker-level budget. The runs exercised the native CLI on Forest. [Worker sizing reference](../20261219_hbp_read_ahead/package.md).

## Correctness

- Every existing interchange file and terminal stock diagnostic matched the main build byte for byte on both large watersheds and all six nominal comparisons. Row counts, keys, annual LOSS masses and ratios, daily outlet EBE export and R3 bed balance passed [generated-file readback](readback.txt).
- On the archive, 997.48 million kg of hillslope supply yielded 446.54 million kg of attributed outlet delivery. Supply minus delivered hillslope mass and closing hillslope-origin bed and suspension was 0.000056 kg. On the wide fixture the residual magnitude was 0.000010 kg on 2.656 billion kg of supply.
- At a three-source confluence the routed individual contributions matched independent source-specific tracers. In the [year-boundary fixture](rollover.py), a hill exported zero new kg in year two and delivered 0.004511 kg from earlier storage. Both annual ratios were null. The [pass layouts](layouts.py) exercised ordinary daily, historical hourly and historical SRC3 input. Runoff-weighted and configured-pollutant cases also passed.
- The locked Rust workspace suite passed 611 tests with four ignored. Python tooling passed 44 tests. The reporting change preserves the existing text-output contract.
