# Adaptive five-minute exchange over continuous Blackwood histories

1 January 2027 · Forest-RS `6c29f5d4` and scratch trials · 1980–2025 · [Interactive comparison](flow5.html) · [Work package](../../package.md)

**Keep the extra hour of five-minute exchange as the leading experimental schedule.** On mapped widths it captured 99.984% of fixed five-minute deposition with 0.022% excess, using five-minute steps in 19.45% of hours. It saved 11.2% of fixed-five CPU. The mapped run still cost 36.4% more CPU than production. Keep production unchanged while reviewing the cost and the remaining large events.

The [adaptive ten-minute follow-up](flow10.html) evaluates the cost of returning to hourly exchange between triggers.

## Mapped widths compared with continuous 30-second exchange

| Water schedule | Captured | Excess | Daily outlet gap | Daily peak gap | Hours at 5 min |
|---|---:|---:|---:|---:|---:|
| Production | 77.10% | 8.06% | 5.97% | 3.96% | 0% |
| Fixed 10 min | 94.29% | 3.32% | 1.88% | 1.76% | 0% |
| Adaptive 5 min | 97.28% | 2.05% | 1.04% | 0.96% | 16.54% |
| Adaptive + 1 h | 97.38% | 2.05% | 1.01% | 0.95% | 19.45% |
| Fixed 5 min | 97.37% | 2.04% | 0.97% | 0.92% | 100% |

The extra hour reduced missed deposition against fixed five minutes from 241.55 to 31.60 kg across all five mapped hillslopes. Excess fell from 78.61 to 44.58 kg. It matched the fixed-five annual peak hour in all 460 profile-years. Against 30 seconds the peak hour changed in seven mapped and six rectangular profile-years.

Mapped outlet delivery with the extra hour totaled 1,497,210 kg. Fixed five minutes delivered 1,497,148 kg and the 30-second reference delivered 1,499,395 kg. The net difference from fixed five was +1.35 kg/year across the five hillslopes. Summing the absolute annual differences by hillslope before averaging over years gave 12.89 kg/year. Against 30 seconds the corresponding differences were −47.49 and 216.93 kg/year. The signed annual changes from 30 seconds in classes 1 through 5 were −0.46, −5.75, −1.29, −8.49 and −31.50 kg/year.

On rectangles the extra hour captured 94.83% with 1.44% excess against 30 seconds. Fixed five captured 94.83% with 1.44% excess. Rectangular production captured 70.29%. Test both geometries when setting the water schedule.

### Where the extra hour matters

On mapped 350 on 1 December 2005 the adaptive run returned to ten minutes at 13:00. That hour accounted for 167.64 kg of the day's 167.89 kg outlet difference from fixed five minutes. Keeping the next hour refined raised deposition from 2,490.00 to 2,666.19 kg. Fixed five deposited 2,666.46 kg and the 30-second reference deposited 3,299.80 kg.

On 30 December 2022 the extra hour left a larger gap on the same slope. It deposited 1,525.95 kg against 2,660.73 kg and delivered 9,405.49 kg against 8,291.22 kg. Fixed five deposited 1,526.61 kg. Extending five-minute routing all day would do little for this case. Inspect that storm and mapped 549, which captured 95.09% with 9.26% excess. These discrepancies remain even though the adaptive and fixed five-minute calculations closely agree.

## Matched release costs

Each entry gives summed wall seconds / summed CPU seconds / peak MiB per worker across five histories.

| Schedule | Mapped | Rectangular |
|---|---:|---:|
| Production | 145.94 / 145.24 / 99.41 | 85.79 / 85.55 / 79.44 |
| Fixed 10 min | 169.86 / 169.70 / 100.23 | 94.50 / 93.98 / 78.32 |
| Adaptive 5 min | 195.19 / 194.75 / 100.93 | 107.31 / 106.72 / 79.23 |
| Adaptive + 1 h | 198.20 / 198.07 / 99.46 | 105.88 / 105.81 / 78.69 |
| Fixed 5 min | 223.33 / 222.99 / 100.30 | 121.76 / 121.43 / 80.47 |

The mapped to rectangular CPU ratio was 1.87 for the extra hour, above the [1.50 target](../attribution/README.md). Relative to rectangular production the mapped candidate cost 2.32 times as much. The extra hour cost 1.7% more mapped CPU than simple adaptive refinement. Small differences are sensitive to run variation.

