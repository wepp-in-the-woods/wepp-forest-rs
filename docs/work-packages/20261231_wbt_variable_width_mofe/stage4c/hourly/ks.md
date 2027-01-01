# Should infiltration tolerance scale with conductivity?

1 January 2027 · Blackwood 548, 1980–2025 · [Ponded infiltration](intake.md) · [CPU profile](profile548.md) · [Work package](../../package.md)

**Keep the original bounded increment for the next four hill pairs.** Scaling tolerance with conductivity cut the number of Newton corrections substantially. The bounded candidate already avoided most corrections, so the reduction had little effect on runtime. See the [subsequent profile with the bounded solver](bounded.md).

## Definition

For the ponded portion of an interval, set g = Ks × Δt. Ks is the effective strip conductivity in m/s, including the mineral fraction, and Δt is the number of seconds remaining after ponding starts. Multiplication gives a depth in metres. At a full ten-minute step with g = 0.08145 mm, a 1% tolerance allows 0.0008145 mm of local error in the additional intake.

The [bounded increment](../speed/methods.md) tests a bound on midpoint error relative to the estimated additional intake d. We changed both the algebraic acceptance test and Newton stopping criterion to use an absolute tolerance εg. Before water and soil limits, d ≥ g. Consequently, at the **same** coefficient this rule is stricter, particularly during initial wetting when suction is important. We screened ε = 0.0001 on recorded calls and tested two looser decades, 0.001 and 0.01, over full histories.

A separate shortcut uses g directly when effective suction s ≤ εF, with F the cumulative infiltration at the start of the ponded interval. For positive F, the Green–Ampt capacity decreases as the front advances, so the missed increment is at most g × s/F. The shortcut omits a positive contribution. Its local errors can accumulate in the same direction. The existing water and soil limits apply in every trial.

## How much work can be skipped?

Replay of the reference trajectory gave these [call counts](ks/audit.csv). Counts exclude adjacent-strip reuse. Live candidate trajectories can differ.

| Tolerance | G2 corrections | Rectangular corrections |
| --- | ---: | ---: |
| 0.01% of estimated increment | 1,273,726 | 73,671 |
| 0.01% of g | 1,600,467 | 84,213 |
| 0.1% of g | 488,953 | 29,879 |
| 1% of g | 99,235 | 5,388 |

On G2, the 1% rule cut the share of reference calls requiring correction from 4.98% to 0.39%. The optional shortcut also avoided the midpoint calculation on 14,612,038 of 25,578,186 calls. At 1%, the worst local difference across both profiles reached 0.3092 mm compared with 0.0035 mm for the original bounded solver. On fresh fronts with F = 0, the 1% rule still corrected the large onset errors of midpoint alone. The maximum fresh-front difference was under 0.000005 mm. [Independent decimal checks](ks/check.csv) cover the largest absolute and g-scaled differences for each rule and geometry.

## What changed at the outlet?

These [comparisons](ks/comparison.csv) use medians of three complete runs. Each timing pair gives **G2 / rectangle**. RSS is the maximum across rounds in MiB. The water columns show maximum absolute differences from the production solution across both profiles. The time comparison uses the previous bounded candidate as the control.

| Method | Wall s | CPU s | Peak RSS MiB | Annual water mm | Daily runoff mm |
| --- | ---: | ---: | ---: | ---: | ---: |
| Bounded increment (`bound`) | 36.65 / 13.41 | 36.64 / 13.40 | 87.41 / 68.62 | 0.000066 | 0.000478 |
| 0.1% of g (`ks3`) | 36.54 / 13.36 | 36.46 / 13.35 | 88.04 / 69.44 | 0.001175 | 0.001200 |
| 1% of g (`ks2`) | 36.48 / 13.47 | 36.46 / 13.45 | 87.58 / 69.18 | 0.002446 | 0.005230 |
| 0.1% with gravity shortcut (`ks3limit`) | 36.43 / 13.47 | 36.42 / 13.46 | 87.79 / 69.14 | 0.005655 | 0.008167 |
| 1% with gravity shortcut (`ks2limit`) | 36.19 / 13.45 | 36.08 / 13.45 | 87.93 / 69.27 | 0.013251 | 0.045638 |
| Midpoint without correction (`mid`) | 35.60 / 13.27 | 35.44 / 13.26 | 87.25 / 69.59 | 0.007418 | 0.016702 |

Changing the tolerance alone saved 0.18 G2 CPU s in the medians, within the original 0.32 s range. The 1% gravity shortcut saved time in each mapped round. Its median advantage was 0.56 s (1.53%). The rectangle cost increased by 0.05 s. Mapped CPU was still 2.68 times rectangular CPU against the 1.50 target. Even omitting the correction entirely saved just 3.28% on G2 and lost the [protection near onset](intake.md#two-cases-that-distinguish-the-choices).

All 36 timed runs passed the five water balances. Repeated outputs for each case matched byte for byte. Independent pass decoding checked interval water and five sediment classes against daily recharge totals. Each method retained all 92 annual peak hours. For the 1% gravity shortcut, maximum annual peak magnitude change was 0.039%, maximum volume change in the following 24 hours was 1.312 m³ and total sediment changed by at most 0.0102%. The savings are small enough to pursue other costs first. These results cover only hill 548.

## Replay and checks

The experiment used the [same frozen decks](../speed/decks.json) and corrected model code as the [initial precision study](intake.md), with substitutions confined to scratch. The executable inputs were unchanged at `feb722b2`. For each of three rounds, all twelve cases ran concurrently on separate physical cores of one Xeon E5-2697 v2 socket. Each process used one model worker. Assignments rotated by four physical cores each round. GNU time recorded elapsed seconds, user plus system CPU seconds and peak resident memory. The unmodified production reference and its recorded inverse inputs came from the earlier study. No production code changed.

[Individual timings](ks/timings.csv) retain each round. [Physical results](ks/runs.csv) use the first round for the six experimental methods and the previous release run for each reference. [Annual extrema](ks/annual.csv), [daily and hourly extrema](ks/extremes.csv), [OFE checks](ks/elements.csv) and [annual peaks](ks/peaks.csv) retain both sides of each comparison. Annual water includes surface, lateral and basal export, their sum, evapotranspiration and year-end soil. The recession measure covers the 24 hours after each reference annual peak.

The local archive `/home/workdir/scratch/blackwood-548-ks.5Y2fYUwN/ks548.tar.gz` contains the substitutions, logs and analysis. From a fresh extraction run `bash reproduce.sh /home/workdir/wepp-forest-rs /home/workdir/scratch/blackwood-548-intake.nLkHzZds` with the original study directory present or regenerated, project Python, cached Cargo dependencies and CPUs 0–11 available.
