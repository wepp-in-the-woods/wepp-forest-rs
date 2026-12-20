# Default watershed sediment reports

**Status** — Implemented on routing base `bdee4d2`. See the [measured costs and validation](results.md) and [execution tracker](tracker.md).

The [output contracts](../../requirements/watershed-sediment-outputs.md) define daily loose-bed exchange by channel and annual routed outlet delivery by source hillslope. Keeping them with watershed sediment lets ordinary runs answer both questions. The daily file serves channel maps and time series. The annual file connects outlet mass to the two hillslope LOSS denominators.

| Work | Acceptance evidence |
| --- | --- |
| Daily channel writer | Publish all channel-days and reconcile the four fields with carrier exports and bed accounting. |
| Default hillslope attribution | Close a multi-source, cross-year R3 budget, verify the daily routing allocation and read back annual masses and ratios. |
| Default cost and compatibility | Compare the generated tables, existing reports, terminal stocks, runtime and peak memory with the optimized routing baseline. |

Use the [qualification cases](../../requirements/watershed-sediment-outputs.md#implementation-and-qualification) for implementation. The existing [pollutant confluence test](../../../tests/parquet.rs) provides an independent reference for the interval path. WEPPpy can consume both tables by network element and calendar keys once the producing binary is qualified.

## Implement source attribution in the routing pass

1. Start with the three-hill confluence. Seed each hill's five class masses at its actual head or side entry. In the [interval scheduler](../../../src/channel_pipeline.rs), advance those source masses with the accepted carrier transfers, including both R3 updates. Compute transfer fractions once per class and update. Fresh channel erosion still competes for capacity. Its mass carries no hillslope ID. For daily routing, implement the [segment allocation and downstream handoff](../../requirements/watershed-sediment-outputs.md#attribution-through-routing) on its own accepted masses.
2. Begin with sparse, reusable buffers keyed by hill ID in stable order. Merge contributing sources at a confluence. Carry only occupied bed and suspended source stocks across dates, and pass moving source masses to the downstream reach through the existing block dependency. Reclaim transient buffers after the last consumer. Preserve small positive stocks through dry periods and across years. An empty reach with no arrivals or source stock should do no source mixing.
3. Sum terminal exports directly into one annual accumulator per hill. Stream the daily channel rows from the existing aggregate exchange and closing inventory. Keep working storage proportional to occupied source stocks, in-flight transfers and the annual hill totals. A downstream reach can accumulate many origins over a long history, so measure occupied entries and the peak number of sources in a reach on both long and wide networks.
4. Compare the implementation with the single-source tracer references and the independent carrier budget before timing it. Exercise head and side arrivals, remobilization after year end, fresh channel erosion, dense mixing below a confluence and equivalent results with one and multiple workers. Use a measured hot spot to choose any further optimization and rerun the same correctness checks afterward.

## Measure the cost of the default

Use release builds and replay the watershed command against identical prebuilt passes. Keep the input hashes, source revisions, build profile, host, CPU allocation, worker count, pass-memory setting, storage location and cache conditions with the results. Run each pair sequentially into fresh destinations. Use the [existing connected trials](../20261219_hbp_read_ahead/routed-trials.md) to reproduce the workloads.

| Comparison | Measurement it supplies |
| --- | --- |
| A. Optimized parent with the existing outputs | End-to-end control for this host and deck |
| B. Same parent plus the new daily channel writer | B − A measures the incremental cost of publishing all channel-days |
| C. B plus source routing and annual accumulation, with final annual Parquet writing suppressed in the benchmark build | C − B isolates the computational cost of attribution |
| D. Complete production candidate | D − C measures annual publication. D − A measures the total cost users pay |

Use intermediate commits or scratch benchmark builds for B and C. Verify C consumes its accumulated results, for example with a final outlet-mass checksum compared with D. Keep these benchmark choices out of the production run file and CLI.

- Run A–D on the connected nominal deck. Repeat paired runs at least three times and alternate order. Retain each sample and report the median and range. Include a daily-mode case and a paired-hourly case so both attribution paths have measured costs.
- Run A and D on the 46-year extensional-deepness history and the connected 50,000-hill, 20,000-channel fixture with its synchronized wet period. Record any single runs as such. The long history tests growth in occupied bed stocks. The wide fixture tests confluence work, transient memory and daily output volume. If a run exceeds available memory or time, record the limit and last completed date.
- Retain the commands and raw results in this package. For every run, record elapsed seconds, user and system CPU seconds, peak process RSS, channel-days and bytes of each new file. Report absolute and percentage changes from the paired control, plus elapsed time per million channel-days. Use a separate profiling replay for source-entry counts, allocations or timing probes that would distort the production measurements.
- Close the package with generated-file readbacks, conservation results, the measured default-on overhead and a decision on whether the largest tested runs fit the intended worker resources. If the overhead is unacceptable, identify the dominant cost, revise that part of the implementation and repeat the affected pair. Historical routing timings provide workload context only. Attribution cost is open until the candidate has been measured.