These are full release runs with one worker per profile, identical inputs and requested files, on the same dual Xeon E5-2697 v2 host. The main schedules rotated order across CPUs 0–9. The extra hour ran separately. Two mapped 350 timings overlapped on one core, so we repeated those two runs on separate cores 6 and 7 and used the repeats. The 30-second reference ran separately with diagnostics on CPUs 12–21. The table excludes diagnostic timings. The main comparisons use daily D6 reuse and skip inactive surface exchanges at both six and twelve exchanges per hour. The checked and timed builds produced identical files, and extending the inactive shortcut to twelve exchanges preserved the internal mass records.

## What changed

This extends the [single-day experiment](onset.md). All ten histories use the same archived decks for 350, 547, 548, 549 and 581, each with mapped and rectangular widths. Each schedule carries its own states through 16,802 days. The 2 m surface target, hourly forcing, next-hour soil return convention, hourly erosion and hourly reporting stay fixed.

Production routes surface water every ten minutes, exchanges with soil hourly and uses eight internal D6 intervals per hour. The five- and ten-minute trials use twelve internal intervals. A ten-minute exchange includes two intervals. A five-minute exchange includes one. The 30-second experiment uses 120 intervals and exchanges per hour. It measures numerical sensitivity. These runs cannot establish the accuracy of an observed hydrograph or deposition profile.

For the adaptive trial, any overland flow element can trigger a common five-minute step for the hour. It triggers when local net liquid input rises or when direct outflow increased in the last completed hour. The ordinary comparison starts at zero each day. Two separate trials tested the boundaries of this rule.

- **Adaptive + 1 h** keeps refinement for the following hour within the same day. This is a full extra hour after the last trigger. We tested this variation after examining 1 December 2005 on mapped 350. That storm contributed 73% of the mapped mass missed against fixed five minutes, so this is an exploratory result on the same sample.
- **Adaptive + carry** uses the previous evening’s input and flow for the first comparisons after midnight. It carries a rising outflow signal from hour 23. It does not add a hold hour. Mapped capture against fixed five minutes changed by less than 0.001 percentage point, while the share of refined hours fell to 15.74%.

For each day, sum gross deposition across the entire hillslope before comparing schedules. Credit the smaller of the trial and reference masses. Count the remainder as missed or excess. Divide each sum by the sum of reference deposition. This permits movement anywhere within a hillslope-day. Outlet and hourly peak gaps use summed absolute daily differences divided by the reference sum. Annual delivery and the five particle classes are in kg per profile. The peak time is the start of the hour with the highest mean discharge.

## Verification and replay

The archived production executable and scratch variants use the source at `6c29f5d4`. The hourly diagnostic reproduces all ten production files on each profile. We checked daily detachment minus deposition against outlet mass, pass bins against all five outlet classes, bottom drainage, daily runoff and the surface, soil, surface link, lateral link and hillslope water ledgers. The first 30-second pilot using an older build failed the soil bound on mapped 581 at year 1980, day 173, element 3. Its residual was 3.928 × 10⁻¹¹ m³ against 3.891 × 10⁻¹¹ m³. The reported runs use the [compensated soil entry and redistribution](reuse.md) for subhourly exchange. No balance bound changed.

The study-host archive is `/home/workdir/scratch/blackwood-flow5.v0bBznxy/flow5.tar.gz`. In a fresh extraction run `bash reproduce.sh /home/workdir/wepp-forest-rs` with the project Python environment, cached Cargo dependencies and CPUs 0–23 available. The archive includes decks, source transformations, checks, schedules, reference comparisons, daily differences, timing logs and the standalone report. The scientific tables can be regenerated independently of wall times.

The CSV codes are `stock` for production, `hour` for its instrumented counterpart, `ten` and `five` for fixed minute schedules, `flow5` for adaptive, `hold5` for the extra hour, `carry5` for the midnight comparison and `fine` for fixed 30 seconds. The annual comparison matches each year and profile separately, including zero-delivery days. In the timing table use `r2` for production and the untraced main comparisons, and `costextra` for the untraced extra hour.

[By hillslope against 30 seconds](flow5/fine_totals.csv) · [By hillslope against five minutes](flow5/five_totals.csv) · [Annual results and classes](flow5/fine_annual.csv) · [Largest daily differences](flow5/fine_largest.csv) · [Selected storms](flow5/fine_examples.csv) · [Timing](flow5/timing.csv) · [Mass checks](flow5/checks.csv) · [Water ledgers](flow5/balance.csv) · [Output hashes](flow5/parity.csv)
