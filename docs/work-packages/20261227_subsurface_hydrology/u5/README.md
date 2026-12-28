# U5 · Reproducing hourly hillslope histories

28 December 2026 UTC · [Methods and offline replay](methods.md) · [Live exchanges](../u4/README.md) · [Campaign](../package.md#current-handoff) · [Coupling roadmap](../coupling.md#execution-sequence)

**Hourly parity passed on both paths. Long-profile cost still limits expansion.** I recommend testing exchange spacing on the seven controls with the fixed forcing window throughout U6. Keep the original clock for replay. Before committing to all 75 hills, profile where the long runs spend memory and CPU. U6 awaits operator review.

## Which histories match?

We compared the extracted surface to each distributed driver on its own inputs and original clock. All five field hills and two 80 m planes ran from January 1980 through 2003 at Cedar and 2025 at Blackwood. The [35 new runs and 21 archived histories](sources.csv) include seven shipped standard controls and a separate one-year resource test. Production source, defaults, thermal ordering and calibration stayed fixed.

| Original-clock comparison | Matched files | Matched hill-days | Matched hourly bins |
| --- | ---: | ---: | ---: |
| Shipped distributed at `59eea6c3` against the extracted wave with its original soil law | 77/77 | 93,506 | 2,244,144 |
| Archived D6 against the U4 surface and synchronized drainage | 77/77 | 93,506 | 2,244,144 |
| Repeat runs on Blackwood 101 and Cedar 381 across the two paths | 33/33 | 42,370 | 1,016,880 |
| Blackwood 581, 1980 only, both comparisons | 22/22 | 732 | 17,568 |

All files matched byte for byte. There is no first discrepancy within either original-clock pair. The [parity checks](parity.csv) include pass files, water balances, peaks and other generated reports. U5 reused the complete U4 integrated runs after regenerating and checking their nine result tables. Independent runs repeated Blackwood 101 on both paths and Cedar 381 on D6. The largest absolute daily whole-hill residual across distributed runs was 4.51 × 10⁻¹¹ m³ and the largest absolute signed drift over a history was 1.54 × 10⁻⁹ m³.

On 21 selected dates, the shipped wave also reproduced 156,744 infiltration postings, 15,663,160 retained hydraulic steps, 9,404,640 minute bins and 3,802,104 event rows. The intact routine used recorded soil replies for these checks, so only one call could debit water. See [consumer counts](consumers.csv) and the [integrated interface checks](../u4/README.md#water-accounting).

## Does the fixed forcing window change the result?

The [U3 pulse tests](../u3/README.md) found that a later arrival could shorten the rain horizon used in an earlier hydraulic speed calculation. The fixed window removes that dependency. Here we changed only that timing treatment within each path and let water and soil states evolve. All [traced local supply bins](forcing.csv) stayed equal. The largest absolute difference in **mean annual surface export** was 0.000647 mm/yr on the shipped path and 0.000193 mm/yr in D6. Corresponding maxima for total delivery were below 0.000003 mm/yr. See [annual means](years.csv) and [daily and cumulative changes](changes.csv).

| Largest absolute change, fixed versus original | Shipped soil | Integrated D6 |
| --- | ---: | ---: |
| Hourly field surface export (mm) | 0.010748 | 0.002531 |
| Daily field surface export (mm) | 0.009909 | 0.001168 |
| Hourly Cedar plane surface export (mm) | 0.000632 | 0.000327 |
| Hourly Blackwood plane surface export (mm) | 0.000202 | 0.000092 |
| Days with a different peak hour among shared wet days | 15 / 2,443 | 0 / 2,734 |

**The peak hour can be misleading.** On February 20, 1982 the shipped Cedar plane's maximum moved from hour 3 to hour 11. Both hours delivered 3.299445 mm to six decimal places. Across all 14 Cedar shifts the competing bins differed by at most 3.24 × 10⁻¹³ mm within a run. The volume-weighted center of the hourly distribution moved by at most 0.233 s. That statistic measures the similarity of the two distributions. It does not give the model subsecond accuracy.

The remaining [shift](shifts.csv) occurred on Blackwood 561 on June 2, 2006. Hour 23 narrowly exceeded hour 22 under the original rule. The order reversed under the fixed window. The [center of volume](timing.csv) moved 3.10 s earlier and daily surface water changed from 0.000621 to 0.000655 mm. On [June 9, 2019](wet_days.csv) the fixed window produced 0.000223 mm on a previously dry day. Neither path lost a wet day.

The [largest hourly difference](dates.csv) occurred on Blackwood 561 on January 15, 1998. Hour 22 fell from 6.416810 to 6.406062 mm with the shipped soil. On the Cedar plane the largest daily delivery change was +0.021391 mm on December 10, 1994, entirely in lateral export. Closing soil stock fell by 0.021329 mm. The smaller surface differences can propagate through storage.

### Reporting versus water movement

On Blackwood 101, January 1, 1997, the first changed shipped hourly pass value was in hour 6. The accepted surface export was identical at 0.180009146291 mm, all return. The two pass values differed by about 6 × 10⁻¹⁷ mm. The first physical difference at the toe was in hour 7, when direct export fell from 1.182972 to 1.182162 mm. The [integrated reference](../u4/README.md#blackwood-101--finding-the-first-physical-change) had the analogous distinction in hours 9 and 10.

The writer rescales hourly fractions to the rounded daily pass volume. Reconstructing those fractions from [accepted shipped bins](toe.csv) reproduced the written values within 1.07 × 10⁻¹⁴ mm on the traced dates. Keep the accepted time series for causality checks.

## What the controls tell us

These are [selected event budgets](events.csv) from the original clocks, with the unmodified standard model alongside. Surface and lateral depths are mm over the whole hill. Peak is the largest combined surface bin in mm/h. Total delivery includes baseflow.

| Event and path | Surface | Lateral | Delivery | Peak | Hour |
| --- | ---: | ---: | ---: | ---: | ---: |
| Blackwood 101 · Jan 2, 1997 · standard | 54.485 | 86.346 | 140.848 | 8.834 | 5 |
| Shipped distributed | 46.193 | 86.346 | 132.555 | 4.729 | 2 |
| Integrated D6 | 27.767 | 85.794 | 113.577 | 3.665 | 5 |
| Cedar plane · Oct 27, 1994 · standard | 0 | 1.460 | 2.312 | 0 | — |
| Shipped distributed | 0.888 | 1.214 | 2.953 | 0.471 | 3 |
| Integrated D6 | 0 | 2.507 | 2.948 | 0 | — |
| Cedar plane · Feb 24, 1999 · standard | 22.354 | 9.093 | 32.592 | 5.305 | 2 |
| Shipped distributed | 20.081 | 9.093 | 30.319 | 4.251 | 2 |
| Integrated D6 | 21.174 | 8.708 | 31.028 | 6.184 | 2 |

On October 27 the two distributed totals agree within 0.005 mm, yet D6 produces zero surface export. On January 2 the two distributed Blackwood profiles already differ by 21.61 mm in preceding soil storage. These are substantial differences between model histories. Reproducing each reference isolates the adapter's effect. Attribution across paths requires separate controls for soil preparation, drainage, surface spacing and thermal treatment. No watershed, observational or sediment qualification follows from this replay.

## Long-profile cost

The [Blackwood 581 pilot](pilot.csv) ran the first 366 days on 300 columns over 298.2 m. All four processes completed under the local 16 GiB address-space and 900 CPU-second limits. Both pairs reproduced their January 13 peak in hour 15, at 29.938 mm/h with the shipped soil and 27.585 mm/h in D6.

| Process | CPU seconds | Peak resident GiB |
| --- | ---: | ---: |
| Shipped reference | 262.68 | 2.47 |
| Shipped with extracted wave and diagnostics | 282.65 | 2.72 |
| Paired D6 reference | 313.66 | 7.81 |
| Integrated U4 with diagnostics | 362.49 | 7.64 |

The integrated extraction checked 2,635,200 cell-hours and counted 483,614,513 hydraulic advances. Its CPU cost was 15.6% higher in this single comparison. Both integrated drivers retain the day's surface history for downstream consumers. Peak resident memory was already high in the reference. The [process measurements](resources.csv) include instrumentation and concurrent load. They cannot assign the peak to a particular allocation or predict the worst year of a 46-year run.

**Next decision.** Keep hourly exchange as the baseline. For U6 compare 3,600, 1,800, 900 and 450 s on the seven controls with the same forcing window, 450 s drainage and day-prepared frost. Add the same surface step cuts to hourly-feedback controls. Compare volumes, first return and center of volume alongside peaks. Before wider runs, measure retained step counts, arrivals and allocated history bytes by day and consumer on 581. The one-year pilot alone cannot justify full-panel concurrency or adoption.
