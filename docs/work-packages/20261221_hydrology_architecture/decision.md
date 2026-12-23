# A05 architecture decision · 21 December 2026

**Retain physical sizing as a research option and the sparse consumer
history in the distributed trial. No spacing qualifies for A06.**
The 20 m experiment met the development median goal and every measured
deck stayed below the limit after A04. It changed erosion decisions.
Water missed 10⁻⁷ even on the frozen reference. Keep the fixed 32-strip
reference available and the production selector unset.

## A01–A04 cost

[Protocol and commands](protocol.md) · [Deck scores](scores.csv) · Raw
[baseline](base.csv), [sweep](sweep.csv), [20 m pair](paired.csv) and
[5 m follow-up](refine.csv). Entries are median paired wall ratios to
native hourly Forest. With five decks, nearest-rank p95 is the maximum
deck median. Worst is the slowest individual ratio. Sum uses every
scored repetition. Values above 4× require review even near the boundary.

| Build | 1 | 925 | 1641 | 1617 | 1660 | Median | p95 | Worst | Sum |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Frozen 32 | 2.781 | 3.705 | 5.926 | 60.845 | 60.942 | 5.926 | 60.942 | 68.093 | 10.504 |
| A03 1 m | 22.770 | 6.805 | 2.271 | 6.730 | 6.809 | 6.805 | 22.770 | 23.731 | 9.637 |
| A03 2 m | 7.457 | 3.107 | 1.649 | 4.608 | 4.925 | 4.608 | 7.457 | 7.831 | 4.002 |
| A03 5 m | 2.530 | 1.525 | 1.351 | 3.830 | 4.139 | 2.530 | 4.139 | 4.427 | 2.004 |
| A03 10 m | 1.555 | 1.073 | 1.234 | 3.747 | 4.008 | 1.555 | 4.008 | 4.288 | 1.557 |
| A03 20 m | 1.090 | 0.792 | 1.213 | 3.993 | 4.005 | 1.213 | 4.005 | 4.061 | 1.337 |
| A04 20 m | 0.975 | 0.481 | 0.932 | 3.116 | 3.315 | 0.975 | 3.315 | 3.362 | 0.999 |
| A04 5 m | 2.310 | 0.809 | 1.080 | 3.345 | 3.273 | 2.310 | 3.345 | 3.355 | 1.562 |

A03 at 1 m makes the 135.9 m agricultural plane expensive. It advances
136 cells with 25,945 CFL cuts versus 32 cells with no CFL cuts.
For the short P11 reaches, 20 m reduces roughly 480,000 CFL cuts to one
or zero. The same geometry results at 10 m. Small timing differences
there are repeat variability. On those two decks, A04 at 20 m takes
0.477 and 0.471 s, respectively 1.75× and 1.80× unselected Rust and
20.67× and 20.74× faster than the frozen trial. Without the Rust WQ
tables the median times are 0.249 and 0.246 s, 1.69× and 1.73× native.
The roughly 0.23 s incremental cost matters for the 2× goal.
See [common scores](common_scores.csv) and [paired common runs](common4.csv).
Single-host results include background load. They cannot establish
archive-wide cost or throughput.

### From physical resolution to measured work

For each management element take ceil(L/dx target), at least one,
and divide its entire physical length evenly. Actual dx below is in
metres, unweighted across the 12 development OFEs. P11 counts apply
to each of 1617 and 1660. All three sites on 459 get one cell at 20 m,
all three on 485 get two, and all five on 1143 get three.

| Target | 1 | 925 | 1641 | P11 | Min | Median | Max |
|---|---:|---|---|---|---:|---:|---:|
| Fixed | 32 | 32/32 | 32/32/32 | 32/32/32 | 0.1125 | 0.200 | 4.247 |
| 1 | 136 | 54/54 | 6/5/40 | 8/4/4 | 0.900 | 0.907 | 0.999 |
| 2 | 68 | 27/27 | 3/3/20 | 4/2/2 | 1.523 | 1.800 | 1.999 |
| 5 | 28 | 11/11 | 2/1/8 | 2/1/1 | 2.800 | 3.600 | 4.953 |
| 10 | 14 | 6/6 | 1/1/4 | 1/1/1 | 3.600 | 6.400 | 9.905 |
| 20 | 7 | 3/3 | 1/1/2 | 1/1/1 | 3.600 | 6.400 | 19.810 |

