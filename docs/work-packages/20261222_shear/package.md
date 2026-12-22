# Stage 2A.4 · Strip shear and shared Yalin terms

**Retain both changes · 22 December 2026.** In single diagnostic runs,
the combined changes reduced time by 24% on 485 and 21% on 1143.
The 2 m grid, adaptive 60 s ceiling and WEPP equations remain unchanged.
The [performance targets](../../requirements/distributed-hydrology-performance.md#runtime)
remain open.

| Deck | Baseline s | Single shear s | Plus shared Yalin s | Total reduction |
|---|---:|---:|---:|---:|
| 485 | 51.30 | 40.10 | 38.85 | 24.3% |
| 1143 | 70.01 | 57.13 | 55.12 | 21.3% |
| 459 | 1.41 | 1.38 | 1.31 | 7.6% |

The [paired histories](challenge.csv) ran serially in build order.
Reusing the first shear result accounted for most of the gain. The
additional 3–4% on the two long histories is small enough that host
variation could explain part of it. The shared implementation also
removes duplicate interpolation code. [Methods and reproduction](methods.md)

## What is shared

- **Shear.** [The first solve](../../../third_party/openwepp/erosion/erosion_operands.rs#L805-L839)
  already uses the grown and capped rill width. At exactly equal gradients
  its result supplies both shear values. Distinct slopes still get separate
  depth iterations. Hourly width updates and critical shear are unchanged.
  The [test](../../../third_party/openwepp/erosion/erosion_operands.rs#L948-L976)
  compares both outputs with separate solves for fixed, growing and capped
  widths, including adjacent representable gradients.
- **Yalin.** [One module](../../../src/yalin.rs) now computes the critical
  Shields parameter and dimensionless particle contribution for both
  callers. It evaluates the logarithms of the eight fixed table coordinates
  once. Particle Reynolds number, interpolation, excess shear and the
  [stable Yalin factor](../../../src/lib.rs) still follow current conditions.
- **Caller-specific calculations.** [Hillslopes](../../../third_party/openwepp/erosion/erosion_operands.rs#L510-L565)
  use SI units, soil fractions, sand adjustment and capacity shares.
  [Channels](../../../src/channel_capacity.rs) retain customary units,
  the near-zero Reynolds guard and load-dependent redistribution. R3 still
  updates sediment twice per accepted MC4 interval.

## Numerical checks

Each build after the baseline reproduced all [92 reference files](../20261222_controls/products.csv)
and all eight independent audit tables, covering 25,934 hill days,
3,708 weeks, 12 event windows and both P11 ledgers. The six-year
[three-reach confluence](../20261222_outlet_clock/package.md) reproduced
all 19 watershed files with one and eight workers. Standard Rust reports
also matched the [previous profile](../20261222_profile/package.md).

The [direct comparison](grid.rs) found exact agreement across 17,028
Reynolds inputs for both capacity routines. For the [native MR09 probe](../20261216_mr09_sediment/check-transport.sh),
Forest `b96bfced` gave 0.171905801 m width, 21.4429588 Pa shear
and 3.01923060 kg/(m s) capacity. Rust gave 0.17190580094858107 m,
21.442963438265117 Pa and 3.019231648321897 kg/(m s). The existing
native-precision check passed for all five shares as well.

**Inherited discontinuity.** Forest `src/shield.for` extrapolates above
the final knot from the linear ordinate 0.057 and then exponentiates.
At particle Reynolds number 1000 the critical parameter is about 0.057.
At the next higher binary64 value it is 1.0586558103955002. Both earlier
implementations already had this jump. Its physical rationale is unknown.
A [scratch assertion](range.sh) checked every call in all eight
distributed histories and the six-year confluence. None entered that
extrapolation branch. Leave any change to the extrapolation for separate
scientific review.

The locked workspace passed 648 tests with five ignored. The release
library passed 417 with one ignored. The two focused tests took under
0.01 s together. They guard against reusing a shear for distinct slopes
and selecting the wrong interpolation interval at a knot.

## Runtime against native Forest

The [93-run series](raw.csv) followed the [baseline protocol](../20261222_profile/methods.md#timing).
The [challenge results](scores.csv) were 35.73× native on 485,
22.83× on 1143 and 1.48× on 459. Each is one fresh comparison. They
are excluded from the five-deck score.

The first [development median](groups.csv) was 3.24×. Host contention
affected the timings. On deck 1 the last distributed run took 10.93 s
of wall time for 5.11 CPU seconds. On 1660 one run took 1.18 s for
0.51 CPU seconds. Retain all observations and [repeat the 84 executions](repeat_raw.csv)
for the five development decks and the two P11 controls without chemistry.

The [repeat median](repeat_groups.csv) was **2.92× native**. P95 was
6.04×, the worst pair was 6.11× and summed time was 2.65× native.
The median was 1.73× standard Rust. The historical Stage 1 trial took
5.34× the current time by the same median comparison. The two series
straddle the previous 3.17× development median. No precise change in
that median can be attributed to the optimizations.

| Deck | Native s | Distributed s | Paired ratio |
|---|---:|---:|---:|
| 1 | 0.798 | 4.821 | 6.04× |
| 925 | 0.984 | 1.159 | 1.16× |
| 1641 | 0.847 | 0.913 | 1.08× |
| 1617 | 0.145 | 0.455 | 3.14× |
| 1660 | 0.155 | 0.452 | 2.92× |

[Repeat scores](repeat_scores.csv) include P11 without chemistry at
1.73× and 1.66×. Full P11 runs remain in the scored population.

## Next action

Measure how often successive strip calls on 485 and 1143 have exactly
equal discharge, width, slope and cover, and how often they repeat the
same shear for an unchanged particle mixture. Compare the potential
saving with moving invariant particle and cover terms out of the loop.
Require exact outputs and unchanged budgets. Keep ponded infiltration
on 1 and chemistry on P11 as separate performance questions. Keep A06,
the archive, H2637 and P181 on hold.
