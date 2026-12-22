# Why the first wet step can dominate deposition

**Keep mesh selection on hold.** The duration used for sediment exchange
explains much of the erratic deposition under analytical water. After
isolating that effect, the routed water still puts sediment ahead of
the known front. A separate process dominates gross deposition in the
four complete histories. Neither increasing strip count nor caching
individual sediment operations resolves these issues.

[Open the offline comparison](contact.html) · [Protocol](package.md) ·
[Reproduction and data dictionary](methods.md)

## One representable change in arrival time

Use the loaded, compressed 1641 pulse, 40 cells, Courant 0.375. The
[opening state of strip 5](onset.csv) at 6.480687886426224 s has
210.885 g suspended in 10.045 L. Its first outgoing water arrives at
6.821776722553919 s. The step ends at 6.821776722553920 s. The gap is
one representable increment in double precision.

* At zero discharge W06 assigns zero wetted area for settling when
  mobile water remains. With **any positive** discharge and a fixed
  rill width the contact area here is 0.738716 m².
* Spreading that tiny amount across 0.341089 s gives 2.5563 × 10⁻¹⁷ m³/s
  and zero transport capacity. The full step deposits **60.47746 g**
  in this strip. That is 85% of the event's 70.99854 g.
* The same amount over the wet 8.882 × 10⁻¹⁶ s gives 0.00981704 m³/s.
  The 12.993 kg carrying mass exceeds the opening suspension. Nothing
  settles on that step. Even assuming zero capacity throughout this
  brief contact bounds settling by 2.32 × 10⁻¹⁶ kg.

The independent [five-class calculation](settling.csv) gives
0.06047746301893579 kg against 0.06047746301893584 kg in the routine.
Class 4 accounts for 51.640 g alone. This discontinuity is in the
prescribed face experiment. It does not establish that the historical
storm or native Forest encountered this timing coincidence. Nor does
outlet wet time measure the whole strip's actual contact area.

The [clock test](phase.csv) moves **all** aligned shock arrivals on
the constant-speed reach together. Values are total loaded deposition
in grams. Raw computes distance divided by speed independently at
each face. The other clocks use the common time lattice.

| Cells and integration | Raw | One increment early | On tick | One increment late |
|---|---:|---:|---:|---:|
| 40 whole step | 70.999 | 255.781 | 10.768 | 10.768 |
| 40 wet time | 10.768 | 10.768 | 10.768 | 10.768 |
| 160 whole step | 39.107 | 103.747 | 8.352 | 8.352 |
| 160 wet time | 8.352 | 8.352 | 8.352 | 8.352 |

Finite phase effects remain. Moving the carrier clock by one through
seven eighths of a step at 160 cells gives 8.222–8.557 g with wet time.
Do not introduce a small-discharge cutoff. The area and exposure should
follow the water's physical contact with the strip.

## Where the remaining difference occurs

The [event sweep](events.csv) holds face transfers fixed within each
route. Loaded deposition at Courant 0.375 follows below. Capacity uses
one panel per smooth piece. A dash denotes a combination left unrun.

| Receiver | Cells | Whole step, analytical | Wet only, analytical | Capacity, analytical | Capacity, MUSCL |
|---|---:|---:|---:|---:|---:|
| 1641 (g) | 40 | 70.999 | 10.768 | 9.997 | 44.790 |
| 1641 (g) | 80 | 57.638 | 8.840 | 8.776 | 50.791 |
| 1641 (g) | 160 | 39.107 | 8.352 | 8.076 | 51.992 |
| 1641 (g) | 320 | 25.484 | 7.919 | 8.014 | 49.900 |
| 1641 (g) | 640 | 18.981 | — | 7.670 | 45.730 |
| 925 (kg) | 160 | 21.522 | 8.241 | 8.182 | 23.749 |
| 925 (kg) | 640 | 14.387 | — | 7.890 | 17.004 |

At 160 cells on 1641, splitting at critical shear gives 8.336 g.
Splitting also at capacity gives 8.076, 8.138, 8.297 and 8.106 g at
1, 2, 4 and 8 panels. This is nonmonotone. Changing Courant from
0.1875 to 0.75 gives 8.407 to 8.116 g at one panel. Local integration
still matters. These changes are small compared with the route gap.

The [arrival audit](arrival.csv) labels entire carrier intervals after
routing. Early means the interval ends by the analytical arrival at
that face. Exact water deposits zero in those intervals. Here are the
640-cell loaded results with the same capacity test.

| Profile | Water | Early deposit | Other deposit | Detached | Exported | Suspended |
|---|---|---:|---:|---:|---:|---:|
| 1641 (g) | Analytical | 0 | 7.670 | 327.118 | 973.647 | 4.703 |
| 1641 (g) | MUSCL | 37.968 | 7.762 | 315.003 | 923.513 | 4.662 |
| 925 (kg) | Analytical | 0 | 7.890 | 0.20938 | 661.418 | 3.012 |
| 925 (kg) | MUSCL | 9.088 | 7.916 | 0.20855 | 652.252 | 3.063 |

