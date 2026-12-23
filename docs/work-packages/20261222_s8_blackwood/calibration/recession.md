# H565 · Clean return flow and the recession instability

**Corrected in distributed routing.** On 15 February 2015, the parent
S7 build reported 25,748.62 kg of detachment, the same mass deposited
and zero export. The corrected build and Fortran 260430 both report
zero for all three. The underlying problem was a missing normalization
step when clean return water arrived without a donor surface flow.
It is independent of the [positive-width check](width.md).

## Reproducer

Use the [H565 calibration replay](width.md#verification) with the
positive-width correction at `3ccfe993`. Capture the OFE 4 call to
`distributed_quantum` in `src/continuous/erosion.rs` with inlet
3.0165694293824605 × 10⁻⁵ m²/s. The width is 0.15987183153629303 m.
There is no incoming load or interrill input. The 300 s interval has
1.3701865568377305 × 10⁻²⁰ m runoff and peak 4.567288493341628 × 10⁻²³ m/s.
The effective length is 61.040000915527344 m. In a scratch build,
clone the solver inputs and multiply only runoff depth and peak by
each factor. Discard the probe results. The resulting unmodified pass
matched the H565 calibration pass byte for byte. The two intervals that
used widths below 10⁻¹² m had exactly zero detachment, deposition and
export.

| Factor | Raw qostar | Detachment kg | Deposition kg | OFE export kg/m |
|---:|---:|---:|---:|---:|
| 0.5 | −1 | 0 | 0 | 0 |
| 0.75 | −1.0000000000000002 | 25,748.623219 | 25,748.623218 | 4.823 × 10⁻⁹ |
| 1 | −1.0000000000000002 | 25,748.623219 | 25,748.623218 | 4.823 × 10⁻⁹ |
| 2 | −1.0000000000000002 | 25,748.623219 | 25,748.623218 | 4.823 × 10⁻⁹ |
| 4 | −1.0000000000000004 | 16,219.073968 | 16,219.073967 | 6.022 × 10⁻⁹ |
| 16 | −1.0000000000000016 | 7,033.477383 | 7,033.477382 | 6.022 × 10⁻⁹ |

## Mechanism and correction

For these positive outflows the [XINFLO translation](../../../../third_party/openwepp/erosion/erosion_continuity.rs)
forms `qostar = qin / (qout − qin)`. The captured qout is
2.7878729381505046 × 10⁻²¹ m²/s. The inherited exact −1 branch
substitutes −1.001. Its adjacent representable neighbor retains
a divisor `1 + qostar` of −2.220446049250313 × 10⁻¹⁶ for the shear and
capacity polynomials. In this case the normalizing shear and capacity
are already at their floors, 10⁻⁶ Pa and 10⁻¹⁰ kg/(s m). Dividing by
this residual amplifies the normalized operands. The jump between
0.5 and 0.75 is numerical. The daily water and sediment balances alone
do not catch it.

An OFE receiving only return water has positive inflow without a prior
surface shear or capacity profile. On that path S7 skipped the
[Forest PARAM calculation](https://github.com/wepp-in-the-woods/wepp-forest/blob/dac3c950d8b16cc73774bf5ce2e7e11f80baac70/src/param.for#L246-L377).
For a wet receiver with no usable upstream capacity, PARAM substitutes
qostar for the two ratios, then bounds each denominator away from zero
by 0.001. Forest describes this limit as protection against division by
zero. Its particular magnitude has no documented physical basis.

S7 now applies that existing calculation for clean return into a wet
receiver. The largest profile slope factor on this OFE is under 1.3.
The resulting shear in the probe is at most 1.3 × 1001 × 10⁻⁶ Pa,
well below the adjusted critical shear of 2.468 Pa. The solver produces
zero detachment, deposition and export throughout the table above. Water
delivery, sediment supply, WEPP rate laws, the direct-flow donor path,
the dry toe and the standard solver are unchanged by this correction.

## Checks

Run `cargo test --locked --lib h565_clean` and
`cargo test --locked --lib h202_steep_inlet`. The H565 regression
reproduces 25,748.62321884202 kg at factor 0.75 on `33d8f3f0`.
It checks both adjacent binary64 values around −1.001 and the threshold
itself against an independent unit-slope inlet calculation. For a native
check, compile lines 316–317 and 324–367 plus loop terminator 377 of
`dac3c950:src/param.for` as fixed-form Fortran with one constant unit
slope, zero quadratic term and 10⁻⁶ Pa normalizing shear. Single-precision
values immediately below, at and above −1.001 give 0.00100083405,
0.00100095326 and 0.00100099982 Pa. At the next value below −1 they
give 0.00100000005 Pa.

Repeat the [46-year replay](width.md#verification) at both revisions.
All 117,614 H565 OFE water records matched exactly. Eighteen days
changed gross terms. On 15 February 2015 the total surface volume
remained 40.507607 m³ versus 51.120 m³ in Fortran. The full-report
and independent integration HBP files match byte for byte, SHA-256
`c97ed70c949a79063c9eeb20217f1a5bbfca2dc69e5652c5af53a463f6bf8818`.

| H565, 1980–2025 | Parent | Corrected |
|---|---:|---:|
| Total surface volume (m³) | 3,610,807.37 | 3,610,807.37 |
| Detachment (kg) | 597,928.365 | 535,115.880 |
| Deposition (kg) | 101,191.755 | 38,379.276 |
| Export (kg) | 496,736.610171 | 496,736.603576 |
| Largest export change, 25 May 2018 (kg) | 377.843702 | 377.837143 |

Using the [native pass precision and fields](width.md#native-comparison),
the largest volume and export differences from Fortran still occur on
19 November 1983 and 24 October 2021 with the same values as before.
The 2015 gross anomaly is outside the suspended-load record.

The [earlier 17-OFE H202](../../20261222_s7_wave1/blackwood.md#manual-replay)
also receives clean return. Keep the original native RUNGE control with
the raw XINFLO coefficients. It still fails flux closure at 1,600
intervals and reproduces the native first step at 3,200. The bounded
profile gives the same zero gross and net fluxes in the isolated minute
at 100 and 25,600 intervals. All 285,634 daily OFE water records match
across builds. Full-history surface volume remains 1,321,673.17 m³.
Export changes from 408,411.176736 to 408,411.177685 kg. The largest
daily export difference is on 31 May 1996, from 1.48 × 10⁻⁹ to
0.001099 kg.

The locked workspace suite passed 665 tests with five ignored. All
59 Python tests and rustfmt passed. Full histories are manual checks.
