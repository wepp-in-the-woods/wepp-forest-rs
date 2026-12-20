# Watershed sediment delivery and channel bed exchange

Native watershed output contract following 1.3.1. Watershed sediment routing owns both estimates. A hillslope ID identifies the source at the pass boundary. The outlet is the terminal channel of the connected watershed. Pollutant panels describe chemical concentrations and are optional for either report.

## Publication

A completed watershed Parquet run publishes the daily channel sediment file under `output/interchange/`. The annual hillslope source file requires the boolean `[routing].trace_hillslope_sediment = true`. With the default `false`, skip individual hillslope source stocks, transfer calculations, annual accumulation and the annual file. These rules apply to ordinary and pollutant-configured passes. Use the run's resolved sediment mode, pass layout and routing clock. Standalone hillslope runs lack the downstream network required for either report. Text output keeps its existing contract.

Use Parquet `schema_version = "1"`, field units, calendar `year` and one-based `julian` as Int16, WEPP network element `wepp_id` as Int32, and Float64 measurements. Use dry kg for masses and dimensionless ratios. Include zero-activity rows. The two contracts below identify all nullable fields.

## Daily channel sediment

`sediment.channel.daily.parquet` contains one row per **(year, julian, wepp_id)** for every simulated day and channel, including channels outside the selected hydrograph output list. This coverage allows reach-by-reach maps. Write rows in calendar and network element order. Use a dedicated file so readers can request the bed history independently of EBE, channel water and optional diagnostics.

| Field after the key | Definition |
| --- | --- |
| `sediment_export_kg` | All sediment crossing the downstream end of this reach during the day. Equals EBE sediment yield wherever the same reach and date are reported. |
| `bed_deposition_kg` | Gross daily sediment deposited in the reach, including redeposition. Use the accepted solver's deposition, summed over classes. |
| `bed_remobilization_kg` | Gross daily pickup from loose bed deposits of any origin. Fresh channel detachment is a separate process. |
| `bed_storage_end_kg` | Loose deposited mass of all origins on the bed after the final update that day. Suspended mass is excluded. |

Hourly and runoff-weighted R3 routing supply all four fields. Daily routing (including daily-only passes and SRC3) supplies export and its modeled deposition. Set remobilization and closing loose storage to null throughout a daily-mode run because this solver has no persistent loose-bed inventory. Record the resolved sediment mode in file metadata. In R3, a quiet day can have zero transfers and positive closing storage.

Compute net bed change as deposition minus remobilization. For a period, sum transfers and take the last closing stock. Repeated settling and pickup can count the same grain more than once. Reach export can cross several reach boundaries on its way to the outlet. Keep particle classes, source splits and suspended inventories in the existing detailed diagnostics.

## Annual hillslope delivery at the outlet

`sediment_delivery.hill.parquet` contains one row per **(year, wepp_id)** for every modeled hillslope, in calendar and hillslope ID order. The year of delivery is the year sediment crosses the outlet.

| Field after the key | Definition |
| --- | --- |
| `gross_detachment_kg` | Annual detachment on this hill. Reuse annual hillslope LOSS `Soil Loss` in kg. |
| `hillslope_export_kg` | Annual export at this hill's foot. Reuse annual hillslope LOSS `Sediment Yield` in kg. |
| `outlet_delivery_kg` | Annual dry sediment exported at the watershed outlet from this hill’s tracked events, including material stored in previous years. |
| `hillslope_to_outlet_sdr` | `outlet_delivery_kg / gross_detachment_kg`. Captures hillslope and channel delivery together. |
| `channel_delivery_ratio` | `outlet_delivery_kg / hillslope_export_kg`. Captures delivery downstream of the hillslope foot. |

