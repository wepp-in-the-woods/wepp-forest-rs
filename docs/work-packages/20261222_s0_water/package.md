# S0 · Distributed hillslope water performance

**PASS · 22 December 2026.** The final five-deck median was **0.980×**
native. All eight deck scores passed. Deck 485 was closest to the
4× ceiling at **3.917×**. The change preserved all observed water
histories and the coupled output checks. S1 can use the accepted
distributed flows with the existing Wave-1 solver.

[Reproduction and scope](methods.md) · [Water profiles](profile.md) ·
[Build hashes](builds.sha256) · [Requirements](../../requirements/distributed-hydrology-performance.md)

The numerator is a scratch water projection of the shared production
model in `3cce5d268b7dd539bcec2dc19b7c7d7eba9f0850`. The denominator
is native hourly Forest at `b96bfced25b7388e930100693f5549df93375a99`
including its erosion and requested reports. Rust excludes erosion,
sediment, chemistry and their dedicated outputs. It retains rill
geometry and water fields of mixed products. A frozen mineral-presence
bit per OFE-day preserves report eligibility at zero shear. This
conditional cost applies to the eight verified histories. The private
water projection cannot be used as a coupled pass.

## Paired wall times

Each series contains 64 completed executions, including warm-ups.
The ratios are medians of within-round wall ratios. Seconds are
medians by executable. Each series has fresh native observations.
The final three rows are outside the development median.

| Deck | Baseline s | Baseline × | Storage only × | Both × | Final native s | Final water s | 4× budget s | Final × |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0.783 | 0.975 | 1.011 | 0.909 | 0.766 | 0.758 | 3.063 | 0.980 |
| 925 | 0.946 | 0.952 | 0.957 | 0.940 | 0.961 | 0.944 | 3.846 | 0.950 |
| 1641 | 0.793 | 0.947 | 0.937 | 0.974 | 0.870 | 0.777 | 3.479 | 0.894 |
| 1617 | 0.196 | 1.387 | 1.354 | 1.379 | 0.151 | 0.213 | 0.605 | 1.406 |
| 1660 | 0.191 | 1.236 | 1.336 | 1.363 | 0.150 | 0.194 | 0.599 | 1.360 |
| 459 | 0.954 | 1.276 | 1.337 | 1.342 | 0.728 | 0.938 | 2.913 | 1.287 |
| 485 | 5.803 | 6.116 | 4.503 | 3.903 | 0.954 | 3.738 | 3.816 | 3.917 |
| 1143 | 5.129 | 2.310 | 2.338 | 2.036 | 2.189 | 4.401 | 8.758 | 1.997 |

| Series | Measurements | Per-deck budgets and ranges | Group statistics |
|---|---|---|---|
| Handoff | [Raw](b0/raw.csv) | [Scores](b0/scores.csv) | [Groups](b0/groups.csv) |
| Storage only | [Raw](b1/raw.csv) | [Scores](b1/scores.csv) | [Groups](b1/groups.csv) |
| Both reductions | [Raw](b2/raw.csv) | [Scores](b2/scores.csv) | [Groups](b2/groups.csv) |
| Final rebuild | [Raw](final/raw.csv) | [Scores](final/scores.csv) | [Groups](final/groups.csv) |

Deck 485 was the sole baseline miss. Its final median was 3.738 s,
down 35.6% from 5.803 s. It had **0.079 s of headroom** against
four times the native median. Individual ratios were 3.919, 3.903
and 3.762 in the first complete two-change series and 3.874,
4.032 and 3.917 in the final series. Round two paired the fastest
native time (0.934553 s) with the slowest water time (3.767755 s).
Both processes were within 1 ms of CPU time. The variation matters
for planning, even though both independent deck medians pass.
The largest earlier scheduling gap was 0.243 s on native deck 1
in the first two-change series. The final series repeated all decks.
No observations were discarded.

The final 1617 water run in round two took 0.344 s wall against
0.201 s CPU. Its 2.057× individual pair is retained. The other two
pairs were 1.341× and 1.406×. All three are below the individual
deck limit, and the three other development decks below 1× determine
the median independently of this delay.

| Final group | Median × | Nearest-rank p95 × | Worst pair × | Ratio of sums × |
|---|---:|---:|---:|---:|
| Five development | 0.980 | 1.406 | 2.057 | 1.006 |
| All eight | 1.324 | 3.917 | 4.032 | 1.768 |

## Frozen decision rule

