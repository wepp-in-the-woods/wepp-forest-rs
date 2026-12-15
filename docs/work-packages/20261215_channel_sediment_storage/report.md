# Blackwood and South Fork Bull Run sediment storage trial

**Initial unit-coefficient comparison.** The [subsequent joint study](calibration/README.md) uses storage by default on paired hourly passes. Here “hourly” refers to the older ten-section comparator at fa2d8a37. The experimental storage model conserves sediment and distinguishes new erosion from returning deposits. It removes most coarse material from transport and performs poorly on Blackwood events. Its 17 later event predictions were all below half the observed mass. It reduced sediment outside those events from 5,250 to 529 tonnes, compared with 831 tonnes measured. Moving less sediment on quiet days also reduced export in floods.

![Blackwood observed-event ratios, hillslope material exported and retained by class, and two equal-export cases with different stocks](storage.png)

## Hold water and hillslope supply fixed

These are sensitivity tests on previously used gauges, with no new calibration. Blackwood uses the [five forest assignments](../20261215_blackwood_sources/forest/README.md), corrected Bieger widths, 19 Pa critical shear and K = 10⁻⁶. The run routes 586 paired hourly HBP 2.1 histories through 306 reaches from 1980 through 1992. South Fork Bull Run uses the [existing transfer deck](../20261215_channel_armoring/package.md), 783 passes, 378 reaches, 160 Pa and K = 10⁻⁶ from 1980 through 1986. Combined discharge includes runoff, lateral drainage and groundwater throughout. No precipitation scaling or channel transmission loss was applied.

The [scores](scores.csv) use the later gauge windows. One event counts as a hit when total simulated export falls between 50% and 150% of measured suspended sediment, inclusive. This comparison cannot distinguish bed load from suspended load. Outside means all remaining scored days. Unmatched counts use each run's own simulated threshold crossings with the same one-day padding and merging used for the gauge. A window must miss every observed event to qualify. Separate [fixed-window totals](events.csv) use the original daily model's unmatched dates for all runs.

| Watershed and treatment | Hits | During events (t) | Outside (t) | Unmatched windows |
| --- | ---: | ---: | ---: | ---: |
| Blackwood gauge | — | 6,654.5 | 831.2 | — |
| Daily | 8/17 | 1,370.6 | 5,250.4 | 8 |
| Hourly sediment inputs on 600 s grid | 10/17 | 1,601.4 | 7,208.4 | 7 |
| Storage | 0/17 | 270.6 | 529.0 | 8 |
| Storage with only capacity and dry deposition | 10/17 | 1,749.7 | 8,209.3 | 10 |
| Storage with class budgets | 2/17 | 552.7 | 2,410.5 | 10 |
| Bull Run gauge | — | 1,769.8 | 342.5 | — |
| Daily | 6/15 | 518.3 | 343.8 | 7 |
| Hourly sediment inputs on 600 s grid | 3/15 | 710.2 | 678.4 | 7 |
| Storage | 5/15 | 295.7 | 137.7 | 2 |

The existing hourly solver picked up two Blackwood hits relative to daily routing and added 1,958 t outside observed events. With K disabled, outside export differed by just 4.9 t between those solvers. The increase therefore depends on channel erosion. Neither treatment reproduced the two largest floods.

### Where the sediment went

The [Blackwood budget](budgets.csv) closes over all 4,749 days. Hillslopes supplied 4,667.76 t and fresh channel erosion supplied 1,667.47 t. The outlet exported 2,648.49 t and the bed retained 3,686.73 t. Of the hillslope input, **34.13%** reached the outlet. The remainder accumulated mostly as sand (2,099.23 t) and large aggregates (974.12 t). Only 1.13 t of hillslope clay, silt and small aggregates remained. Class numbers follow the existing soil-derived slots. A class can have different particle properties in different reaches.

Gross deposition was 24,079.48 t and gross release was 20,392.75 t. These transfers can count the same mass many times. Only **604.07 t of the outlet export** (22.8%) had passed through bed storage. That includes 196.88 t originally delivered from hillslopes and 407.20 t originally eroded from the channel. Adding each release to new supply would multiply the effective sediment source.

The first six years built 2,650.57 t of stock before Blackwood scoring began on 1 January 1986. The [annual totals](annual.csv) show 910.44 t of net accumulation in wet 1982 and another 28.61 t in dry 1987. The geometry stayed erodible during both periods. The modeled stock kept growing during the scored period. No field inventory was available to validate the magnitude or trend.

### Where storage accumulates

The [306 reach budgets](reaches.csv) show accumulation across [all four stream orders](orders.csv). Only local supply, fresh erosion, gross exchanges and final stocks are additive across reaches. Summing reach exports would count grains repeatedly.

| Strahler order | Reaches | Fresh erosion (t) | Final hillslope stock (t) | Final channel-origin stock (t) |
| --- | ---: | ---: | ---: | ---: |
| 1 | 158 | 143.5 | 1,219.5 | 0.01 |
| 2 | 70 | 213.1 | 447.7 | 46.4 |
| 3 | 33 | 365.2 | 678.8 | 138.2 |
| 4 | 45 | 945.7 | 728.5 | 427.7 |

