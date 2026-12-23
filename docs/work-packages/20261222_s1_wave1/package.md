# S1 · Hourly Wave-1 on accepted distributed water

**Baseline complete · 22 December 2026.** Carry the hourly result into
S2. On 1143 the six-year export rose **3.59%** while export during
falling flow fell **40.14%**. The largest daily difference was **11.24 t**.
An hourly total alone cannot establish stability. No sediment interval
has been selected for production.

[Methods and replay](methods.md) · [S0 handoff](../20261222_s0_water/package.md#handoff) ·
[Requirements](../../requirements/distributed-hydrology-performance.md)

## Experiment

Run the existing Wave-1 solve once per active OFE-hour alongside
transient sediment on the eight frozen histories. Hold the 2 m grid,
adaptive water clock, packet arrivals, return placement, active widths,
management and production reports fixed. Compare the 12 focal windows
and full histories, including peaks, recession, daily changes and class
exports. Check the links and scalar balances. Only transient sediment
feeds the pass writer, chemistry and subsequent model state.

## Outlet results

All masses in this table are kg. The reference is transient sediment
on the same water. The last column sums absolute differences of daily
exports before opposing changes cancel. See [periods](periods.csv),
[hourly event records](events.csv), [OFEs](ofes.csv) and
[five particle classes](classes.csv) for both values and dates.

| Deck | Reference | Hourly Wave-1 | Change | Sum of absolute daily changes |
|---|---:|---:|---:|---:|
| 1143 | 3,205,368.50 | 3,320,566.84 | +115,198.34 | 342,728.50 |
| 925 | 618.13 | 541.04 | −77.09 | 77.09 |
| 1617 | 0.648 | 0.932 | +0.284 | 0.284 |
| 1660 | 0.938 | 1.275 | +0.337 | 0.337 |
| 485 | 0.002395 | 0 | −0.002395 | 0.002395 |
| 459 | 0.0000319 | 0 | −0.0000319 | 0.0000319 |
| 1641 | 0 | 0 | 0 | 0 |
| 1 | 0 | 0 | 0 | 0 |

- **1143.** Export on 2022/004 rose from 83.72 to 94.96 t. Both
  maxima fell in hour 2 of 2025/352, from 33.41 to 35.69 t/h
  (+6.82%). The eight-day windows starting 2025/073 and 2025/351
  rose from 221.21 to 235.45 t and from 190.08 to 197.50 t.
  Only 1.64 t of the six-year increase entered from OFE 4.
  The change in net generation on OFE 5 accounts for 113.56 t.
- **925.** Export fell 12.47%. The maximum shifted from 100.79 kg/h
  on 2025/352 hour 4 to 99.44 kg/h on 2023/337 hour 5. On the
  original peak hour Wave-1 still exported 99.21 kg/h. The two
  storms changed rank.
- **1641.** Both calculations gave zero outlet load while the mass
  transferred from OFE 2 to OFE 3 fell from 99.23 to 14.89 kg.
  All of it deposited in OFE 3 in both calculations. Retain this
  internal check alongside the small P11 exports.

### Where 1143 differs during recession

Across 743 falling hours with positive direct discharge and no local
rain or excess, 3,042.34 m³ of direct water crossed the outlet. This
definition allows upstream inflow. It samples the same hours in both
calculations, including hours on either side of midnight.

| OFE 5 balance over those hours, t | Reference | Hourly Wave-1 |
|---|---:|---:|
| Arrived from OFE 4 | 0.256 | 0.027 |
| Local generation less deposition | 33.396 | 25.712 |
| Net release from suspended storage | 9.344 | 0 |
| Export | 42.996 | 25.739 |

The missing storage term accounts arithmetically for more than half
of the 17.26 t gap. The remaining difference is mostly local. The
hourly steady solve also changes the timing of forcing and transport.
This comparison cannot isolate the effect of interval length.
Across all hours and OFEs the reference recorded 3,700.31 kg deposited,
while hourly station decreases totaled 23.31 kg. Station changes can
cancel simultaneous detachment and deposition within a reach. Compare
net fluxes before interpreting differences in gross process totals.

## Verification and limits

The [water observations](../20261222_s0_water/verified.csv), all
1,832,208 OFE-hour direct depths and the 92 [production products](../20261222_controls/products.csv)
matched their controls. The production products exercise the unchanged
transient path. The Wave-1 calculation ran in scratch only.

- All 77,786 active solves passed [local and transfer checks](checks.csv).
  The largest scalar OFE-hour residual was 1.455 × 10⁻¹¹ kg and the
  largest single-class link discrepancy was 3.181 × 10⁻¹⁴ kg.
  No sediment remained in transit at the end of any history.
- All [3,728 scalar balances](budgets.csv) met the absolute bounds.
  The 126 positive scales had maximum relative residual 2.6735 × 10⁻¹⁵
  or less. The other 3,602 closed exactly. No roundoff bound exceeded
  10⁻⁷ of a positive scale.
- A mixed-precision length in the first S1 adapter produced sediment
  without direct water in 373 OFE-hours on 1143. Passing the **same
  original length** on both sides of the dry flow-end ratio gave zero
  export in all 33,346 runon hours with no direct outflow. The
  [controlled replay](methods.md#dry-outlet) changed no WEPP equation.
- Wave-1 supplies scalar station loads and exit fractions. Five-class
  transfers close, but independent class generation, bed change, source
  identity and chemistry remain unverified for this candidate.

## Handoff

Run S2 at 30, 15, 10, 5 and 1 minute intervals against these same
histories, preserving the accepted water and the dry-outlet check.
Track the 1143 peak, daily changes and recession balance, 925 storm
ranking, 1641 internal transfers and P11 deliveries. Separate any
persistent storage gap from time refinement before S3–S4. Keep
coupled performance requirements deferred until after S4. A06, the
full archive, H2637, P181 and the 240-control suite remain outside scope.

### Review decision · 22 December 2026

The 1143 results are encouraging and the differences from the simplified
transient calculation are acceptable for continuing the study. Keep
that comparison as context. Judge [S2](../20261222_s2_wave1/package.md)
by stability under Wave-1 refinement and conservation on the same
water. The 1143 difference alone provides no reason to tune erosion
parameters, add a sediment store or change a WEPP relationship.
