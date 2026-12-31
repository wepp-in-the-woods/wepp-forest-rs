# U1–U2 · Winter release, return flow and the surface clock

27 December 2026 UTC · [Interactive replay](../d6/lateral-flow.html#winter-clock) · [Methods and ownership](methods.md) · [Campaign](../package.md#current-handoff) · [Coupling roadmap](../coupling.md)

**Historical U2 recommendation.** See the [subsequent surface replay](../u3/README.md) for the U3 decision. Preserve the distributed winter schedule. Calculate local supply once from the release and canopy stores, before considering arrivals. A second timing issue affects individual surface steps. I recommend keeping the existing wave for the first U3 parity check, then testing the fixed forcing window separately before connecting a new scheduler. The change to the speed bound has only been tested on isolated wave calls.

## What changed first

The original standard calculation decides which local winter clock to use after seeing a whole day's upstream surface volume. Zero resets the connected melt profile in `Transfer::disaggregate`. With no upstream length, `Partition::new` allocates water using the fitted storm. Positive upstream volume retains the connection and the standard driver uses `Partition::melt` with the cell's own hourly winter release. The difference can appear before the water arrives.

At **Blackwood 101 on January 2, 1997**, both historical fallback replays matched their archive, including 11 output files each and all trial traces. Both took the same first 12 passes. On pass 13 the local fallback excluded cell 16 from reconstruction, while the other excluded the entire hill. In the local case the predicted return at 16 changed from zero to 6.307 mm for pass 14. Cell 17's first-hour intake jumped from 4.162 to 17.906 mm. Another cycle required excluding cell 17. The final accepted local solution had **no direct storm flow** across the face and received its first return of 1.743 mm in **hour 7**. Under the whole-hill fallback cell 16 supplied no return.

The two masks also change hydraulic fluxes. Cell 16's first-hour incoming lateral depth was 72.222 versus 71.407 mm, so the mask comparison alone cannot isolate a timing error. The [fixed allocation test](standard_pulses.csv) held the morning and daily local FIN fixed. Even the smallest positive binary32 return in hour 24, 1.4013 × 10⁻⁴⁵ m after conversion, moved cell 17's first-hour intake by 13.744 mm. Across 126 cases the largest earlier intake change under the revised allocation was 0.00000186 mm. Its local source vector was identical. The remaining intake difference came from binary32 daily volume fitting. Standard still fits a whole day.

[Passes and decisions](iterations.csv) · [Opening and prepared snow, frost and soil states](snapshots.txt) · [State hashes](states.csv) · [Canopy stores](canopy.csv) · [Hourly ledger](ledger.csv)

## The same day and the preceding 17 years

Cell 17 released 97.8531 mm. The canopy held 0.2738 mm on entry and 0.8372 mm after interception. Net supply was 97.2897 mm. The proposed rule charges the effective loss to the earliest wet minutes. The first hour released 18.0094 mm and supplied 17.4461 mm. The earlier [D6 proportional timing experiment](../d6_group/clock.csv) spread that debit across wet hours. Its 8.791 mm/h peak belongs to that separate experiment.

| January 2 standard experiment | Opening liquid at 17, mm | Hour 1 local intake, mm | Passes | Hill surface export, mm | Peak, mm/h |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original, two local exclusions | 511.454 | 17.906 | 39 | 32.007 | 5.685 |
| Original, whole hill excluded | 511.454 | 4.162 | 16 | 28.891 | 3.122 |
| New supply for one day, same two exclusions | 511.454 | 17.446 | 15 | 36.646 | 8.841 |
| New supply for one day, whole hill excluded | 511.454 | 17.446 | 14 | 35.775 | 8.776 |
| New supply for one day, no exclusions | 511.454 | 17.446 | 16 | 36.588 | 8.841 |
| New supply since 1980, no exclusions that day | 498.567 | 17.446 | 15 | 28.760 | 5.496 |

The same-day fallback peak gap fell from **2.563 to 0.065 mm/h**. Every peak in the table occurred in hour 5. Each prescribed day started with byte-identical logged states in cells 16–18 and exact prior daily outputs. The largest hourly soil residual over all 26 cells and six accepted days was 0.0000302 mm. The largest absolute signed sum over one day was 0.0000367 m³. All interior return predictions matched at acceptance.

The first historical change on this hill occurred on **January 8, 1980, hour 15**. Cell 1 intake rose from 0.07176 to 0.16409 mm. The same increment appeared in closing liquid. The first changed toe surface bin came much later, on January 1, 1997, hour 9, from zero to 1.936 mm. Over January 1 the new standard schedule increased surface export from 4.896 to 15.140 mm and lateral export from 67.985 to 76.670 mm. Mean closing soil water fell by 18.012 mm. That different opening state matters on January 2.

**Distributed is the primary reference.** On January 2 the hill exported 27.767 mm at the surface with a 3.665 mm/h peak. At cell 17 in hour 4 distributed net local supply was 17.793 mm and accepted infiltration was 14.020 mm. The surface can retain or route the difference. Source independence does not require identical intake with different stocks or runon.

[Matched days and costs](switch.csv) · [48-hour toe hydrograph](hydrograph.csv) · [Distributed cell histories](distributed.csv) · [First changes from initialization](first_hour.csv) · [First and largest toe changes](departures.csv)

## A second timing effect inside a minute

At 3,599 s a pulse arrived one second before hour close. In the unmodified D6 wave, the advance beginning at 3,540 s in cell 16 ended at 3,567.979 s without a pulse and 3,568.215 s with one. The pulse had yet to arrive. The driver shortened the segment to the next event. The speed calculation used the rain remaining in that shorter segment to select the first step. Thus the trial history changed within the source minute. Every completed earlier minute and hour was identical.

| Fixed-state diagnostic | Existing D6 | Fixed forcing window |
| --- | ---: | ---: |
| Cases with changed local supply / 3,528 | 0 | 0 |
| Cases with changed steps before the pulse | 360 | 0 |
| Changes before the pulse at a matched split time | 0 | 0 |
| Positive midnight transfers accepted once next day | 432 | 432 |
| Largest hourly export change at the smallest pulse, mm | 0.002309 | 0.002211 |
| Largest absolute surface balance residual, m³ | 2.28 × 10⁻¹³ or less | 2.28 × 10⁻¹³ or less |

All 360 changes occurred at 3,599 s. The [fixed-window diagnostic](horizon.py) estimated the speed bound from the full remaining forcing window while still ending the current advance by the instant of arrival. It preserved every previously completed step, including strip intake and departure. This is a numerical experiment using recorded soil replies. Its passive instrumentation reproduced all 11 historical output files.

**An arrival can still split an open step.** At zero, the real producer sends no queue item and all zero cases matched. Deliberately inserting an empty item changed at least one water result in 66 of 504 zero cases under each calculation. The largest tiny-pulse effect was on a receiver with zero room. Giving the control the same empty timestamp reproduced that effect. Across the matrix the biggest remaining tiny-pulse difference with matched timestamps was 2.81 × 10⁻⁴² mm or less. Keep the zero-volume guarantee at dispatch. Do not introduce a minimum runoff depth. Review whether to accept this open-step sensitivity before changing a coupled run.

[Probe inputs](wave_states.txt) · [Source and energy cases](sources.csv) · [Pulse matrix](pulses.csv) · [First changed step](minute.csv) · [Builds and costs](probe_runs.csv) · [Calculation and limits](methods.md#tests)

## Complete paired histories

All 77 distributed files matched the archive. Every distributed winter day also passed an independent check of the local 24-bin schedule. Standard retains the experimental daily return iteration. A cycle day means at least one repeated vector forced a local reconstruction exclusion before acceptance. The peak is the largest hourly surface export in the evaluation period. Cycle counts include spin-up.

| Profile | Peak distributed | Peak prior standard | Peak new standard | Cycle days prior → new | Dates shared |
| --- | ---: | ---: | ---: | ---: | ---: |
| Blackwood 101 | 3.665 | 5.685 | 5.496 | 1 → 0 | 0 |
| Blackwood 161 | 37.437 | 28.441 | 34.028 | 5 → 2 | 0 |
| Blackwood 561 | 47.219 | 36.197 | 45.601 | 98 → 109 | 30 |
| Blackwood plane | 7.857 | 7.875 | 8.186 | 3 → 0 | 0 |
| Cedar 381 | 0 | 0 | 0 | 0 → 0 | 0 |
| Cedar 681 | 0 | 0 | 0 | 0 → 0 | 0 |
| Cedar plane | 19.263 | 22.279 | 22.256 | 104 → 66 | 6 |

Peak rates are in mm/h. Maxima need not fall on the same day. The standard histories went from 211 to 177 profile-days with cycles. Only 36 dates on matching profiles persisted, 175 disappeared and 141 appeared. The new histories needed 204 local restarts in total. Blackwood 561 required up to 184 passes on a day counting restarts. The largest absolute change in mean annual delivery over all profiles was 0.385 mm/year. The change in the daily peak on January 8, 2017 at Blackwood 561 was +17.924 mm/h.

On Blackwood 561 the change moved the peak hour on 274 of 632 shared runoff days. Just 30 cycle dates persisted. The two remaining dates on 161 were both new. The maximum mismatch inside a rejected trial on 561 shrank substantially, while the number of affected days increased. A small trial mismatch cannot be treated as convergence. No run accepted mismatched returns, relaxed the iteration cap or selected the whole-hill fallback for the new history.

On the Cedar plane, October 27, 1994 delivered 120.6 mm of rain and no surface export in all three calculations. The warm November 25, 1999 control produced 1.207 mm of distributed surface export and 2.595 → 2.597 mm under standard. On March 2, 1997 the distributed peak was 0.755 mm/h in hour 1. Both standard peaks came in hour 12, at 0.555 → 0.598 mm/h. The largest daily peak change on the Cedar plane was +0.743 mm/h on January 25, 2002. Local forcing independence leaves important hydraulic timing differences.

**Balance and runtime.** The largest daily hill residual was 3.61 × 10⁻¹² mm for distributed and 0.001232 mm for standard. The largest full-period drift by absolute magnitude was +2.81 × 10⁻¹⁰ mm and +0.1204 mm respectively, both at Cedar 381. The seven distributed histories consumed 2,187 CPU seconds with up to 1,058,340 KiB resident memory per process. The seven standard histories consumed 3,448 CPU seconds with up to 226,528 KiB. The iterative Cedar plane alone took 2,571 CPU seconds. These are instrumented costs.

[Run identities, mean fluxes, balances and costs](runs.csv) · [Control dates](controls_daily.csv) · [Daily changes and total flux differences](differences.csv) · [Cycle dates](cycle_days.csv) · [Every restart](cycles.csv)

## Physical and reporting boundaries

All [18 field layouts](mapping.csv) preserved the original physical cells when reporting shares alone changed. The earlier per-reach mapper moved cells in ten layouts. Reaggregating the original standard histories through exact overlaps changed daily ET volumes by at most 8.53 × 10⁻¹⁴ m³ and soil water by at most 1.37 × 10⁻¹² m³. The [identity tests](contacts.csv) kept distinct real vegetation and soil records on either side of synthetic boundaries. The [970 ↔ 380 mm contact replay](../d6_group/interface.csv) reproduced the archived credit checks byte for byte. Running a new scheduler on mixed management, checking frozen transitions and qualifying reporting consumers remain open.

These are controlled hillslope experiments. They establish the timing mechanism and its numerical consequences. They do not test outlet accuracy, sediment, disturbance response, thermal synchronization or a new production solver. D6 stays open. The [U3 replay](../u3/README.md) followed this review.
