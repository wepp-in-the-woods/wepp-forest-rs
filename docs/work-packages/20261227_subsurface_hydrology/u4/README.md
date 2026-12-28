# U4 · Hourly water exchange with live drainage

28 December 2026 UTC · [Methods and offline replay](methods.md) · [Campaign](../package.md#current-handoff) · [Coupling sequence](../coupling.md#execution-sequence) · [U3 surface replay](../u3/README.md)

**The hourly interface passed.** See the [U5 matched histories and resource pilot](../u5/README.md). The original wave reproduced all 99 comparable archived files byte for byte with live soil. I recommend retaining it for reference comparisons and carrying the fixed forcing window separately. The fixed window removed the early response in the [U3 pulse tests](../u3/README.md). Its largest change in any hourly export bin on the five field profiles was 0.002531 mm. Neither clock changed the local supply on any traced hour.

## What changed

In U3, each surface hour received recorded arrivals and a recorded limit on infiltration. In U4 the upstream surface sends its own departures, and all columns submit accepted infiltration together. Eight synchronized 450 s soil intervals determine lateral drainage, basal loss and the next opening state. A return at the end of hour 9 is available downslope at the opening of hour 10. A direct arrival at the same time goes first. The scheduler carries both components across midnight. It never reruns a completed day.

The scratch build uses the D6 distributed calculation archived at `ef7d1509` and the U3 surface at `576cbef5`. All histories start in 1980 and end in 2003 at Cedar or 2025 at Blackwood. Both clocks use the same [decks and calibration](methods.md#verification), including the common thaw treatment and Blackwood precipitation ×1.20. Both exchange water hourly. Only the wave's treatment of arrivals within the forcing window differs. The fixed window keeps the local rain horizon intact when an arrival splits a step. A real arrival can still end a step early.

## Water accounting

The 24 complete histories comprise five field hills, two uniform planes and four soil contacts under each clock, plus one repeat of Blackwood 101 under each clock. Nine of the eleven geometries have an archived reference. Across them, the original clock matched all 11 files per geometry and all 156,744 recorded surface hours on the seven main profiles. Both repeats matched their 11 files, selected journals and full balance summaries. See the [input and output hashes](sources.csv).

Excluding repeats ([coverage and cost](coverage.csv)), the scheduler checked **299,594,592 cell-hours**. These included 14,732,496 with ice, 115,801 with no opening room, 130,420 with both direct and return arrivals and 73,569 with both arriving at the same time. It carried positive water across 95,030 cell midnights. All returns entered at the next opening. The largest daily whole-hill residual was 4.40 × 10⁻¹¹ m³. The largest absolute accumulated whole-hill residual was 8.06 × 10⁻¹⁰ m³.

| Ledger | Largest hourly residual (m³) | Largest cumulative residual per history (m³) |
| --- | ---: | ---: |
| Surface | +2.06 × 10⁻¹¹ | +1.72 × 10⁻¹⁰ |
| Soil | +1.42 × 10⁻¹³ | +1.08 × 10⁻⁸ |
| Direct transit | +3.41 × 10⁻¹³ | +2.16 × 10⁻¹² |
| Lateral transfer | −1.14 × 10⁻¹³ | −6.70 × 10⁻⁹ |
| Hourly consumer bins | +1.38 × 10⁻¹¹ | −1.68 × 10⁻¹⁰ |

The [signed residuals](balances.csv) retain the sign at the largest magnitude in each column. These checks overlap and must not be summed as independent losses. The largest hourly residual was at Blackwood 561, cell 53 in hour 24 of day 322 in 1996 under the fixed window. Every check passed its [arithmetic bound](methods.md#accounting-by-hour).

- In the [16 two-day tests](cases.csv) a full receiver returned its incoming lateral water even when half its pore space was occupied by ice. The largest discrepancy was 2.95 × 10⁻¹⁷ m³. Each test included 46 direct and return ties. A pulse in hour 24 left the preceding 23 hours of accepted transfers and stocks bit-identical. The following morning received the final return exactly.
- The [eight contact histories](contacts.csv) tested a 970 mm profile adjoining a 380 mm profile in both directions. On 46 traced days, a 233.399 m² donor sent 2,719.715 m³ to a 388.998 m² receiver. Of this, 1,887.215 m³ originated below the receiving profile and entered its bottom layer. The largest error across all independently reconstructed layer credits was 7.11 × 10⁻¹⁵ m³. The full-history daily volume columns in the table use rounded output depths and areas. Their rounding differences are separate from the live transfers.
- All [64 reporting layouts](layouts.csv) conserved stocks and ET across 4,872 comparison windows for ET. The largest relative ET difference was 4.33 × 10⁻¹⁴% or less. Physical cells and soils stayed fixed during regrouping.

## Sensitivity to the forcing window

Each entry is fixed minus original at the largest absolute difference for that quantity. The largest change in any reported hour can occur at a different time from the largest change in a daily peak. Daily surface export includes direct flow and soil return. Annual changes use 1982–2002 for Cedar and 1982–2025 for Blackwood.

| Profile | Hourly bin (mm) | Daily peak (mm/h) | Daily surface (mm) | Mean annual surface (mm/yr) |
| --- | ---: | ---: | ---: | ---: |
| Cedar 381 and 681 | 0 | 0 | 0 | 0 |
| Blackwood 101 | −0.000501 | −0.000501 | −0.000060 | −0.00000085 |
| Blackwood 161 | −0.000684 | −0.000684 | −0.000979 | −0.000127 |
| Blackwood 561 | −0.002531 | +0.002501 | −0.001168 | −0.000193 |
| Blackwood 80 m plane | −0.000092 | −0.000022 | +0.000007 | −0.00000004 |
| Cedar 80 m plane | +0.000327 | +0.000235 | −0.000217 | +0.00000473 |

The largest field difference occurred in hour 1 on November 30, 2012 at Blackwood 561. Export fell from 8.181245 to 8.178714 mm, while that day's peak increased from 16.186216 to 16.188717 mm/h. None of the five field profiles shifted the peak hour on days with flow in both histories. Neither plane shifted the peak hour either. The Cedar plane produced zero surface export on October 26–27, 1994 under both clocks. Its February 24, 1999 peak changed from 6.183677 to 6.183727 mm/h. Daily rain plus melt and SWE were unchanged on all seven profiles.

See [first and largest hourly differences](dates.csv), [daily extrema, full sums and annual changes](changes.csv), [event budgets](controls.csv) and [local changes on the 21 traced days](first.csv). Cell depths in the last table use cell area. Toe depths use whole-hill area. The stock, SWE and ice columns are states in mm. The peak uses one-hour bins. Delivery sums surface, lateral and groundwater export.

### Blackwood 101 · Finding the first physical change

On January 1, 1997, the first changed direct departure in the [traced cells](storm.csv) occurred in hour 10 at cell 24. By cell 26 the accepted hourly export fell from 2.375317 to 2.374816 mm. The [hourly pass file](hourly.csv) shows a much smaller difference one hour earlier.

| Hour 9 quantity (mm) | Original | Fixed window |
| --- | ---: | ---: |
| Accepted direct | 0.004113126710 | 0.004113126710 |
| Accepted return | 0.100754239428 | 0.100754239428 |
| Accepted total | 0.104867366138 | 0.104867366138 |
| Written hourly total | 0.104867360219 | 0.104867354142 |

The writer divides each accepted bin by the day's sum and multiplies by the rounded daily pass volume. A change later in the day can therefore alter a reported earlier bin. Reconstructing this calculation from the toe journal reproduced the written values within 2.12 × 10⁻¹³ mm on all traced days. Use the live ledger to establish causality and check pass-file compatibility separately.

The next morning, cell 17 opened hour 9 with 1.112312 m³ on the surface under the original clock and 1.114670 m³ under the fixed window. Both received 0.184094 m³ locally and nothing from upstream during that hour. Both emptied into soil. The extra 0.002357 m³ of opening water explains the 0.007575 mm increase in infiltration. This response to stored water differs from the [earlier connection rule](../u12/README.md) that shifted 13.744 mm of first-hour intake. Here the January 2 toe peak stayed in hour 5 at 3.664974 and 3.664952 mm/h respectively.

## Scope and next decision

The 22 distinct instrumented histories cost 1.55 CPU hours. The wet Cedar plane accounted for more than a billion surface advances per clock. Its original and fixed histories used 1,099 and 1,094 CPU seconds and peaked at 1.03 and 1.08 GiB respectively. Each retains the day’s accepted surface history for existing consumers. These are individual measurements under concurrent load. They do not establish a speed advantage.

U4 establishes the interface for the tested geometry and the existing day-prepared thermal state. It leaves the D6 spatial limitations, the timing of frost preparation and support for long profiles open. This comparison cannot establish observational accuracy, sediment consequences or an optimal exchange interval.

At [U5](../coupling.md#execution-sequence), first pair the extracted wave and original soil law with the shipped distributed driver. Then check the integrated calculation against its own D6 reference. Use the original clock for both comparisons and keep the fixed window separate. Check the consumer histories, especially normalization of the hourly pass file. Measure memory and CPU on a long profile before expanding coverage. Historical standard remains a paired diagnostic.
