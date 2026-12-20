# Default watershed sediment reports

**Status** — Specifications drafted on routing base `bdee4d2`. Implementation and qualification are open.

The [output contracts](../../requirements/watershed-sediment-outputs.md) define daily loose-bed exchange by channel and annual routed outlet delivery by source hillslope. Keeping them with watershed sediment lets ordinary runs answer both questions. The daily file serves channel maps and time series. The annual file connects outlet mass to the two hillslope LOSS denominators.

| Work | Acceptance evidence |
| --- | --- |
| Daily channel writer | Publish all channel-days and reconcile the four fields with carrier exports and bed accounting. |
| Default hillslope attribution | Close a multi-source, cross-year R3 budget, verify the daily routing allocation and read back annual masses and ratios. |
| Default cost and compatibility | Compare the generated tables, existing reports, terminal stocks, runtime and peak memory with the optimized routing baseline. |

Use the [qualification cases](../../requirements/watershed-sediment-outputs.md#implementation-and-qualification) for implementation. The existing [pollutant confluence test](../../../tests/parquet.rs) provides an independent reference for the interval path. WEPPpy can consume both tables by network element and calendar keys once the producing binary is qualified.
