# Stage 2A.4 · Where the 2 m model spends time

**Profile complete · 22 December 2026.** The five development decks
took a median **3.17× native Forest**. The two expensive challenges took
**47.23× on 485** and **28.79× on 1143**. The [2× median and 4× per-deck
targets](../../requirements/distributed-hydrology-performance.md#runtime)
remain open. Keep the 2 m mesh and 60 s ceiling for development.

The first optimization to test is removing a repeated shear calculation
within each strip. It accounts for roughly one fifth of sampled cycles
on both expensive challenges. This change alone cannot bring them under 4×.
No solver, equation, threshold or production setting changed in this study.

## Full-history costs

| Group | Deck | Native s | Standard Rust s | Distributed s | Distributed / native |
|---|---:|---:|---:|---:|---:|
| Development | 1 | 0.836 | 0.418 | 5.585 | **6.68×** |
| Development | 925 | 1.058 | 0.176 | 1.294 | 1.21× |
| Development | 1641 | 0.943 | 0.672 | 0.990 | 1.08× |
| Development | 1617 | 0.162 | 0.301 | 0.512 | 3.17× |
| Development | 1660 | 0.158 | 0.289 | 0.501 | 3.20× |
| Challenge | 459 | 0.825 | 0.583 | 1.349 | 1.63× |
| Challenge | 485 | 1.013 | 1.334 | 47.824 | **47.23×** |
| Challenge | 1143 | 2.405 | 0.646 | 69.242 | **28.79×** |

Development results are medians of three rounds after warm-up. Ratios
use paired runs. Challenges are single diagnostic runs, excluded from
the score. The development p95 was 6.68×, the worst pair was 6.95×
and the ratio of summed times was 2.83×. The median was 1.73× standard
Rust. Historical Stage 1 trials took a median 4.89× the current time.
Deck 1 regressed against that historical trial, which used 32 strips.
The current model uses 68 strips on that OFE.

**P11 chemistry matters to the median.** Without the additional water
quality work, 1617 took 0.290 s (1.85× native) and 1660 took 0.283 s
(1.82×). The extra chemistry, tracking and reporting added 0.223 s and
0.218 s respectively by difference of medians. Keep full output in the
score. Native lacks equivalent chemistry reports.

All 93 timed executions completed. Every distributed run with full
reporting reproduced its subset of the [92 reference files](../20261222_controls/products.csv),
including chemistry. Both profiling passes on each sampled deck also
matched. The [independent budget checks](../20261222_controls/package.md#conservation)
apply to that same executable. Instrumented simulations were excluded
from all timings.

[Methods and reproduction](methods.md) · [Raw times](raw.csv) ·
[Deck scores](scores.csv) · [Group scores](groups.csv)

## Where the cycles went

The [call stacks](stacks.csv) attribute math library work to its callers.
Each percentage uses the full run's sampled user-space cycles. The table
shows selected groups. [Flat symbols](symbols.csv) give a separate check.

| Deck | First strip shear | Second strip shear | Yalin | Ponded depth | Water quality |
|---|---:|---:|---:|---:|---:|
| 485 | 22.9% | 20.2% | 27.7% | 4.8% | — |
| 1143 | 20.0% | 18.1% | 37.1% | 2.5% | — |
| 1 | 9.9% | 7.9% | 17.4% | 48.0% | — |
| 1617 | 1.5% | 1.9% | 6.6% | 1.1% | 27.6% |
| 1660 | 2.7% | 2.2% | 5.3% | 1.3% | 32.9% |

- On 485 and 1143, [each flowing strip](../../../src/continuous/erosion/timed.rs#L354-L370)
  supplies the same gradient for both slopes. The [two-slope routine](../../../third_party/openwepp/erosion/erosion_operands.rs#L809-L858)
  first establishes the width, then solves the depth iteration again
  at that width for the end slope. The strip reads only the first shear
  and the width. The compiler retained both calls. The second call's
  cycle share measures work present in this build. Actual speedup needs
  a paired experiment.
- The [Yalin calculation](../../../third_party/openwepp/erosion/erosion_operands.rs#L538-L591)
  depends on current shear and particle properties. Only terms constant
  across the OFE's steps are candidates for reuse without changing results.
- The expensive development case is different. On deck 1 the
  [ponded depth solve](../../../src/infiltration.rs#L37-L70) accounts for
  almost half the cycles. On P11 the timing comparison is more informative
  than fine differences between stack percentages from under 500 samples.

## Next action

Test a single shear evaluation for the strip calculation. Preserve the
first evaluation's width growth, spacing cap, checks and shear floor.
Keep separate slopes for callers that need them and retain hourly width
updates. Check fixed and temporary widths against the existing calculation,
then compare every reference file, independent balances and paired times.
Keep the WEPP relationships, numerical precision and step selection fixed.
A06, the archive, H2637 and P181 remain on hold.
