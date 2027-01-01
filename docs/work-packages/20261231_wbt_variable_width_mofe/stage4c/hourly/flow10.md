# Adaptive ten-minute water exchange with one extra hour

1 January 2027 · Blackwood Creek · 1980–2025 · Forest-RS `6c29f5d4` and experimental builds · [Interactive report](flow10.html) · [Work package](../../package.md)

**Decision on 1 January 2027.** The [production closeout](closeout.md) adopts adaptive ten minutes for variable widths and hourly exchange for equal widths. It supersedes the proposed five-minute follow-up below.

**Original trial recommendation.** Use adaptive ten minutes as the starting point for the next mapped trial. It captured 94.28% of the 30-second reference deposition at about 2% more CPU than mapped production, which captured 77.10%. Adaptive five minutes captured 97.38% and tracked annual peak timing more closely. First test whether short periods at five minutes can recover the large storm differences on 350. Keep production unchanged while the timing and watershed cost remain under review.

## Cost against rectangular hourly production

Each entry gives summed wall seconds / summed CPU seconds / maximum MiB per worker for five complete 46-year histories. The last column divides mapped CPU by the same rectangular production baseline in every row.

| Water schedule | Mapped | Rectangular | Mapped / rect. production |
|---|---:|---:|---:|
| Production hourly exchange | 147.60 / 147.14 / 100.52 | 87.02 / 86.45 / 79.70 | 1.70× |
| Adaptive 10 min + 1 h | 150.32 / 150.04 / 100.50 | 86.07 / 85.63 / 79.47 | 1.74× |
| Adaptive 10 min with twelve soil steps throughout | 160.53 / 160.11 / 100.17 | 91.32 / 91.19 / 78.80 | 1.85× |
| Fixed 10 min | 172.54 / 171.91 / 100.62 | 94.47 / 94.36 / 79.09 | 1.99× |
| Adaptive 5 min + 1 h | 207.14 / 206.79 / 99.75 | 110.26 / 109.87 / 79.16 | 2.39× |

Mapped adaptive ten minutes used 12.7% less CPU than fixed ten minutes and 27.4% less than adaptive five minutes. Its two CPU totals were 150.43 and 149.64 s, compared with 149.61 and 144.67 s for mapped production. Small differences should be interpreted in light of that run variation. The ratio with adaptive ten minutes on both geometries was 1.75×. Both comparisons exceed the [1.50× target](../attribution/README.md).

## How closely did switching reproduce fixed ten-minute exchange?

Adaptive ten minutes captured 99.81% of the fixed-ten deposition on mapped widths with 0.12% excess. It refined 21.55% of hours. Rectangles refined 15.62% of hours. The two ten-minute schedules differed more in flood timing. Against the 30-second calculation, the hour of the annual maximum shifted in 31 of 230 mapped profile-years with adaptive ten minutes, 19 with fixed ten minutes and seven with adaptive five minutes.

| Schedule | Mapped capture | Excess | Daily delivery gap | Daily peak gap | Rectangular capture |
|---|---:|---:|---:|---:|---:|
| Production hourly exchange | 77.10% | 8.06% | 5.97% | 3.96% | 70.29% |
| Adaptive 10 min + 1 h | 94.28% | 3.25% | 2.20% | 2.25% | 87.88% |
| Fixed 10 min | 94.29% | 3.32% | 1.88% | 1.76% | 87.98% |
| Adaptive 5 min + 1 h | 97.38% | 2.05% | 1.01% | 0.95% | 94.83% |

All percentages in this table use the continuous 30-second histories. Excess and the two gap columns apply to mapped widths. For each hillslope-day sum gross deposition over the entire slope. Capture credits up to that day's reference mass. Count the rest as missed or excess. Divide each sum by total reference deposition. Internal shifts in location carry no penalty. The outlet and peak gaps use absolute differences per day, normalized by the sum of reference daily totals or peaks. Peak means the largest hourly mean discharge.

### Three storms on mapped 350

Three days accounted for 5,610 of 11,726 kg missed across all mapped profiles. The table gives whole-hillslope deposition in kg.

| Date | Adaptive 10 min | Fixed 10 min | Adaptive 5 min | Fixed 30 s |
|---|---:|---:|---:|---:|
| 8 November 2002 | 2,177 | 2,164 | 3,789 | 4,369 |
| 1 December 2005 | 1,102 | 1,101 | 2,666 | 3,300 |
| 30 December 2022 | 1,440 | 1,433 | 1,526 | 2,661 |

