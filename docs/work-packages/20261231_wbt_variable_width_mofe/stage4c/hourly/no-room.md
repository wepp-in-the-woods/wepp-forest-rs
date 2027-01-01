# Strip updates with no room for infiltration

1 January 2027 · Blackwood 350 and 548 · 1980–2025 · [Work package](../../package.md) · [Profile](profile-pair.md) · [Five-hill comparison](lookup.md)

**Carry the zero-room calculation into the next combined test.** It reduced median mapped CPU by 5.6% on 350 and 1.6% on 548. Both mapped hills ran faster on every matched core. Also skipping empty strips improved 350 further, but gave mixed results on 548. Leave that second change out of the next trial. Neither candidate reached the 1.50 paired target.

## What can be simplified?

The [connected surface calculation](../../../../../src/continuous/wave.rs) credits the upstream transfer before each strip update. The [infiltration calculation](../../../../../src/event/ponding.rs) already avoids the Green–Ampt inversion when the remaining soil room is zero. It still works through the ordinary onset, entry and retention calculations. These scratch substitutions use two exact conditions.

1. **Zero soil room** (`full`). When remaining room equals zero, entry and reinfiltration are zero. Combine rain with local retained water, fill depression storage and add the surplus to moving water. If local water falls short, capture only the available part of moving water needed to fill the depression. Keep the usual dry-gap reset, discharge split and runon records. The room test applies to the current strip at the current step. Any positive capacity, even 10⁻²⁴ m, retains the intake calculation.
2. **Also skip empty strips** (`dry`). First check that both mobile supply including the incoming transfer and local water are zero. Clear ponding and the outgoing transfer, clear any recorded spill and mixing fractions, and reset the wetting front only during a true dry gap. This test can also apply when there is soil room. With any positive supply the ordinary or zero-room calculation runs.

No threshold, change of mesh or change in time resolution is involved. In the [earlier counts](profile-pair/work.csv), zero room occurred on 140.68 million of 385.17 million G2 visits on 350 and 30.64 million of 144.48 million on 548. The empty-strip test applied on 66.24 million and 15.19 million G2 visits respectively, overlapping the zero-room cases on 1.70 million and 0.11 million visits.

## Timing

All pairs give G2 / rectangle. The [control](discharge.md) uses the original bounded infiltration increment and universal discharge lookup. The erosion solver is unchanged for all three methods. Times are medians of six complete processes per method and profile. RSS is the largest peak per worker.

| Hill | Method | CPU s | Wall s | Peak RSS MiB | CPU ratio |
| --- | --- | ---: | ---: | ---: | ---: |
| 350 | Control | 46.970 / 19.070 | 47.010 / 19.075 | 94.27 / 74.29 | 2.463 |
| 350 | Zero soil room | 44.340 / 18.795 | 44.365 / 18.810 | 94.27 / 74.29 | 2.359 |
| 350 | Also skip empty strips | 43.985 / 18.600 | 44.000 / 18.640 | 94.64 / 74.38 | 2.365 |
| 548 | Control | 30.555 / 12.505 | 30.560 / 12.520 | 87.26 / 69.07 | 2.443 |
| 548 | Zero soil room | 30.055 / 12.285 | 30.070 / 12.295 | 87.27 / 69.07 | 2.446 |
| 548 | Also skip empty strips | 30.085 / 12.370 | 30.090 / 12.375 | 87.26 / 69.24 | 2.432 |

The zero-room change saved 2.63 G2 CPU seconds on 350 and 0.50 on 548. The rectangles also sped up. On 350 the remaining gap to the paired target fell from 18.37 to 16.15 s. On 548 the gap fell from 11.80 to 11.63 s while the CPU ratio edged up because the rectangle saved a slightly larger percentage.

Skipping empty strips saved another 0.355 s by difference of medians on G2 350. It was faster than the zero-room calculation alone on all six matched cores there and only one of six on G2 548. On rectangular 350 the empty-strip version ranged from 18.46 to 19.50 CPU seconds. The added step reduced the gap to the paired target by less than 0.10 s on either hill.

Measure the zero-room calculation with the [two Wave-1 changes](profile-pair.md#testing-the-earlier-wave-1-changes) on the five hill pairs before deciding on adoption. Their separate savings may overlap. The watershed remains on hold.

The [individual observations](no-room/trials.csv), [ranges](no-room/comparison.csv), [paired budgets](no-room/paired.csv) and [repeat comparisons](no-room/sensitivity.csv) include both pairings by physical core and by simultaneous run on one socket. Meeting the 1.50 ratio requires saving the excess G2 time plus 1.50 times any additional rectangular saving.

## Numerical checks

The [focused check](no-room/audit.csv) exercised 90,720 intervals with one or five strips, each configuration with and without runon tracking. It used zero and positive room, level and draining surfaces, empty and previously wetted fronts, mixed incoming flow and rainfall, stored water and values immediately below, at and above depression capacity. Nonzero values prefilled the reporting buffers so stale records would be visible. Both candidates matched the control bit for bit for all final cells, remaining soil room, flux totals, strip transfers and mixing fractions. Independent checks on water balance, storage limits, capture, spill and dry reset passed. The largest relative water balance residual was 5.79 × 10⁻¹⁶ or less.

Each of the 72 full runs reproduced all ten output files and the model log from the corresponding validated lookup run byte for byte. The five water ledgers passed for all 16,802 days. [Physical totals and peaks](no-room/physical.csv) come from one control per profile. Independent pass decoding checked nonnegative interval volumes and class loads, daily water and class sums, total sediment and bottom drainage against the recharge records. Equality of reported results leaves unreported internal state outside this full-history comparison.

## Replay

The scratch trees used Forest-RS `8fdb895a` with the same bounded infiltration and direct discharge substitutions as the [paired profile](profile-pair.md#measurement-and-replay). The control SHA-256 was `4fd5114cd9514b1aed7867969e79d6c93c551155a664b61fdd6a12385e01d3ca`. Only Wave::interval changed in the candidates. Cargo built all binaries in release mode. The [frozen decks](../speed/decks.json) used identical histories and outputs within each profile.

Three panels each launched 24 processes, one model worker per physical core across both Xeon E5-2697 v2 sockets. Each socket ran all three methods on the four profiles concurrently. Rotating the assignments gave every method the same six cores per profile. GNU time measured elapsed seconds, user plus system CPU and peak RSS. Each run had a 180 s limit.

The local archive `/home/workdir/scratch/blackwood-no-room.6N2ZKtFn/no-room.tar.gz` contains the decks, substitutions, checks, logs and analysis. From a fresh extraction on the study host with cached Cargo dependencies and the project Python environment, run `bash reproduce.sh /home/workdir/wepp-forest-rs`.
