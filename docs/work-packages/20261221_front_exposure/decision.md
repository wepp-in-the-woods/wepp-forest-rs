# The routed wave still misses erosive exposure

**Keep mesh selection on hold.** The analytical wave exceeds critical
shear over part of section 9. Sampling that wave at the same faces and
times as the 640-strip simulation preserves the exceedance. The routed
wave ends its erosive reach in section 8. The largest contribution to
the short-pulse detachment gap comes from the simulated discharge
history before the mineral update.

[Explore the sections](explore.html) · [Derivation and replay](methods.md) ·
[Trial totals](total.csv) · [Class and section records](zone.csv)

## Short direct inflow

Use a 3.663344 s rectangular release of 0.0359632 m³ with 0.658902 kg
on the common dry 1641 geometry. This is a controlled test of a known
inflow. The actual upstream step lasted 29.306754 s. The results below
cover 600 s at 64 Hz with exact boundary splits. Columns for exposure
give wetted area × seconds above 5.6528 Pa. The continuous reference
is **32.5613 m² s**. The face column samples that reference at the
numerical outlets. The last three columns use the routed wave.

| Strips | Face exposure (m² s) | Routed exposure (m² s) | Active sections out of 9 | Detachment (kg) | Outlet sediment (kg) |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 20 | 29.595 | 6.279 | 2 | 0.01036 | 0.63464 |
| 40 | 31.084 | 13.078 | 3 | 0.05435 | 0.68202 |
| 80 | 31.817 | 21.446 | 5 | 0.12466 | 0.75343 |
| 160 | 32.186 | 27.425 | 6 | 0.19892 | 0.82760 |
| 320 | 32.371 | 30.318 | 7 | 0.25404 | 0.88254 |
| 640 | 32.463 | 31.561 | 8 | 0.28903 | 0.91839 |

The last two outlet increases shrink to 0.05494 and 0.03585 kg.
Deposition changes direction, from 0.02407 to 0.02493 to 0.02437 kg.
At 640 strips the outlet contains 0.28060 kg of locally generated
sediment. The receiver still holds 0.00517 kg suspended. There is no
independent field tolerance for these changes.

### Where the gap enters

At 640 strips, the continuous potential and actual detachment differ
by 46.995 g. This decomposition uses the same input and physical ground
at each step. Unlimited potential is a hydraulic diagnostic. It does
not predict erosion in the presence of load.

| Calculation | Mass (g) | Decrease (g) |
| --- | ---: | ---: |
| Integrated analytical potential | 336.023 | — |
| Same wave, mean Q on numerical faces and clock | 333.759 | 2.264 |
| Simulated wave, before capacity limitation | 295.208 | 38.551 |
| Actual rill detachment | 289.028 | 6.180 |

The simulated discharge accounts for **82%** of this particular gap,
including numerical routing and discrete admission. The width is fixed.
No above-critical cell was fully blocked by existing load. The 6.180 g
reduction reflects partial inhibition and relaxation toward capacity.
With clear water the hydraulic quantities are identical, while inhibition
falls to 1.404 g. Starting clear still permits sediment generation upstream.

Net exposure hides offsetting errors. Section 2 sees 5.322 m² s against
5.141 analytically, yet its potential is 86.91 g against 93.35 g. Section
8 sees 0.561 against 1.356 m² s. Section 9 starts at 1.828 m and the
analytical active reach ends at 1.889 m. Its exact exposure is 0.06726
m² s and potential just 0.0162 g. The sampled exposure is 0.05627 m² s.
The model peaks there at 5.3745 Pa. Most of the missing potential lies
in sections already active. Merely matching the last wet or erosive
section would leave the magnitude question open.

### Independent checks

- With a 7.327 s rectangle the upper section remains below critical.
  The steeper ground activates sections 2–9 analytically. At 20 strips
  the model misses all eight. At 640 it misses one and predicts 33.390
  against 36.864 m² s. The 29.307 s rectangle stays subcritical everywhere.
- [Forty spatial pairs](changes.csv) give 38 section switches. Across
  24 clock pairs, section 8 switches off on the 320-strip loaded and
  clear short runs. The peak drops from 5.6704 to 5.6189 Pa. In the
  loaded case that section loses 1.05e−6 kg of detachment. The largest
  change in total outlet sediment on clock halving is 0.00776 kg.
- Across 80 reference sections the two area integrals differ by at most
  2.15e−13 m² s. Doubling quadrature panels from 64 to 128 changes any
  section potential by at most 7.55e−11 kg. Using the actual iterative
  SHEARS thresholds changes reach exposure by less than 1.4e−6 m² s.

## Toe return has no identified delivery time

The [1617 source ledger](return.csv) on 2001/348 reconstructs 0.0351445114 m³
from OFE 2. Its first hour supplies 4.13231 mm of entry and 0.53674 mm
of lateral inflow. After 0.01020 mm of deep percolation, the column sheds
0.83333 mm to tile, 0.36130 mm laterally and 0.288827 mm as return.
The top layer finishes at its ice-adjusted limit. The observer reproduces
the volume from the OFE area and overflow exactly.

The hourly closure in src/continuous/driver.rs posts once after
Column::drain_hourly in src/continuous/soil.rs. The column has no
within-hour emergence curve. Forest b96bfced, src/watbal_hourly.for
lines 909–951, records one surplus per step. In openWEPP ce22bcd,
direct_runtime/subhourly_generation.rs line 203 divides an hourly total
among subintervals. That allocation supplies no independent timing.
[DH-04](../../requirements/distributed-hydrology.md#dh-04--soil-exchange-and-return)
retains the hour-close posting and forbids backward redistribution.

The [P11 lineage](../../../diagnostics/hillslopes/tile/multi/p11.sol.experiment-lineage.json)
combines soil blocks from hills 11, 28 and 40. Its archived inputs contain
no observed toe hydrograph. Independent measurements on the LEO artificial
hillslope show why a single delay cannot be transferred here. Surface
saturation followed groundwater rise and depended on where subsurface
flow converged. The authors report an uncertain onset of overland flow
14–20 hours after rainfall started in that particular experiment
([Gevaert et al., 2014, pp. 3685–3686](https://hess.copernicus.org/articles/18/3681/2014/hess-18-3681-2014.pdf)).
That onset does not measure the duration of this synthetic P11 release.

Two causal laboratory inflows after the same posting reproduce all known
volumes with the same coincident direct packet. At 256 receiver strips,
3.663 s gives 2.358 Pa and 1.832 s gives 3.507 Pa, straddling the 3 Pa
threshold. The hourly data cannot choose between them. Keep the existing
posting. No new duration or distribution is justified.

## Next action

Separate discrete intake from propagation using the exact rectangular
boundary flux over each accepted interval and a common Courant number
under refinement. Retain the present point-admission comparator and
conservation checks. Compare full section discharge histories and
integrated potential against the reference before reconsidering mesh
cost. Keep that experiment in scratch. For return, a separate measured
case needs synchronized toe discharge, direct runon, water table or
saturation and drainage records sufficient to distinguish rising and
falling limbs. No 2A.4 optimization, solver replacement or A06 work here.