[Work counters](work.csv) show why shortening the history helps. At
20 m, 925 still recorded 1,261,318 steps with just 9,407 mobile strip
visits. Clean cycle samples put 13.58% in Chain::route and 9.94% in
Physics::cell. On 1617, malloc and _int_free alone took 11.27%.
A04 retains each physical advance, soil update, arrival, opening step,
first step after movement, positive mobile or spill step and nonzero
mixing event. Only the remaining empty records are omitted from later
consumer replay. No small-flow threshold, source grouping, time shift
or loss of the last settling step. On 925 this retained 5,494 records
and reduced cumulative payload from 171.54 to 0.75 MB. On 1617 it
retained 206,662 of 648,966 and cut allocations from 2.15 to 1.70 million.
Compared to A03 in the paired series, median within-round savings by
deck were 5.8%, 38.6%, 20.3%, 18.0% and 19.7% in table order.
At 5 m they were 4.3%, 46.8%, 21.1%, 20.1% and 17.8%. No second
optimization was combined with this change.

## Conservation

[Independent windows and bounds](budgets.csv) cover every week,
the prescribed events and full-history unions with each mesh's own
preceding state. The table counts water misses. All daily absolute
checks passed. The measured relative misses remain failures.

| Development configuration | Weekly misses / 1,724 | Focal misses / 8 | Union misses / 5 |
|---|---:|---:|---:|
| Frozen | 1,467 | 7 | 5 |
| 1 m | 1,484 | 8 | 5 |
| 2 m | 1,466 | 8 | 5 |
| 5 m | 1,462 | 8 | 5 |
| 10 m | 1,457 | 8 | 5 |
| 20 m | 1,463 | 8 | 5 |

Across the three challenges, the reference missed 1,623 of 1,984 weeks
and three of four focal events. The 20 m mesh missed 1,627 weeks and
all four events. Both missed all three unions. The frozen 485 history
accumulated −5.51141 m³ on a 172,643.81 m³ scale. Inspect the signed
soil and external terms before changing any arithmetic.

The worst weekly water result was frozen ID 1641, synthetic year 11
days 66–72. No surface steps or outlet flow. Residual −0.000152336 m³
on 0.496207 m³ gives 3.0700 × 10⁻⁴. The 0.04318 m³ absolute bound
is too large to certify 10⁻⁷. The [hourly check](precision.csv)
replays from day one and isolates hours 1–23 each day, before the
separate evaporation hour. See [probe](precision.py) and
[Column::percolate_step](../../../src/continuous/soil.rs). In those
hours, zero supply and 0.396480 m³ deep drainage gave −0.000145945 m³
residual across percolation alone. Drainage and redistribution after
percolation contributed zero. OFE 2 reported 0.000072613 m³ deep
drainage with no net change in committed layer stock over those updates.
This localizes most of the discrepancy to REAL stock updates, independently
of routing resolution. No precision change or compensating flux was applied.

All five sediment classes and the sum met 10⁻⁷. The largest measured
relative discrepancy was 4.18 × 10⁻¹⁵. Maximum daily class discrepancies
were 5.37 × 10⁻¹² kg for bed growth and 1.58 × 10⁻¹³ kg for mineral
links, rounded up. The separate [chemistry reconstruction](chemistry.csv)
found at most 1.92 × 10⁻¹⁴ kg absolute full-history error and
2.72 × 10⁻²⁰ kg on links. No terminal chemistry packet remained.

## Prediction effects

The [daily comparisons](differences.csv) and [event values](events.csv)
use complete preceding histories. Pairs below give frozen 32 first and
20 m second unless specified. The focus dates identify the day within
the larger budget window.

- **925, 2025/075, OFE 1.** Peak flow in hour 9 changed from 80.1264
  to 80.1255 m³/h. Maximum shear fell from 2.25734 to 1.92643 Pa,
  crossing the 2 Pa threshold. Gross detachment fell from 1.51906 kg
  to zero. At 5 m shear reached 2.17038 Pa and detachment 1.91762 kg.
  Terminal export across the full record was 615.031 kg at fixed 32.
  Refining from 20 to 10, 5, 2 and 1 m gave 780.654, 673.845, 643.907,
  618.129 and 608.543 kg. The numerical reference alone cannot establish
  which load is physically correct.
