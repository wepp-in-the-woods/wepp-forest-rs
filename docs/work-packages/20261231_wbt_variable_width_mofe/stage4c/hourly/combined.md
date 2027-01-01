# Five optimizations on five Blackwood hills

1 January 2027 · Forest-RS · 1980–2025 · [Work package](../../package.md) · [Lookup validation](lookup.md) · [Paired profiles](profile-pair.md) · [Strip test](no-room.md)

**Follow-up.** The operator approved the [production adoption](adoption.md) in `08d80fcc`. The measurements below refer to the preceding scratch build.

**The combined build cut mapped CPU by 62.3% and rectangular CPU by 50.8% against the hourly release.** The last three changes preserved every lookup output on these ten profiles. The mapped histories still cost **1.775 times** the rectangular total against a target of 1.10. Keep the candidate in scratch for operator review and keep the watershed on hold.

## Measured performance

Each pair gives mapped G2 / rectangle. The [same-core comparison](combined/paired.csv) uses one complete run per executable on the same physical core for each profile. CPU is user plus system time in seconds. The final three columns describe the combined candidate.

| Hill | Release CPU s | Lookup CPU s | Combined CPU s | Ratio | Wall s | Peak RSS MiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 547 | 101.59 / 66.80 | 36.84 / 26.78 | 33.26 / 24.25 | 1.37 | 33.35 / 24.43 | 95.89 / 75.42 |
| 548 | 89.26 / 20.07 | 30.54 / 12.39 | 28.64 / 11.82 | 2.42 | 28.70 / 11.87 | 87.85 / 69.39 |
| 549 | 111.32 / 55.20 | 36.94 / 25.72 | 33.84 / 24.14 | 1.40 | 33.88 / 24.20 | 100.32 / 79.14 |
| 350 | 83.63 / 26.00 | 46.00 / 18.81 | 42.02 / 18.09 | 2.32 | 42.11 / 18.14 | 93.55 / 73.95 |
| 581 | 48.83 / 19.71 | 28.12 / 14.56 | 26.18 / 14.05 | 1.86 | 26.25 / 14.11 | 85.31 / 68.82 |

Across the five hills, total CPU fell from **434.63 / 187.78 s** on the corrected hourly release to **178.44 / 98.26 s** for bounded infiltration with lookup, then **163.94 / 92.35 s** with all five changes. Against lookup alone, the last three changes saved 8.1% and 6.0% on these cores. Pooling the two [socket-swapped rounds](combined/crossover.csv) gives 9.0% and 6.9%. This comparison isolates the added changes from the larger gain already achieved by the two numerical approximations.

[Wall times](combined/summary.csv) for the combined build had a median, 95th percentile and maximum of 33.35, 40.46 and 42.11 s on G2 and 18.14, 24.38 and 24.43 s on the rectangle. The mapped median missed the 30 s target by 3.35 s. Both profiles met the 90 s and 180 s limits for the other two measures. A five-hill sample gives a limited estimate of the 95th percentile.

### Remaining cost

Only 547 and 549 met the individual 1.50 limit in every round. At the measured rectangular cost, mapped 350 needs another 14.89 CPU seconds saved, 548 needs 10.91 and 581 needs 5.11. To meet the [aggregate budget](combined/budget.csv), G2 needs to save **62.36 CPU seconds** at fixed rectangular cost, plus 1.10 s per additional second saved on the rectangle. Meeting each failing hill's individual limit alone would still leave about 31.46 s to find.

The [mapped profiles](combined/geometry.csv) contain 46 overland flow elements and 1,648 strips, compared with 30 elements and 883 strips on the rectangles. These differences change how much work the model does. They also change modeled flow paths and where transfers occur. The numbers cannot isolate a causal width effect. Keep the original profiles for comparison. Before considering adoption, review the numerical accuracy decision below and the outstanding 350, 581 and 549 cases. The measured absolute savings alone do not qualify the mapped geometry.

## What changed and what stayed fixed

