# Stage 2A.4 · Repeated ponded infiltration solves

**Recommend adopting the one-result trial · 22 December 2026.**
On the five-year deck 1 history, reusing an exactly repeated
Green–Ampt depth cut wall time by **50.8%**. The median paired ratio
fell from **6.08× to 2.99× native Forest**. All four trial pairs were
below the [4× per-deck limit](../../requirements/distributed-hydrology-performance.md#runtime).
The 2× median target remains open. This single-deck diagnostic leaves
production unchanged.

## Where the work went

The [alfalfa deck](../20261221_hydrology_architecture/cases.csv) has
one OFE with 68 strips at the 2 m target. Over 1,826 days there were
111,890 water steps and 7,608,520 strip visits. Of those visits,
5,866,023 already bypassed the depth solver. Every remaining call
expanded the bracket once and performed 41 bisections.

| What limited intake on a solved strip | Calls | Same inputs as previous solve in step |
|---|---:|---:|
| Infiltration capacity | 1,739,494 | 1,714,178 |
| Available water | 3,003 | 1,005 |
| Remaining soil room | 0 | 0 |
| Tie for minimum | 0 | 0 |
| All | 1,742,497 | 1,715,183 |

Supply limited just **0.17%** of the solved visits. Testing for that
case before solving offers little opportunity here. Instead, 98.43% of
calls repeated the exact driving depth, starting front and suction of
the previous call within that step. In 23,442 steps all 68 strips
called the solver with a single identical input triple.

There were 85,123 steps with zero calls, 26,220 with one distinct
input and 547 with two. Retaining the last result covered every
repetition found by storing the full set of keys in a step. The
trial therefore requires 27,314 solves and 1,119,874 bisections,
down from 71,442,377 bisections. [Step counts](steps.csv) ·
[Solver counts](solves.csv) · [Counting rules](methods.md#what-was-counted)

## Trial and verification

The [trial](last.patch) starts each water step with no saved result.
It compares the bits of all three solver arguments and reuses only
the returned depth on an exact match. Each strip still determines
its own intake from capacity, soil room and supply and then updates
its own front, water and transfers. No tolerance, solver iteration,
mesh, clock or sediment relationship changed.

- The [shadow replay](shadow.patch) matched the fresh calculation on
  all 7,608,520 visits, including the ponding flag and the binary64
  bits of front, retained and mobile water, entry, excess,
  reinfiltration and capture.
- All eight controls reproduced the [92 release files](../20261222_controls/products.csv)
  and all eight independent audit tables byte for byte, including
  [water, sediment and chemistry](../20261222_controls/package.md#conservation).
  Deck 1 alone has zero sediment export, so the other seven controls
  matter for that check.
- The trial release library passed 417 tests with one ignored.

## Full-history wall times

| Build | Median s | Range s | Median / native | Worst / native | Summed / native |
|---|---:|---:|---:|---:|---:|
| Native Forest | 0.792 | 0.772–0.859 | 1 | 1 | 1 |
| Standard Rust | 0.399 | 0.384–0.416 | — | — | — |
| Distributed baseline | 4.813 | 4.794–4.822 | 6.08× | 6.23× | 5.98× |
| Distributed trial | 2.371 | 2.346–2.380 | 2.99× | 3.04× | 2.94× |

The paired reductions ranged from 50.4% to 51.2%. Relative to
standard Rust the paired median fell from 12.05× to 5.97×.
The historical 32-strip Stage 1 median divided by the current
median went from 0.46× to 0.93×. The production five-deck score
remains [the previous measurement](../20261222_shear/package.md#runtime-against-native-forest).
[All runs](timing.csv) · [Methods and reproduction](methods.md)

## Next action

Integrate the one-result reuse in the wave loop with a focused
regression for an exact repeat, a one-bit change in each argument
and different supply or room at identical solver inputs. Keep the
result local to one accepted step. Repeat the eight controls and
paired performance series, checking for overhead on decks with fewer
repeats. Keep P11 chemistry as a separate measurement. A06, the
archive, H2637 and P181 remain on hold.
