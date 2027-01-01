# Blackwood hillslope optimization closeout

1 January 2027 · Forest-RS `1872d074` · [Work package](../../package.md) · [Ten-minute trial](flow10.html) · [Five-minute trial](flow5.html)

**Close the optimization campaign.** Keep hourly soil exchange on rectangular hillslopes. On distributed hillslopes with unequal OFE widths, use adaptive ten-minute exchange with one extra hour. Keep erosion hourly on both. The earlier [solver changes](adoption.md), [sediment screen](deferred.md) and [shear calculation](shear.md) remain in place. No further tuning is scheduled.

## What the executable does

The model compares the OFE widths read from the slope file. Any difference activates the adaptive schedule. The rule applies to all distributed variable-width profiles regardless of their source, soil or discharge. Standard hydrology and single-OFE scheduling are unchanged. No setting or file format changed. **Regenerate variable-width passes from the start of the weather history.**

- Connected surface routing always takes six ten-minute steps per hour. A rise in hourly net liquid supply on any OFE selects that hour and the next for the whole hillslope. A rise in direct outflow measured at hour close selects the next two hours. At midnight the schedule clears and the first comparisons use zero. Stored water and return in transit persist.
- In selected hours, each exchange advances D6 twice for five minutes and updates available pore space. In other hours, D6 takes eight 7.5-minute steps per hourly exchange. Within a day, both geometries reuse prepared soil properties and layer overlaps. The integration test is repeated when step length changes.
- Erosion and tile withdrawal stay hourly. Accumulated return supplies the next OFE uniformly over the following hour. See the [run contract](../../../../run-files/v1/hillslope.md#distributed-hourly-model).

## Why stop here

The [timing study](flow10.md) compared continuous histories for five Blackwood hillslopes. Capture credits the smaller of modeled and reference gross deposition on each hillslope-day, summed and divided by total reference deposition. It ignores shifts along the slope. The 30-second calculation measures numerical sensitivity. It supplies no field observations.

| Mapped schedule | Deposition captured | Excess deposition | Absolute daily outlet gap | Annual peak hour differs |
| --- | ---: | ---: | ---: | ---: |
| Previous hourly | 77.10% | 8.06% | 5.97% | 45 of 230 |
| Adopted adaptive ten minutes | 94.28% | 3.25% | 2.20% | 31 of 230 |
| Fixed ten minutes | 94.29% | 3.32% | 1.88% | 19 of 230 |
| Adaptive five minutes | 97.38% | 2.05% | 1.01% | 7 of 230 |

The ten-minute schedule captured 99.81% of fixed ten-minute deposition while refining 21.55% of hours. In the trial it used 27.4% less mapped CPU than adaptive five minutes. We accept the remaining event sensitivity. Three storms on 350 accounted for 5,610 of 11,726 kg missed against the 30-second reference.

## Release replay

Both builds replayed 1980–2025 from initialization on 350, 547, 548, 549 and 581 in both geometries. We used the same ten decks, weather, requested Parquet and pass outputs, dual Xeon E5-2697 v2 host and one worker per history. Each build ran ten concurrent processes pinned to CPUs 0–9 in the same order. The archived hourly build used the same model source as parent `aa3964ba` (unchanged since `6c29f5d4`). The table gives sums of process elapsed and CPU seconds and maximum resident memory for any one worker. Each row covers five histories.

| Build and geometry | Wall (s) | CPU (s) | Peak RSS (MiB) |
| --- | ---: | ---: | ---: |
| Previous rectangular | 80.56 | 80.50 | 79.46 |
| Adopted rectangular | 74.63 | 74.46 | 79.29 |
| Previous mapped | 142.95 | 142.68 | 100.42 |
| Adopted mapped | 145.52 | 145.30 | 100.47 |

Mapped CPU rose 1.8% and rectangular CPU fell 7.5% in this replay. Small timing differences vary between runs. Mapped CPU was 1.80× the old rectangular total and **1.95× the new rectangular total**. The earlier 1.74× used the trial and its own hourly control. Median wall time was 29.62 s mapped and 14.49 s rectangular. The slowest history took 37.68 s. All five new CPU ratios exceeded 1.50×, ranging from 1.52× on 549 to 2.60× on 350.

**The [watershed CPU gate](../../package.md#computational-gate-before-resuming-blackwood) remains unmet.** It requires at most 1.10× in aggregate and 1.50× for every pair. The five demanding histories do not establish watershed throughput. Keep G2 experimental, H2–H6 deferred and the Blackwood 4c watershed replay and 4d synthesis on hold.

## Physical checks

All 50 rectangular files matched prior production byte for byte. All 50 mapped files matched the selected experimental schedule byte for byte. Each history passed all five water balance checks over 16,802 days. Daily outlet classes were nonnegative and summed to sediment delivery within 10⁻⁸ kg absolute plus 10⁻⁹ relative tolerance. These checks cover the replay decks. The separate 2012 class allocation failure on 549 still needs an independent trace before qualification.

| Mapped hillslope | Prior outlet (kg) | Adopted outlet (kg) | Largest daily change (kg) | Date |
| --- | ---: | ---: | ---: | --- |
| 350 | 585,992 | 554,911 | −5,011 | 2009-10-13 |
| 547 | 291,589 | 281,076 | −617 | 1999-10-27 |
| 548 | 117,692 | 110,241 | −581 | 1982-10-25 |
| 549 | 462,946 | 454,385 | −181 | 2008-10-31 |
| 581 | 99,188 | 100,092 | −570 | 2009-10-13 |

Across the mapped histories, surface export fell by 10,051 m³ and sediment delivery fell by 56,702 kg (3.64%). On 13 October 2009, delivery on 350 fell from 5,011 kg to zero. The [storm comparison](flow10.md#three-storms-on-mapped-350) also found zero delivery at 30 seconds.

[Elapsed time, CPU and RSS](closeout/timing.csv) · [Daily differences and totals by class and water path](closeout/physical.csv) · [Water ledgers](closeout/balance.csv) · [File hashes](closeout/parity.csv) · [Reference and trial results](flow10/fine_totals.csv)

## Reproduction

Extract the study-host archive `/home/workdir/scratch/blackwood-lock.hWN9g6EN/closeout.tar.gz` in an empty directory. Its SHA-256 is `cb6d0385bcbd74a79f335b36ed845766fd9fd3c2af02059d692f80d93e8a8cd3`. Run `bash reproduce.sh /home/workdir/wepp-forest-rs` with the project Python environment, cached Cargo dependencies and CPUs 0–9 available. The script builds both revisions, checks input and output hashes, repeats the daily checks and compares the physical results with the archive. Timing is reported independently. The [trial archive](flow10.md#evidence-and-reproduction) contains the finer reference comparisons.