Moving to five minutes helped substantially on the first two days. On the last day both adaptive schedules missed over a tonne. In contrast, on 13 October 2009 adaptive ten minutes deposited 3,898 kg and delivered zero, close to the 30-second calculation of 3,747 kg and zero. Production delivered 5,011 kg that day.

| Mapped profile | Hours refined | Capture | Excess | Mean annual change in delivery, kg/year |
|---|---:|---:|---:|---:|
| 350 | 25.04% | 91.70% | 2.77% | +91.08 |
| 547 | 22.51% | 96.09% | 2.03% | +14.92 |
| 548 | 17.39% | 97.10% | 3.21% | +1.08 |
| 549 | 20.69% | 92.87% | 14.00% | −135.89 |
| 581 | 22.10% | 98.43% | 3.01% | +57.30 |

Opposing changes in delivery leave a net +28.49 kg/year across the five mapped profiles against 30 seconds. Summing the absolute differences for each profile and year before averaging gives 481.83 kg/year. The largest annual difference was +2,270 kg on 350 in 2002. The signed changes for outlet classes 1 through 5 averaged +0.79, +6.36, +9.04, +14.63 and −2.33 kg/year. Total surface discharge changed by +0.011%. These numerical comparisons cannot establish which schedule best predicts field deposition.

## What the experiment changes

All ten Blackwood histories ran from 1 January 1980 through 31 December 2025 with identical archived forcing, management and soils for each profile. Each schedule evolves its own soil, surface and vegetation state. Both geometries retain the 2 m target spacing, hourly erosion, next-hour soil return and hourly reporting.

- Production routes the surface every ten minutes, exchanges with soil hourly and takes eight internal D6 steps per hour.
- Adaptive ten minutes keeps ten-minute surface routing throughout. All elements exchange every ten minutes if any element has rising local net liquid input or increased direct outflow in the preceding completed hour. The following hour also refines. Other hours exchange once. The comparison restarts at zero at midnight, as in the [five-minute trial](flow5.md).
- D6 takes twelve internal steps in refined hours and eight otherwise. It rechecks the integration condition on adjacent soil layers when that interval changes. A separate trial kept twelve internal steps throughout. Across all mapped histories those two versions differed in total deposition by 0.17 kg and in total outlet delivery by 0.21 kg. Neither internal step count resolved the three storm gaps.
- The five-minute comparison uses the same trigger and extra hour, with ten minutes as its base interval. Both surface routing and exchange change together in that comparison. Fixed ten minutes uses twelve internal D6 steps per hour. The 30-second reference exchanges on every 30-second step.

## Evidence and reproduction

The timing runs used the archived production executable and release builds in scratch on the same dual Xeon E5-2697 v2 host, one worker per profile. Main schedules ran twice in varied order on CPUs 0–9 and 12–21. The constant twelve-step control ran once. All runs requested the same outputs. We reused the archived daily and hourly physical results for production, fixed ten minutes, adaptive five minutes and 30 seconds. The three retimed comparators matched their archived files. All five water ledgers passed. We checked daily sediment closure, five particle classes in the pass file, surface volume and bottom drainage. Forcing the adaptive build to use production or fixed ten-minute exchange reproduced all 200 control files.

From a fresh extraction of the study-host archive `/home/workdir/scratch/blackwood-flow10.UmVSintq/flow10.tar.gz`, run `bash reproduce.sh /home/workdir/wepp-forest-rs` using the project Python environment, cached Cargo dependencies and CPUs 0–23. The archive includes the frozen reference rows, decks, patches, comparison scripts and measured evidence. The archived 30-second run is described in the [preceding experiment](flow5.md).

The CSV keys are `stock` for timed production, `hour` for its checked equivalent, `hold10` for adaptive ten minutes, `same12` for the constant twelve-step control, `ten` for fixed ten minutes, `hold5` for adaptive five minutes and `fine` for 30 seconds.

[Profile totals](flow10/fine_totals.csv) · [Annual results and classes](flow10/fine_annual.csv) · [Largest daily gaps](flow10/fine_largest.csv) · [Selected events](flow10/fine_examples.csv) · [Against fixed ten minutes](flow10/ten_totals.csv) · [Against adaptive five minutes](flow10/hold5_totals.csv) · [Timing](flow10/timing.csv) · [Water checks](flow10/balance.csv) · [Sediment checks](flow10/checks.csv) · [Fixed controls](flow10/controls.csv) · [Output hashes](flow10/parity.csv)