**Protocol frozen 22 December 2026** at `03112549cd545465a3acf4496863b7c715babaa3`.
The [integrated timings](../20261222_depth/package.md) include erosion
and are context only. Use the [archived manifest](../20261221_hydrology_architecture/cases.csv),
[windows](../20261221_hydrology_architecture/protocol.md) and
[corrected controls](../20261222_controls/package.md). Retain 2 m,
adaptive 60 s steps, full preceding histories and all hydrologic outputs.

Use CPU 6, one worker, one warm-up then three alternating paired rounds
on every deck. Each round pairs a clean water build with a fresh
unmodified hourly Forest run including native erosion and requested
reports. Include startup, parsing, model execution and writing. Exclude
build, staging, observation and checking. Require exact water equivalence
and independent water conservation before timing. Use median paired wall
ratios, nearest-rank p95, worst pair and ratio of sums. Report development
and all-eight summaries separately. The median on 1, 925, 1641, 1617
and 1660 must be ≤2× and every individual deck score including 459,
485 and 1143 must be ≤4×. Every run must complete. No coupled timing
gate until after S4. Stop before S1.

## Equivalence and independent closure

The final same-revision comparison and the handoff have identical
[water observations](verified.csv), [window budgets](budgets.csv)
and [local checks](local.txt). The histories include 25,934 hill-days,
76,342 OFE-days, 14,878,620 advances and 246,815,922 strip visits.
The observed water build had zero calls to the sediment route, WQ
advance and mineral history push. The coupled control recorded 76,342,
6,576 and 5,653,342 respectively. Both wrote 25,986 pass days including
common-year padding. The accepted packet order, hour and ten-minute
delivery, peak magnitude and timing, terminal stocks, day management
and all retained report fields agreed. See the [methods and limitations](methods.md).

All 3,708 consecutive weeks including partial weeks, 12 focal windows
and eight full histories passed. No scale was zero. The largest
relative residual was **2.04 × 10⁻¹³** on 485 in 2008/327–333,
a signed −1.2143 × 10⁻¹¹ m³ on 59.6202 m³. The largest focal relative
residual was 2.60 × 10⁻¹⁴ on 485 in 2011/104–111. Its full history
closed to −5.804 × 10⁻⁹ m³ and successive weekly residuals summed to
−5.784 × 10⁻⁹ m³. The conservative binary32 error bound exceeds
10⁻⁷ of scale on every window. The observations meet the target
without clipping or compensation. The bound alone cannot guarantee
that result on other inputs.

The [production replay](methods.md#production-and-consumer-checks)
matched all [92 files](../20261222_controls/products.csv) and all
eight frozen tables, including five-class sediment, sources, strict
pass readback and both P11 ledgers. All 136 files in the 12 standard
and common-work compatibility runs matched. The six-year confluence
reproduced 19 files with one worker and again with eight. The
workspace passed 653 tests with five ignored and the release library
passed 422 with one ignored. Formatting, the three new strip tests,
59 Python tests and four Rust clock checks passed.

## Historical timing context

Seconds below come from the [previous integrated comparison](../20261222_depth/scores.csv),
the development [Stage 1 trial](../20261221_hydrology_architecture/base.csv)
and the [challenge manifest](../20261221_hydrology_architecture/cases.csv).
Development values are medians. Challenges used one pair for the
previous integrated comparison and concurrent Stage 1 work.
These runs included other consumers and have no role in the S0 gate.

| Deck | Standard Rust s | Stage 1 trial s | Coupled 2 m s |
|---|---:|---:|---:|
| 1 | 0.401 | 2.203 | 2.330 |
| 925 | 0.165 | 3.618 | 1.217 |
| 1641 | 0.634 | 4.876 | 0.892 |
| 1617 | 0.270 | 9.867 | 0.458 |
| 1660 | 0.262 | 10.219 | 0.460 |
| 459 | 0.543 | 40.362 | 1.228 |
| 485 | 1.235 | 155.086 | 33.890 |
| 1143 | 0.583 | 89.875 | 51.880 |

## Handoff

The seven standalone subhourly tests also passed at the model commit.
The work stays local on `feature/distributed-hillslope-hydrology`.
The handoff had a revised roadmap and two stashes. The S0 documentation
commit retains that roadmap direction and advances its status. Both
stashes remain untouched. No push, deployment or default change.

Start S1 from the production water in `3cce5d26` and
[existing Wave-1 erosion](../../../src/continuous/erosion.rs).
Preserve accepted water timings and the WEPP constitutive relationships.
S1 has not started. Revisit the coupled budget after S4 and profile
P11 chemistry in S5. A06, the full archive, H2637, P181 and the
240-control suite remain outside this replay.
