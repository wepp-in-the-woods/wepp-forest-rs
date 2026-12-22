# S2 · Wave-1 interval refinement

**Complete · 22 December 2026.** Use **five minutes** as the fixed
comparison for S3 and retain one minute for short pulses. Five
minutes is the coarsest tested interval that located the same
largest subhourly sediment pulse as one minute on both 1143 and
925. The six-year loads and hourly peaks are already fairly stable
at 10–15 minutes. The short internal pulse on 1641 remains sensitive
even at five minutes. This choice guides the next experiment only.

[Replay and methods](methods.md) · [S1 review](../20261222_s1_wave1/package.md#review-decision--22-december-2026) ·
[Requirements](../../requirements/distributed-hydrology-performance.md)

## Decision basis

Replay the eight histories from day one on identical accepted
water, using the same 12 event windows as S1. Compare each Wave-1
interval with the next finer interval and with one minute. Judge
stability by the magnitude and timing of changes in export, peaks,
daily variation and recession, with absolute mass near zero.
Keep the simplified transient model as context. Agreement with
its 1143 load is unnecessary. Preserve WEPP's constitutive
relationships throughout. No calibration or performance criterion
was applied to the interval choice.

| Minutes | 1143 export t | 1143 hourly peak t/h | 1143 recession t | 925 export kg | 925 hourly peak kg/h | Active solves, eight decks |
|---:|---:|---:|---:|---:|---:|---:|
| 60 | 3,320.57 | 35.688 | 25.74 | 541.04 | 99.44 | 77,786 |
| 30 | 3,444.33 | 35.826 | 35.93 | 596.69 | 99.13 | 142,129 |
| 15 | 3,486.38 | 35.969 | 36.88 | 620.45 | 101.36 | 270,234 |
| 10 | 3,499.29 | 35.924 | 37.58 | 626.95 | 101.47 | 397,962 |
| 5 | 3,489.59 | 35.923 | 38.63 | 629.79 | 101.92 | 780,154 |
| 1 | 3,490.51 | 35.895 | 39.65 | 634.16 | 102.25 | 3,835,881 |

The [periods](periods.csv) include peak times and total variation.
The [paired changes](changes.csv) retain both values for the
largest daily difference. [Hourly records](events.csv) cover the
focal windows. Solve counts describe work only. Coupled performance
requirements remain deferred until after S4.

### 1143

- Five minutes gave 0.923 t less than one minute over six years
  (−0.026%). The sum of absolute daily differences was 17.085 t,
  down from 29.930 t at ten minutes. The largest five-to-one change
  was on 2021/047, from 26.864 to 26.188 t. Hourly total variation
  was 2,144 and 2,138 t respectively. The sequence is bounded and
  does not decrease monotonically with refinement.
- The hourly maximum stayed in hour 2 of 2025/352 at every interval.
  Five and one minutes gave 236.753 and 236.166 t in the window
  beginning 2025/073 and 200.358 and 200.419 t beginning 2025/351.
  The same 743 falling hours used in S1 differed by 1.026 t over
  six years. There is no basis here to add a sediment storage law.
- The largest one-minute rate was 43.67 t/h at 02:09 on 2024/017.
  Integrating the one-minute result over five minutes gave 41.21 t/h
  starting at 02:05, against 41.46 t/h from the five-minute solve.
  At ten minutes the maximum moved to 2020/355 in both calculations.
  The change of storm follows the averaging window.

### 925 and low-load cases

On 925 the five-minute export was 4.37 kg below one minute (−0.69%).
The largest daily change was 178.48 to 180.45 kg on 2025/075. Both
histories peaked in hour 5 of 2023/337. The strongest short pulse
was on 2025/352. Five minutes gave 179.63 kg/h starting at 02:55,
and one minute gave 179.72 kg/h starting at 02:59.

| Outlet, kg over the full history | 5 min | 1 min |
|---|---:|---:|
| 1617 | 0.6823 | 0.6333 |
| 1660 | 1.0238 | 0.9760 |
| 485 | 0.001040 | 0.001067 |
| 459 | 0.000244 | 0.000339 |
| 1641 and 1 | 0 | 0 |

P11 load changes are small in kg. The short peaks still move.
On 1660, for example, the five-minute maximum was 0.796 kg/h
and the one-minute maximum 1.053 kg/h. Keep source and chemistry
verification open before passing candidate sediment downstream.

### Internal pulse on 1641

On 0008/130, OFE 2 had adjusted critical shear of 5.6528 Pa.
Fifteen-minute intervals split the pulse at 00:15 and both stayed
below threshold. Peak classifier shear reached 6.54 Pa at ten
minutes and 9.47 Pa at one minute. The [focused replay](pulse.csv)
found six consecutive one-minute intervals with detachment from
00:12 to 00:18. The interrill term was zero. OFE 2 detached 16.62,
18.34 and 68.85 kg at ten, five and one minute. OFE 3 retained all
incoming sediment. Full-history delivery into OFE 3 was 50.94 kg
at five minutes and 104.35 kg at one minute. Preserve this pulse
when testing how much the hydrograph can be simplified.

## Verification and limits

The S0 observations, 92 production hashes and S1 period results
matched. The diagnostic used the same production water for every
interval. Transient sediment still supplied chemistry, reporting
and subsequent state. No production files changed.

- [Checks](checks.csv) cover 5,504,146 active bins including
  1,929,315 with accepted water and no direct outflow. All those
  outlets exported zero. [Tiny positive flows](tails.csv) kept
  their original precision when the rate would lose normal f32
  representation. No tail was cut off.
- All 22,368 [scalar balances](budgets.csv) met the absolute and
  applicable relative checks. The 21,555 zero scales closed exactly.
  The maximum relative residual was 2.67 × 10⁻¹⁵. The full one-minute
  history on 485 had a conservative roundoff bound above 10⁻⁷ of
  scale. Its measured residual was exactly zero.
- Transfers in all [five classes](classes.csv) closed with a maximum link
  discrepancy of 3.18 × 10⁻¹⁴ kg. No terminal sediment was in
  transit. [Station accounting by OFE](ofes.csv) leaves independent
  source, bed and chemistry balances for later coupled work.
- Two five-minute OFE 4 intervals on 1143 failed Wave-1's spatial
  rate check. [Closer station spacing](methods.md#spatial-check-at-fixed-sediment-time)
  resolved both at unchanged export. Keep these as regression
  inputs. The existing production solver would reject those inputs
  at its original spacing. The experiment adds no production fallback.

## Handoff

Start S3 from the one-minute water records. Test whether fewer
Wave-1 calls can preserve the five-minute outlet results and the
shorter peaks where they matter. Include the 1641 threshold crossing,
925 storm ranking, 1143 daily changes and the two spatial checks.
Retain the same arrival and midnight rules. No new sediment process
or coupled speed target is needed for this comparison. A06, the
full archive, H2637, P181 and the 240-control suite remain excluded.
