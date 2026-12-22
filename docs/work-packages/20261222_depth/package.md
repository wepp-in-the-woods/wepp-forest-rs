# Stage 2A.4 · Integrated Green–Ampt depth reuse

**Integrated in `d963bd76` · 22 December 2026.** Deck 1 fell from
4.82 to 2.33 seconds over the same five-year history. The new paired
ratio is 2.74× native Forest, below the [4× per-deck limit](../../requirements/distributed-hydrology-performance.md#runtime).
The [trial](../20261222_ponding/package.md) and production build both
cut the time on this deck by about half.

## Full performance series

| Group | Deck | Native s | Standard Rust s | Distributed s | Paired ratio to native |
|---|---:|---:|---:|---:|---:|
| Development | 1 | 0.849 | 0.401 | 2.330 | 2.74× |
| Development | 925 | 1.002 | 0.165 | 1.217 | 1.22× |
| Development | 1641 | 0.843 | 0.634 | 0.892 | 1.06× |
| Development | 1617 | 0.147 | 0.270 | 0.458 | 3.12× |
| Development | 1660 | 0.143 | 0.262 | 0.460 | 3.21× |
| P11 without chemistry | 1617 | 0.159 | 0.134 | 0.265 | 1.78× |
| P11 without chemistry | 1660 | 0.144 | 0.119 | 0.262 | 1.88× |
| Challenge | 459 | 0.727 | 0.543 | 1.228 | 1.69× |
| Challenge | 485 | 0.964 | 1.235 | 33.890 | 35.16× |
| Challenge | 1143 | 2.276 | 0.583 | 51.880 | 22.79× |

All 93 runs completed. The five development decks had a median of
**2.74× native**, down from [2.92×](../20261222_shear/package.md#runtime-against-native-forest).
All five met the 4× limit, and the 2× median target remains open.
The nearest-rank p95 was 3.21×. The worst individual pair was
3.31× and the ratio of summed times was 1.79×. The median
was 1.76× standard Rust. The historical Stage 1 trial took
5.48× the current time by median paired comparison.

The full P11 histories cost an extra 0.193 s on 1617 and 0.198 s on
1660 by difference of distributed medians. Both fell below 2× native
with chemistry disabled. Those runs measure the additional work and
are excluded from the score.

Each challenge has one diagnostic pair outside the development score.
Compared with the [previous run](../20261222_shear/scores.csv),
485 went from 37.45 to 33.89 s and 1143 went from 53.52 to 51.88 s.
Native times fell too. Ratios changed from **35.73× to 35.16×** on
485 and **22.83× to 22.79×** on 1143. Both remain well over 4×.
One pair per challenge cannot establish a small speedup or regression.

Two short runs showed a large gap between wall and CPU time.
The first measured standard Rust run on 1 took 0.672 s for 0.400 CPU s.
The second distributed run without chemistry on 1617 took 0.553 s for
0.270 CPU s. Both observations are retained. Neither enters the
full development ratios against native Forest.

## Why 485 and 1143 respond differently

The [original solver probe](../20261222_ponding/methods.md#what-was-counted)
measured actual ponded-depth calls before reuse. The same solver
arguments repeated frequently, but only a small fraction of all strip
visits required a solve on the long challenges.

| Deck | Strip visits | Ponded solves | Solves / visits | Exact repeats | Solves avoided | Bisections avoided |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 7,608,520 | 1,742,497 | 22.90% | 1,715,183 | 98.43% | 70,322,503 |
| 485 | 117,079,515 | 1,226,032 | 1.05% | 998,634 | 81.45% | 40,943,426 |
| 1143 | 91,633,504 | 880,137 | 0.96% | 343,557 | 39.03% | 14,085,183 |

[Counts on the two challenges](counts.csv) agree with the pattern
in the [original cycle profile](../20261222_profile/package.md#where-the-cycles-went).
Ponded infiltration accounted for 48% of sampled cycles on 1,
4.8% on 485 and 2.5% on 1143 in that earlier build. Those percentages
predate both the shear and depth optimizations.

## Implementation and checks

The [wave loop](../../../src/continuous/wave.rs#L304-L324) keeps
one result per accepted step. On an exact bit match for driving depth,
starting front and suction it returns the previous solved depth.
A miss solves again and replaces the result. Each strip applies
[its own supply and soil limits](../../../src/event/ponding.rs#L51-L92),
then advances its front, storage and transfers. The 2 m target,
adaptive 60 s ceiling and WEPP erosion equations are unchanged.

- [Two regressions](../../../src/continuous/wave.rs#L416-L461)
  check exact repeats, a one-bit change in each argument and different
  local limits at identical solver inputs. They took under 0.01 s
  together. The locked workspace passed 650 tests with five ignored,
  the release library passed 419 with one ignored and Python passed 59.
- All eight distributed histories reproduced [92 output files](../20261222_controls/products.csv)
  and all eight [independent audit tables](../20261222_controls/package.md#conservation)
  byte for byte. The six-year confluence routed the frozen passes
  with one and eight workers. Each run reproduced all 19 files.
- The [cross-build comparison](compare.py) matched every report and
  requested chemistry ledger across all 62 timed Rust runs, including
  standard Rust and common-work P11, against the previous shear build.

[Commands and revisions](methods.md) · [Raw runs](raw.csv) ·
[Deck scores](scores.csv) · [Group scores](groups.csv)

## Next action

Profile chemistry on 1617 and 1660 with the full P11 consumers enabled.
Separate the cost of computing loads, tracking sources and writing
reports. Keep both full histories in the development score. Recheck
where 485 and 1143 spend time on the integrated build before changing
the sediment calculation. Keep A06, the archive, H2637 and P181 on hold.
