# Connected D6 solver adoption

1 January 2027 · Blackwood · 1980–2025 · [Work package](../../package.md) · [Candidate benchmark](combined.md) · [Sediment assessment](sediment.md)

**Adopted in Forest-RS `08d80fcc` after operator approval.** Across five mapped hills the production solver used 164.07 CPU seconds, down from 440.28 s on the corrected hourly baseline. On the rectangles it used 91.42 s, down from 188.72 s. The savings were **62.7% and 51.6%**. The mapped total still costs 1.79 times the rectangular total against a target of 1.10. G2 remains experimental. Keep the watershed and H work on hold.

## Scope and accuracy

Connected D6 retains six hydraulic steps per hour, hourly soil return and hourly erosion. The [Green–Ampt calculation](intake.md) uses the original relative tolerance of 0.0001 on additional intake, with a correction near onset and a bracketed fallback. At [zero soil room](no-room.md), the strip still fills depression storage and routes mobile water. The explicit wave retains its existing front inversion.

One [dimensionless discharge table](discharge.md) applies to all hills. The compiler computes 2,049 roots. Linear interpolation replaces an iterative root solve inside the table. This deliberately gives up the eight-epsilon discharge-law requirement. The new regression checks the analytical interpolation bound on both depths against Newton at every interval start and midpoint, the associated law residual, monotonicity and the transition back to Newton. The storage and discharge sum still has to match the available depth to machine precision. No discharge threshold truncates a recession.

Distributed Wave-1 retains invariant inputs within one element and day. It computes the [exact zero-load solution](profile-pair.md#testing-the-earlier-wave-1-changes) only for an eligible below-critical reach with positive outlet flow, zero incoming load and zero interrill driver. Dry outlets, incoming sediment and partial flow can require a full station calculation. Regression cases cover the critical shear boundary and these exclusions. No run-file or pass format changed.

## Release measurements

Each pair gives G2 / rectangle. The [raw measurements](adoption/timings.csv) use one worker per history. The table compares round 2 of the baseline with round 1 of the adopted solver on the same physical cores. Wall is elapsed seconds. CPU is user plus system seconds. RSS is peak MiB per process.

| Hill | Adopted CPU s | Adopted wall s | Adopted RSS MiB | CPU ratio |
| --- | ---: | ---: | ---: | ---: |
| 547 | 33.24 / 24.00 | 33.46 / 24.56 | 95.80 / 76.08 | 1.39 |
| 548 | 28.28 / 11.69 | 29.07 / 11.69 | 87.34 / 68.67 | 2.42 |
| 549 | 33.82 / 23.94 | 34.10 / 24.80 | 100.73 / 79.40 | 1.41 |
| 350 | 42.64 / 17.79 | 43.43 / 18.89 | 94.01 / 73.45 | 2.40 |
| 581 | 26.09 / 14.00 | 26.66 / 14.91 | 85.21 / 69.07 | 1.86 |

Summed elapsed time fell from 440.89 / 188.93 s to 166.72 / 94.85 s. Peak RSS was 100.06 / 79.39 MiB before and 100.73 / 79.40 MiB after. Across [three rounds](adoption/summary.csv), mapped CPU ranged from 163.43 to 164.20 s, rectangular CPU from 91.42 to 93.26 s. The mapped median elapsed time was 32.95–33.46 s against a 30 s target.

## Physical checks

All 60 runs completed 16,802 days with all five water ledgers within bounds. The largest absolute cumulative hillslope drift was 4.58 × 10⁻⁹ m³. All 100 output files and ten logs [matched the approved candidate byte for byte](adoption/identity.csv). Repeat runs also matched, as did the archived baseline and candidate replays. The [historical comparisons](combined.md#physical-checks) therefore carry over. Against the hourly baseline the largest daily runoff change was 0.000497 mm on mapped 548 on 5 December 2012. All 460 annual peak hours were unchanged. The change in full-period sediment was below 0.00019% on every profile and below 0.00027% for every class.

`cargo test --workspace --locked` passed with 772 tests and six ignored. `cargo fmt --all -- --check` passed. Strict Clippy still fails. Comparing `685a5e80` and the adoption build gave the same counts by file and diagnostic message for the climate crate and for the main package with `--no-deps`.

## Reproduction

Use the [frozen decks](../speed/decks.json) and the [combined trial procedure](combined.md#reproduction) on the same dual-socket Xeon E5-2697 v2. The same 70 input files were checked before timing. Build `08d80fcc` with `cargo build --locked --release`. Run `hillslopes output run.toml --threads 1` on fresh copies. Round 0 used the approved scratch build on cores 0–9 and production on 12–21. Round 1 swapped those builds. Round 2 compared the hourly release from `d2471194` on 0–9 with production on 12–21. Other builds and tests used spare cores. Host load can affect wall times. The [sediment study](sediment.md#reproduction) shares the reproduction archive.