- **P11.** At 5 m the number of OFE-days changing critical shear
  exceedance was three on 1617 and one on 1660. Even at 1 m two
  exceedance and two detachment decisions changed on 1617. One of
  each changed on 1660 at every spacing.
- **1641, synthetic 8/130, OFE 3.** Terminal runoff stayed at zero
  across the sweep. Local entry changed from 75.1496 to 74.9962 m³
  and deposition from 84.493 to 109.659 kg.
- **459, 2009/001, OFE 1.** Winter runoff fell from 59.20093 to
  58.90088 m³ as entry rose from 139.4740 to 139.7741 m³.
- **485, 2011/105.** OFE 1 retained 54.20473 and 54.44095 m³ at
  closing with the same 4.093095 m³ toe return. Its hour 2 peak fell
  from 10.1140 to 9.5277 m³/h. OFE 3 shear fell from 3.28075 to
  2.44662 Pa across a 3 Pa threshold.
- **1143, P395.** On 2025/074 the terminal hour 6 peak changed from
  163.1567 to 163.1291 m³/h. Shear fell from 46.7324 to 11.8470 Pa,
  still above 3.5247 Pa, and export rose from 70,993.425 to
  77,503.212 kg. Peaks on OFEs 1 and 2 moved from hour 5 to 6.
  On 2025/352 first terminal intake moved from 2,074.031 to 2,100 s
  and peak flow fell from 606.247 to 600.852 m³/h.

The [agricultural record](harvest.csv) retained all 13 alfalfa cuts
on the same dates. Harvested mass summed to 2.2552673 kg/m² at fixed
32, 2.2553203 at 5 m and 2.2566620 at 20 m. Both P11 chemistry ledgers
retained the species and management operations on every date.

[Native runoff](native.csv) also shows large differences with the
unselected Rust control. On 925, full-period terminal Q summed to
30.483349 mm in Forest, 143.145876 mm unselected, 140.676847 mm at
fixed 32 and 139.742663 mm at 20 m. On 2025/075 Forest reported zero
and unselected Rust 46.358498 mm on OFE 2. Treat this existing
disagreement separately from the mesh response. No field observations
were used to relax the decision criteria.

## Verification

The [compatibility checks](checks.py) compared daily files and both
P11 budgets byte for byte on the five development decks. The ordinary
release build matched the frozen control when unselected and the A03
32-strip run when selected. On identical meshes, A03 and A04 produced
identical HBP, Parquet and WQ files in all three scored repetitions at
5 and 20 m. The 20 m daily physical records matched across all eight
histories, including the three challenges. This supports retaining
sparse replay separately from the resolution decision.

The focused gates passed at `af763c8e` (398 library, 16 timed rain and
16 Parquet tests, plus two selected Parquet checks).

```sh
cargo fmt --all -- --check
cargo check --locked
cargo test --locked --lib --test timed_rain --test parquet
WEPP_DISTRIBUTED=1 cargo test --locked --test parquet -- pollutant_confluence two_headwaters
cargo build --release --locked
```

On the uniform plane, dividing a common 320-cell mesh among 1, 2, 5,
10, 20 and 40 OFEs preserved discharge within the arithmetic bound.
Refining 40 to 320 cells reduced the analytical storage error at rain
cutoff and in recession combined. The tests also cover neighboring
representable lengths at mesh multiples, a delayed pulse over 19
unequal widths with one and 32 cells per OFE, absorbed runon, settling
and solute withdrawals. The peak estimator and furrow grids remain
independent. The production executable exposes no spacing option.

## Handoff

Continue in [Stage 2A.1](../20261221_hydrology_hardening/package.md). A06 remains held.

1. Reproduce the 1641 week with paired layer inputs and higher precision
   in scratch. Trace the remaining daily and cumulative errors, including
   485. Require the same independent budgets before proposing changes
   to the shared soil arithmetic.
2. Resolve shear and peak changes at 925, P11 and P395 with matched
   resolution and further refinement. For the two P11 decks still
   above 2×, separate WQ processing and ledger output costs while
   preserving individual source days and operations.
3. Keep A06 on hold. No full archive, H2637 or P181 replay, alternative
   solver benchmark or default adoption took place. Freeze prediction
   criteria and a qualifying candidate before any final verification.
