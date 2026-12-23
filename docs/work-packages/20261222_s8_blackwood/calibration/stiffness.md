# H45 · Recession on a falling transport capacity

**Corrected in the distributed model.** The +10% precipitation,
−1.5 °C threshold, Kcb 0.95 control failed on 21 March 2016, OFE 10,
minute 0. In that minute the 60 m element received 0.0027706322 m²/s
and discharged 7.9459340 × 10⁻⁷ m²/s. No sediment entered. There was
no interrill supply. ENRICH rejected a normalized downstream load of
0.055241989816 with only 0.055142511924 available. These operands are
dimensionless. The class check correctly exposed a discontinuity in the
upstream numerical solve.

## Mechanism

At the inlet, the WEPP detachment equation is
`dG/dx = Dc (1 − G/Tc)`. With x expressed as a fraction of the OFE
length, Tc/Dc is 4.98 × 10⁻⁷. The first 0.01 station step spanned
about 20,096 of those lengths. The unstable explicit Runge–Kutta
update hit the interrill floor, leaving G at zero. The same happened
at the next five stations despite positive shear excess. The eventual
crossing search at x = 0.06863895724605303 gave loads 0.055142511924
and 0.055497313539 at adjacent representable coordinates. DEPOS starts
at capacity, 0.055288418253 here. Its exit exceeded the lower trial
used as the available inlet load.

On wet recession with falling capacity and no interrill input, advance
the same RK4 equation at most one local relaxation length at a time
until the crossing or the end of the interval. The station grid stays
fixed. If the relaxation length is smaller than the spacing of
representable coordinates, use the capacity limit at that coordinate.
For a deposition region starting between stations, the upper bound
on its first no-source sample is the actual region inlet. The preceding
station can be upstream of detachment and carry zero. No rate law,
mass tolerance, water step or standard-model path changed.

## Independent crossing and replay

Run `cargo test --locked --lib h45_recession`. The regression fails on
`e8f69f07` at x = 0.06863895724605303. The test contains the captured
first segment, including the adjusted shear and capacity coefficients.
For an independent solution on this linear capacity reach, integrate
the deficit E = Tc − G. Hold r = Dc/Tc at each step midpoint.
Then `E(x+h) = Tc'/r + (E(x) − Tc'/r) exp(−rh)`. Start at E(0) = Tc(0),
use steps of 1/(k r(x)), and solve for the first zero within the last
step by taking a logarithm. With k = 1, 8 and 256 the crossings are
7.22233838, 7.22233811 and 7.22233810 × 10⁻⁶. The corrected RK4
crossing is 7.35831587 × 10⁻⁶, within one local step. Its load of
0.05936259827 agrees with the independent 0.05936260634 to seven
decimal places. The first sample carries 0.05934983093 and the
segment exit 0.05844968156. Load declines through deposition.

Run the [manual comparison](width.md#verification) with
`calibration/final/p110_t15/runs/p45.run.toml`. The full reports,
standalone write-pass and independent integration pass have SHA-256
`1382c36f49d85816c3bea9aad526c7dc3b65074559eb7492677b9c3f512eebe0`.
All five water checks passed for 16,802 days. With original inputs
the correction changed 24 surface EVENT days. Gross detachment and
deposition both rose by 0.334 kg. The largest change was on
31 December 2005, from 4,099.121 to 4,099.289 kg detached and
3,913.505 to 3,913.673 kg deposited. Stored surface volumes were identical.

The [native comparison conventions](width.md#native-comparison) apply.
OFE 10 runoff on the affected day was 0.383 mm in 260430 and 2.373 mm
in S7. Whole-hill quantities follow.

| H45, 1980–2025 | Fortran 260430 | S7 |
|---|---:|---:|
| Surface volume, 21 March 2016 (m³) | 32.072 | 72.663 |
| Export that day (kg) | 0 | 1.19 × 10⁻¹¹ |
| Total surface volume (m³) | 348,653.05 | 332,816.04 |
| Total sediment export (kg) | 441.02 | 4,346.07 |
| Largest volume difference, 19 December 1981 (m³) | 5,235.10 | 1,528.31 |
| Largest export difference, 24 October 2021 (kg) | 20.61 | 907.33 |

Rustfmt, 31 flux tests, the locked workspace suite (666 passed, five
ignored) and 59 Python tests passed. The full histories are manual.
