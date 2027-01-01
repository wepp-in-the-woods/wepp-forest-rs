# Where the sediment solver spends its time

1 January 2027 · Blackwood · Five mapped and five rectangular profiles · 1980–2025 · [Work package](../../package.md) · [Adopted baseline](adoption.md) · [Sediment timing](sediment.md)

**Follow-up.** The [early-screen study](screen.md) covers dry-outlet adoption and two approaches to clean water at flowing outlets.

**Test for zero sediment production earlier.** Mapped hills spent 83.4% of measured solve and accounting time on intervals with no incoming load, detachment or interrill contribution. Positive amounts up to one gram accounted for just 0.43%. An experimental check for a dry outlet below critical shear cut end-to-end CPU by 5.7% on mapped hills and 6.4% on rectangles. All reported values matched. The check was experimental at the time of this measurement.

## Delivery is concentrated

Rank the hours with positive outlet delivery separately on each mapped hill. Of 32,497 such hill-hours, [707 carried at least half of each hill’s sediment](transport/skew.csv). The 3,451 hours needed for 90% used just 2.56% of the measured time for sediment calculations across all hours. Those numbers include the upstream elements in each selected hour.

Outlet delivery alone is a poor way to decide which calculations to avoid. During hours with zero delivery at the mapped hillslope outlet, 53,200 element solves still moved or generated sediment. They recorded 163,915 kg of detachment and the same amount of deposition over the five histories. Skipping those hours could erase substantial redistribution.

## How much work would a few kilograms buy?

For each overland flow element (OFE) and hour, count incoming sediment, positive station increments and the interrill contribution in kg. Their sum is a measure of activity. It can count sediment more than once across stations and OFEs. The [per-profile measurements](transport/mass_eligibility.csv) include overlapping sets. The [distribution](transport/mass_distribution.csv) separates active zero-export solves before binning positive exports by activity.

| Activity on mapped OFEs | Solves | Timed seconds | Share |
| --- | ---: | ---: | ---: |
| Zero, positive water outflow | 1,918,791 | 13.586 | 43.1% |
| Zero, dry outlet | 1,580,951 | 12.715 | 40.3% |
| Positive through 1 g, including deposition | 5,839 | 0.136 | 0.43% |
| Above 1 g | 184,024 | 5.084 | 16.1% |
| Total | 3,689,605 | 31.521 | 100% |

Within each of 230 mapped hill-years, sort the OFE solves by increasing activity and take the longest prefix that fits a specified mass budget. This retrospective screen uses the completed solutions. It measures how much time those solves took. An actual shortcut must classify them in advance and pay for the replacement calculation.

| Budget per hill-year | Selected mapped solves | Time above the zero-only set | Additional share of timed work |
| --- | ---: | ---: | ---: |
| 1 kg | 3,520,305 | 0.481 s | 1.53% |
| 3 kg | 3,528,062 | 0.667 s | 2.12% |
| 5 kg | 3,532,611 | 0.777 s | 2.46% |

These [sensitivity cases](transport/mass_annual_summary.csv) leave production unchanged. They provide no bound on downstream error. Sorting whole hours by outlet delivery instead adds 0.688 s at 3 kg. In 31 mapped hill-years the entire outlet load was below 3 kg. An annual delivery tolerance is useful for judging a replay. Each accepted transfer still needs a destination and a class balance.

## A dry outlet with incoming water

Of 1,581,038 mapped solves with zero inlet sediment and zero outlet water, **87 detached and redeposited 87.55 kg**. On the rectangles 120 such solves redistributed 350.93 kg. An unconditional skip fails even though the terminal load is zero.

For a fully wetted reach with zero toe discharge, XINFLO gives a normalized inflow ratio of −1. The local normalized slope is a x + b. The shear polynomial is then (1 − x)(a x + b). The interrill driver is zero because discharge does not increase. With no incoming load and shear below critical throughout every segment, there is no source of sediment. This follows the [WEPP hillslope erosion equations](https://www.tucson.ars.ag.gov/unit/publications/PDFfiles/1166.pdf#page=2) and the [local Wave-1 branching](../../../../../third_party/openwepp/erosion/erosion_continuity.rs).

The scratch implementation waits for validated daily inputs, computes the current rill hydraulics and calls the existing critical-shear classifier on every segment. It returns the zero station changes before transport coefficients, enrichment and station routing. The hour still accounts for water and clean return. Any load, partial reach, failed classification or above-critical segment keeps the full solver. The test identified 2,409,088 of 2,658,067 dry zero-activity solves across both geometries (90.6%). A second build ran the [selected solves](transport/proof.csv) through the original calculation and checked all station loads, gross detachment, deposition, interrill contribution and export for zero.

### Release benchmark

[Two rounds](transport/dry_timing.csv) swapped the adopted and scratch builds between sockets. The table averages the two sums of elapsed and CPU seconds and gives the largest peak RSS per worker. All 40 output sets and logs matched the adopted release.

| Geometry | CPU s before → after | Summed wall s before → after | Peak MiB before → after |
| --- | ---: | ---: | ---: |
| G2 | 163.75 → 154.48 | 163.95 → 154.58 | 101.11 → 100.53 |
| Rectangle | 91.82 → 85.93 | 92.08 → 85.98 | 79.79 → 80.03 |

The ratio rose from 1.78 to 1.80. Both geometries benefit. This change cannot close the paired budget by itself.

## Recommended order

1. Review the dry-outlet shortcut for adoption. Represent a proven zero explicitly, keep invalid-input handling intact and test partial flow, threshold crossings and clean inflow with local redeposition.
2. For positive outlet flow, defer work on particle transport until it is needed. The adopted station shortcut still pays for much of the solve. Use the **rewritten** shear profile and zero source checks. Preserve the shear and transport boundary needed by the next OFE even when its donor carries clean water. Check exact agreement before considering an approximation.
3. If a positive-load approximation is still useful, try a closed-form balance over each reach that stays in one regime. With constant source A and removal coefficient B, integrate dG/dx = A − BG as G₁ = G₀ exp(−B L) + A [1 − exp(−B L)] / B, using the linear limit at B = 0. Use local WEPP coefficients, split at shear or capacity crossings and revert to full routing for uncertain transitions. Reconcile all five classes, detachment and deposition. Compare the largest annual delivery change per hill, absolute daily changes and internal redistribution against the full solver. A mass threshold alone cannot predict the change.

## Reproduction

The [adoption archive](sediment.md#reproduction) includes the substitutions, analysis scripts and annual rankings. All trials used `08d80fcc` and the frozen ten release controls, one thread each. The distribution build timed each call from just before the distributed solve through station and class accounting, writing a record after the timer stopped. The 5,563,007 records reconcile by day with the recharge totals. Instrumentation reproduced every output and log. These durations are elapsed time in the measured section, including timer overhead. They cover less work than the [sampled erosion group](sediment.md#how-much-time-goes-to-sediment). The plain release benchmark measures actual savings.

The archive’s `mass_annual.csv` retains all three rankings. The `ofe` rows rank individual solves, `hour` ranks all OFEs together by summed activity and `delivery` ranks hours by outlet mass. Each budget resets for each hillslope and calendar year. None changes water or sediment during the run.