1. The [bounded infiltration increment](intake.md) estimates additional Green–Ampt intake and corrects it when the bound is too loose.
2. The [direct lookup](discharge.md) interpolates the dimensionless discharge solution. All profiles use one table and retain the complementary split between remaining water and transfer.
3. When [soil room is exactly zero](no-room.md), entry is zero. The strip still fills depressions, captures moving water and routes the remainder. The optional empty-strip shortcut was excluded.
4. The [daily erosion calculation](profile-pair.md#testing-the-earlier-wave-1-changes) reuses invariant inputs within an element and day.
5. A verified below-critical case with positive outflow, zero normalized incoming load and zero interrill driver takes the exact zero-load station calculation. A dry outlet alone never triggers it.

All builds kept the same 2 m maximum strip length, six hydraulic intervals per soil hour, hourly erosion and soil return timing. The first two changes relax local numerical precision. The direct lookup still fails the [existing eight-epsilon discharge-law check](discharge.md#verification-and-replay) on 13 of 25 inputs. Production adoption requires an explicit decision on the approximation and regression coverage for its error bound.

## Physical checks

All 60 timed processes finished and passed all five water ledgers over 16,802 days. The [file comparisons](combined/identity.csv) matched all 100 output files and ten logs between lookup and combined builds. Repeated runs of the same executable also matched. The archived release and lookup references matched their fresh replays. The largest absolute cumulative hillslope drift was 4.58 × 10⁻⁹ m³. The last three changes therefore retained the [previous physical results](lookup.md#separating-the-two-changes), including the 350 storm, 581 erosion response and the 549 check on 30 November 2012. The older one-minute class-allocation failure remains unresolved.

Compared with the hourly release, all 460 annual peak hours and all 30 storm peak hours were unchanged. The largest annual water difference was 0.000287 mm on rectangular 581 in 2016. The largest daily runoff difference was 0.000497 mm on G2 548 on 5 December 2012. Maximum annual peak change was 0.00301% or less. Volume in the following 24 hours changed by at most 11.78 litres. All 906,323 hours with positive reported flow stayed positive, with no newly wet hours. Full-period sediment delivery changed by less than 0.00019% and each class by less than 0.00027%.

[Totals](combined/totals.csv), [per-profile changes](combined/comparison.csv), [annual peaks](combined/peaks.csv), [storm windows](combined/storms.csv) and [recession checks](combined/tails.csv) use `incremental` for the change from lookup to combined and `combined` for the change from release to combined. The pass decoder checked interval volumes and five class loads for nonnegativity, reconciled daily export and bottom drainage with recharge records and verified class sums against total sediment. The archive also retains the largest daily, annual and element differences.

### Internal comparisons

A separate diagnostic executable repeated each connected interval on copies of its incoming strip states and workspace using the lookup version of the interval. It compared all cell states, soil room, water fluxes, recorded strip fields and mixing fractions. For Wave-1 it repeated each station trial and erosion solve, comparing results, outgoing boundary and updated width. These comparisons use Rust field equality and a bit comparison for updated top width. The [counts](combined/internal.csv) cover all ten histories.

All 46,123,052 hydraulic intervals and 5,563,007 erosion solves agreed. Of the erosion solves, 5,196,670 reused daily inputs and 2,688,689 took the zero-load station calculation. The two sets overlap. No station trial needed a retry, so this test gives no evidence about the retry path. The diagnostic logs include comparison markers. After counting and removing them, all ten logs and output sets matched the combined executable.

## Reproduction

The hourly release used `d2471194`. Both candidates used scratch substitutions on `8fdb895a`, which has the same model source. The combined binary SHA-256 was `7146d1c206236e5134ef8b10dd876afb25f92af1d5f44cee02a5f43d9accfee1`. Each of the 70 files matched the [frozen inventory](../speed/decks.json). Every history started in 1980. The decks, outputs and worker counts stayed fixed for comparisons within each profile.

The [raw measurements](combined/timings.csv) cover three rounds on a dual-socket Xeon E5-2697 v2. Each round launched ten one-worker processes per socket, one per physical core. Round 0 used lookup on cores 0–9 and combined on cores 12–21. Round 1 swapped the builds. Round 2 ran the release on cores 0–9 and combined on cores 12–21. GNU time measured elapsed seconds, user plus system seconds and peak RSS. Independent analysis and a diagnostic build used spare cores. Once the third combined panel finished, untimed verification used its socket while the remaining release processes finished. Host load can affect the measurements.

The local archive `/home/workdir/scratch/blackwood-five-combined.U0veuuS5/five-combined.tar.gz` contains the decks, substitutions, build and verification scripts, logs and results. From a fresh extraction on the study host with cached Cargo dependencies and project Python, run `bash reproduce.sh /home/workdir/wepp-forest-rs`.