A [bed thickness check](footprint.csv) exposes a limitation of this trial. Divide the closing mass by mapped bed width times length and by the DCAP substrate density of 96 lb/ft³. This gives 32.3 mm over the whole mapped area and a median of 11.7 mm per reach. The most extreme reach is **element 600**, a third-order confluence fed by elements 595–597 and hillslope 562. It is 30 m long and 1 m wide in the slope file. It retains 107.67 t, of which 107.65 t came from hillslopes, equivalent to **2.33 m** at that density. The actual density and extent of a deposit are unknown. This is a scale check only. Stored sediment has no feedback on the hydraulic section in this trial. Check element 600 before accepting a long-term inventory or introducing a calibration parameter.

### The flood and spring tradeoff

| Blackwood window | Gauge (t) | Daily (t) | Hourly (t) | Storage (t) | Previously stored part of storage-mode export (t) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 13–22 February 1986 | 2,373.8 | 289.0 | 309.1 | 81.3 | 6.9 |
| 6–11 March 1986 | 2,853.9 | 154.5 | 166.4 | 48.8 | 5.6 |
| 3–6 March 1991 | 103.8 | 76.8 | 81.1 | 19.9 | 0.5 |
| 27 May–17 June 1991, originally unmatched | 57.0 | 321.7 | 400.8 | 35.9 | 10.7 |

The eight original unmatched windows together fell from 749.7 to 118.0 t, close to the 107.3 t observed. The aggregate hides large errors. On 22–24 October 1989 storage still exported 22.1 t against 3.5 t measured. On 6–16 April 1990 it exported only 9.1 t against 29.2 t. March 1991 lost a successful prediction. No change here corrected the missed 1986 floods.

### What the controls isolate

* **Disable K.** Zero K removes both release and fresh erosion in the experimental mode. The existing daily reference delivers 99.99986% of the hillslope input. The existing hourly solver delivers 99.85057%, depositing 6.975 t over 13 years with effectively zero dry deposition. The storage mode delivers 29.92%. With K restored, the independently tracked hillslope delivery rises to 34.13%. This test separates an immobile bed from a mobile bed.
* **Switch off settling below capacity.** Keep the single section, shared budget and Yalin cap. Only overload and dry arrivals can settle. Just 4.35 t remains after 13 years. Event hits climb to ten while export outside observed events rises to nearly ten times measured. This control isolates the added settling rule within the same geometry. A direct comparison to the ten-segment solver also includes a change in geometry and erosion calculation.
* **Halve the step.** Split each interval's local input in half and route distinct upstream loads through two 300 s sediment steps at unchanged discharge. Total export increases by 8.14 kg (0.00031%). The largest daily difference is 19.95 kg on 25 October 1982, from 159,245.90 to 159,225.95 kg. Event hits stay at zero. This checks the exchange integration with fixed water.
* **Remove the warm-up stock.** The reset control discards 2,650.57 t at the beginning of 1986 and retains the hydrology and incision history. Later export rises from 799.60 to 816.82 t, with zero hits. The discarded mass is a separate boundary sink in the full-history balance. No reset occurs in the executable.
* **Change the priority of release and incision.** Assign each class its share of the entrainment budget according to the substrate texture. Use each share for loose sediment first, then detach the remainder as fresh material of that class. This prevents coarse deposits from using the entire allowance for fines. It recovers two hits. Compare this with giving all fresh material first priority, then releasing from any unspent allowance. Both scratch controls deliver 8,088.92 t over the full history, with a maximum daily difference of 1.46 × 10⁻¹¹ kg. The first releases 15,085.80 t and ends with 3,553.25 t in the bed. The second releases effectively nothing and ends with 18,639.05 t.

The last pair is an identifiability check. When substrate is deep enough to supply the full budget, each class enters transport at the same total rate under either ordering. The source tags differ. An outlet gauge alone cannot tell which ordering is right. The shared-budget trial lets large aggregates and sand repeatedly consume the allowance available to finer material. Separating class budgets changes the predicted mixture, with appreciable remaining errors in the smaller events.

### Verification and next decision

[Class totals](classes.csv) separate original hillslope and channel contributions and their previously stored subsets. [Largest daily changes](largest.csv) compare each case with daily routing at the same site in kg. On Blackwood, 25 October 1982 falls from 485,708.00 kg daily to 159,245.90 kg with storage. On Bull Run the largest difference occurs on 2 November 1984, from 72,676.56 to 45,899.07 kg. All reported numerical checks use the full-precision CSV values before rounding for display.

The next constraint is independent evidence of bed exchange. A repeat survey of mobile bed thickness and texture before and after a flood, paired with size-resolved outlet samples or a tagged sediment pulse, would discriminate between large turnover and simple accumulation. Before a site calibration, test partial exposure of the deposit and the travel distance of material entering along the sides of a reach. A measured outlet load alone cannot justify a release coefficient.

The model comparison uses Rust fa2d8a371cdccb4abfd1366c36e5608a3b18e50b as its daily reference. The zero-K daily check reproduced the [previous delivery table](../20261215_channel_armoring/flow/delivery.csv) exactly. On the shared-budget storage runs, maximum absolute daily network sediment errors were 4.65 × 10⁻⁹ kg at Blackwood and 9.96 × 10⁻¹⁰ kg at Bull Run. Rebuilding and changing the worker count reproduced both storage runs byte for byte. The workspace suite passed 451 tests with three external-fixture tests ignored.

See the [work package](package.md) for equations, format and reproduction commands.
