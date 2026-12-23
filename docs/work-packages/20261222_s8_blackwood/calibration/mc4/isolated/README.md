# MC4 and the ten-minute channel clock

The outlet calculation reserves the second half of each shared endpoint before accepting that endpoint. For an isolated tributary pulse that starts and finishes dry, this enforces at least half a time step of centroid delay **per reach**, even for a very fast wave. At 600 s that is five minutes per reach. The bound can mask routing sensitivity to Manning roughness. This experiment uses synthetic upstream discharge with actual Blackwood channel geometry. It does not measure travel times in the field.

## Fixed volume and geometry

Route a triangular pulse from 0 to 1 m³/s over 600 s and back to 0 over 600 s. It starts at 01:00 and supplies 600 m³. No hill, side or local input, losses or initial water. All pairs below list Manning n = 0.04 / 0.10. Lag is outlet centroid minus inlet centroid. The peak is the largest accepted endpoint.

| Geometry | Manning L/c at 0.5 m³/s, s | Lag at 600 s, s | Peak at 600 s, m³/s | Lag at 5 s, s | Peak at 5 s, m³/s |
|---|---:|---:|---:|---:|---:|
| 609, 30 m | 7.45 / 14.11 | 300 / 300 | 0.500 / 0.500 | 8.08 / 15.27 | 1.000 / 0.999 |
| 759, 1,585.2 m | 461.64 / 873.62 | 521.76 / 762.33 | 0.870 / 0.780 | 462.49 / 861.53 | 0.993 / 0.928 |
| 759 divided into 20 equal reaches | 461.64 / 873.62 | 6,000.16 / 6,001.74 | 0.176 / 0.176 | 482.66 / 898.84 | 1.000 / 0.994 |
| 916, 736.7 m | 736.48 / 1,390.10 | 678.22 / 1,321.61 | 0.883 / 0.813 | 728.65 / 1,360.08 | 0.915 / 0.790 |

The segmentation control keeps the total length, mean slope 0.227467 m/m, 1 m width, parabolic section and roughness of 759. Only the number of independently solved reaches changes. At 600 s both the intact and 20-piece cases export 600 m³ to printed precision. At 5 s the 20-piece cases export 599.99985 / 599.99945 m³ and retain the balance.

For 609 at 600 s the raw discharge at the inlet crest is 0.97549 / 0.95406 m³/s. Only 300 m³ has entered so far. Funding both halves of an outlet endpoint allows at most 0.5 m³/s. Both accepted series become two successive 0.5 m³/s endpoints surrounded by zeros. Increasing roughness changes the raw solution but leaves these accepted discharges unchanged.

## Why the delay accumulates

For upstream endpoints U and accepted outlet endpoints O, reach water S and time step h, the production update in `src/channel.rs`, `Sources::new` and `Reach::solve` is, up to roundoff,

```text
I_i = h (U_{i−1} + U_i) / 2
A_i = S_{i−1} + I_i − h O_{i−1} / 2
0 ≤ O_i ≤ A_i / h
S_i = A_i − h O_i / 2
B_i = S_i − h O_i / 2 ≥ 0
B_i − B_{i−1} = h [(U_{i−1} + U_i)/2 − O_i]
```

Here B is the remaining stock after reserving the future half of the current outlet endpoint. With zero opening and terminal discharges and stocks, summing the first moment gives

```text
centroid delay = h/2 + h × sum(B_i) / pulse volume.
```

The average of successive input endpoints already shifts their first moment by half a step. Nonnegative B can only add delay. Repeated tributary links add their delays. This identity assumes a drained pulse and no other sources. A wet opening, terminal storage, lateral inflow, or exchange changes that accounting. Removing the cap in isolation would risk a negative water balance.

Every interval uses trapezoidal amounts for input and accepted outlet. A day's opening and terminal discharges each carry half weight, with full weight on interior ordinates. A shared midnight contributes half on each date. Closing S already includes the reserve for the next interval. Include S once in volume closure and do not add a second future half-endpoint. The program integrates the linear segment exactly for centroid time. For endpoints a, b over [t,t+h] its first moment is t h(a+b)/2 + h²(a+2b)/6. Reported centroids describe water exported by the end of the simulated day.

## Real connected path

The longest path by mapped length is 58 reaches from 605 to 916, totaling 8,950.3 m. For a 10 m³/s triangle with one-hour rise and fall, the inlet supplies 36,000 m³. At 600 s the dry-pulse bound alone is 17,400 s. In 55 / 53 of the 58 reaches L/c at half the local incoming peak is less than 300 s. At 10 s that count is zero for both roughnesses.

| Step, s | Centroid lag, s | Peak, m³/s | Closing stock, m³ |
|---:|---:|---:|---:|
| 600 | 17,806 / 19,224 | 5.415 / 5.554 | 0.00036 / 0.00139 |
| 120 | 5,170 / 7,936 | 9.203 / 8.918 | 0.00511 / 0.01339 |
| 60 | 4,142 / 7,188 | 9.535 / 9.153 | 0.00709 / 0.02950 |
| 30 | 3,801 / 7,078 | 9.736 / 9.435 | 0.01492 / 0.05975 |
| 10 | 3,760 / 7,053 | 9.853 / 9.610 | 0.08834 / 0.17718 |
| 5 | 3,758 / 7,038 | 9.878 / 9.702 | 0.40510 / 0.48258 |

The independent wave estimate sums L/c at 5 m³/s through these reaches, giving 3,610 / 6,837 s. It uses c = dQ/dA from a parabolic Manning rating curve, with depth solved by bisection and c computed by a central difference. The imposed half-peak flow provides a common reference. The solver uses an evolving reference, so this estimate sets a time scale and cannot predict the exact nonlinear pulse centroid. At half the actual local peak the independent c and production c differ by at most 2.50 × 10⁻⁷ in relative terms. Peak heights remain sensitive to grid changes, including MC4's 101-cell limit. The refined runs are diagnostics.

Across 420 cases, the largest absolute input minus output minus retained water was 1.54 × 10⁻⁹ m³. The largest retained fraction was 0.00318%. The experiment isolates upstream endpoint transfer. Hillslope interval-mean delivery and rainfall timing are separate issues.

## Manual replay

Copy this directory to scratch. From the copy, run with the absolute path to a local wepp-forest-rs clone containing commit `260dc20c940a91834afe1c781706e31eb6d2cd16`. The optional second argument overrides the project's Python path. Only the standard library, Git, Cargo, gzip and sha256sum are needed. Rust 1.92 was used.

```sh
bash run.sh /path/to/wepp-forest-rs /usr/bin/python3
```

The three files in `inputs.sha256` come from graceful-ratification's corrected-width S7 `integration/p120_t15/runs`. The harness reads only the needed fields from this fixed 315-reach deck. It uses the production channel slope calculation and geometry initializer. `extract.py` copies Geometry through Reach::solve verbatim from the pinned source. The standalone crate supplies empty hills, unchanged water-grid bookkeeping with a raw-rate trace, and a matching number of intervals per day for each clock. No production file is edited. Each reach starts empty and receives only the preceding reach's accepted endpoints. There is no sediment step.

[summary.csv](summary.csv) has one row per case. The scratch replay writes per-reach `trace.csv` and `split.csv`, raw 609 endpoints on stderr and `results.txt`. The `lower` case is the last six links of the real path. `fixed_ref_s` uses half the original crest on every link, and `local_ref_s` uses half each incoming crest. The `above` and `negative` trace columns count raw rates above accepted rates and below zero. They include tiny recession ordinates.