Early deposition amounts to over 99% of the excess in both tests.
This identifies when the gap appears. Removing those deposits would
also change subsequent suspension and detachment. The table cannot
predict that counterfactual.

On 1641 the [source ledger](minerals.csv) shows incoming deposition
rising from 7.565 to 29.782 g and local deposition from 0.105 to
15.948 g. Clear inlet water still gives 0.037 versus 12.990 g.
[Section comparisons](differences.csv) show one detachment activity
change on loaded 1641 and two deposition activity changes on loaded
925. The imposed 672.110 kg load on 925 is a stress test. Its results
cannot be interpreted as measured sediment yield.

## Whole histories have a different dominant process

In W06, a cell with zero remaining mobile volume deposits all available
suspension in its own strip. A later wet step does not draw that
deposited mass back into the suspension. The [observed histories](histories.csv)
group gross deposition in kg by the water update on the same visit.
The middle three columns require zero remaining mobile volume. The last
column counts positive outflow immediately after an observed zero.

| Deck | All | Reinfiltration only | Depression storage only | Both | Wetting |
|---|---:|---:|---:|---:|---:|
| 1641 | 131.60573 | 5.62489 | 90.55766 | 0 | 0.99089 |
| 925 | 0.30299 | 0.28213 | < 10⁻³⁴ | 0 | 0.00077 |
| 1617 | 2.42832 | 0.11395 | 2.14914 | 0.03664 | 0.00823 |
| 1660 | 2.00191 | 0.12781 | 1.70022 | 0.01328 | 0.00635 |

For example, 1641 OFE 3, simulation day 2686, strip 6, step starting
at 1132.155754 s deposits 3.210328 kg with depression capture. This
is a reproducible case for checking the fate of sediment in stored
water. It does not tell us how much should later remobilize. Neither
water loss mechanism is present in the prescribed dry tests.

## P11 work and elapsed time

[Counts](work.csv) show 17,250,141 of 20,853,056 visits on 1617 and
16,449,549 of 20,206,912 on 1660 have zero outflow and no opening
suspension entries. They form 557,387 and 528,247 contiguous runs.
Only 166,240 and 128,416 visits have neither rain nor an incoming
packet. Most empty visits occur during rain. Concentrating on the
rain-free recession would miss most of the work.

In 7,284,019 positive-flow visits the exact per-rill discharge, grade
and width tuple never repeats within a step or at the same strip in
consecutive steps of one hour. At most three source entries coexist.
These measurements give little reason to add a cache for that tuple.

[Paired wall-time ratios](scores.csv) use the [raw runs](times.csv).
All Rust products matched the fixed control byte for byte.

| Deck | Fixed / native | Reuse / native | Ranges / native | Constants / native | Constants / reuse |
|---|---:|---:|---:|---:|---:|
| 1617 | 55.86× | 45.24× | 44.23× | 41.63× | 0.920× |
| 1660 | 54.66× | 44.31× | 45.50× | 44.72× | 1.009× |

The shared host had noisy wall times, especially the last 1617 pair.
Three scored runs on each of two decks do not establish a general
speedup. Every variant misses the [4× per-deck limit](../../requirements/distributed-hydrology-performance.md).
The 2× median target remains open.

## Evidence for toe timing

The [P11 bracket](../20261221_front_exposure/decision.md#toe-return-has-no-identified-delivery-time)
retains 35.145 L at hour close. The same volume released over 1.832 or
3.663 s gives 3.507 or 2.358 Pa against a 3 Pa threshold. None of the
following records resolves that choice.

* [Ries, Kirn and Weiler](https://essd.copernicus.org/articles/12/245/2020/essd-12-245-2020.html)
  report simultaneous surface and subsurface flow, soil moisture and
  water level at one-minute resolution across 132 sprinkling experiments.
* The [LEO tracer experiment](https://agupubs.onlinelibrary.wiley.com/doi/full/10.1029/2020WR028959)
  measures lateral discharge from six sections every minute.
* [Cape Fear](https://www.mdpi.com/2306-5338/4/3/35) samples instruments
  every second but stores five-minute averages.

Retain hour-close posting. Independent evidence would need synchronized
direct and toe discharge, saturation and drain state, with clock and
instrument response fast enough to distinguish the two release durations.
A subsecond controlled experiment could test a delivery law. It cannot
recover the unique history of the synthetic deck.

## Next decisions

1. Test a conservative moving dry front with a within-strip wetted
   length and contact duration derived from routed state. Use the
   analytical arrival only for scoring. Require finite stocks and
   balances, phase stability, no spurious transport ahead of the front
   and refinement of both mineral origins, section activity and outlet
   mass. Include the two dry profiles and the previous wet cutoff.
2. Independently replay a wet–dry–rewet sequence with retained water
   and reinfiltration varied separately. Track where each class and
   source goes before considering any change to deposition or release.
3. Measure water and sediment work during rain on P11. Test skipping
   whole inactive regions at the point where strips are scheduled,
   preserving entry and release times, every transfer and consumer
   products. Compare against fixed 32 on the same grid.
4. Reserve the held sites and A06. No revised mesh, toe clock, release
   rule or production setting follows from these tests.