Only ratios with a zero denominator are null. With a positive denominator and zero delivery the ratio is zero. Preserve ratios above one when earlier deposits contribute. To combine years, sum numerator and denominator before dividing. For example, a hill that detaches 100 kg, exports 60 kg and delivers 30 kg has ratios 0.30 and 0.50. If a further 10 kg arrives next year with zero new detachment or export, that row reports 10 kg and two null ratios. The two-year ratios are 0.40 and 40/60.

### Event tracking threshold

Set `[routing].hillslope_event_threshold_kg` in dry kg per hillslope per simulated day. Sum the five particle classes exported at the hill foot before routing. Tag new arrivals when that total is **at least** the threshold. The default threshold `0` selects exact tracking when source tracing is enabled. A threshold alone does not enable tracing. Require a finite, nonnegative value. Apply this test once to the source event, before its mass is distributed in time. Material already tagged can deposit, remobilize and contribute to delivery in any later year. Physical sediment and pollutant routing use the complete input.

A positive threshold makes the reported annual delivery and both ratios lower-bound estimates for the hill. Both LOSS denominators cover all events. The annual Parquet schema records the resolved `hillslope_event_threshold_kg` in its file metadata. Native files predating this parameter used exact tracking.

### Attribution through routing

Attribute the actual mass admitted from each hill before mixing. Preserve the five particle classes and the head and lateral entry positions. At confluences, combine upstream source exports at the same point and time as the carrier. For R3, apply the accepted suspension, passage, pickup and capacity transfers at both updates. Preserve source identity in suspension and bed inventories across days and years. Only the annual outlet sums reset. Newly eroded channel material carries channel origin even after deposition. Exclude it from the annual hillslope numerator.

For daily routing, follow the daily solver's accepted segment and class transfers. Mix origins in proportion to the available mass within each class at each exchange, assign fresh detachment to channel origin, and remove deposited mass from that mixture. Propagate each class's accepted origin shares using the solver's downstream handoff mass. At the terminal reach apply the shares to its reported export mass. Daily routing has distinct precision and conversion paths for those two masses. Qualify daily attribution against that solver, including dry and capacity-limited cases. An annual pro-rata allocation of total outlet yield cannot preserve differences in arrival time, source position, particle size or channel erosion.

## Implementation and qualification

Read the [routing qualification](../work-packages/20261219_extensional_routing/package.md) and [HBP read-ahead contract](hbp-read-ahead.md). Consume each pass batch once through the existing intake. Reuse accepted sediment transfers in the optimized block scheduler. Keep physical summation order and compact R3 storage. Use standard passes directly. Synthetic constituent panels, a dense reach-by-hill grid, and retaining a complete simulation's interval history would make the default cost depend on sources or dates that never contributed.

1. Check the generated daily file against the class and origin ledger on a connected storm. On each R3 reach-day, opening bed + deposition − remobilization equals closing bed within floating-point accumulation error. Check deposition and export against the daily solver separately. Include an unselected channel and a dry day with stored mass.
2. Run distinct sources through a confluence, include fresh channel erosion, and force a later release across December 31. Check individual deliveries with single-source reference tracers where the pollutant path supports them, and their sum against the carrier's hillslope-origin outlet export. Check a hand-computed daily class mixture and the two-year ratio example. Reconcile source inputs to outlet deliveries and changes in bed and suspension over the full R3 history.
3. Read both published files with a Parquet consumer. Check types, units, unique keys, row counts (all channels × calendar days and all hills × years), nulls and joins to LOSS and EBE. Cover auto-resolved daily and hourly, explicit runoff weighting, supported pass layouts, and panels present or absent. Compare legacy table values and terminal physical inventories with the same baseline run.
4. Measure elapsed time, peak RSS and new file sizes against the same optimized baseline, worker count and pass-memory target. Use the extensional-deepness history and the connected 50,000-hill scale fixture documented in the [read-ahead package](../work-packages/20261219_hbp_read_ahead/package.md). Include a synchronized wet period, worker-count equivalence and the cost of the daily writer. Record results before accepting default-on performance.
