# H65 · Transport capacity at zero discharge

The Kcb 0.65 trial with unmodified climate and a 0 °C rain–snow
threshold stopped on 26 May 1993 (day 146), OFE 11, minute 25. The
five-minute interval had 3.61520042549 m³ of incoming water and
4.31712427612 × 10⁻¹⁵ kg of sediment. No surface water left. The Rust
routing check correctly rejected the attempted export of
5.10298377792 × 10⁻¹⁷ kg/m across the 84.6 m width.

The normalized discharge factor is zero at x = −qostar = 1. The last
transport polynomial has coefficients 0.5011038284846155,
−1.8146974044741868 and 1.3135935759895714. Evaluating its expanded
form at 1 leaves a positive residual larger than the normalized inlet
load, 6.61721745379774 × 10⁻¹⁷. EROD therefore missed the capacity
crossing and never sent the last interval to DEPOS.

The crossing calculation now uses zero capacity at the exact flow end
when the OFE has no outflow. This follows the same dry boundary used by
[DEPOS](https://github.com/wepp-in-the-woods/wepp-forest/blob/dac3c950d8b16cc73774bf5ce2e7e11f80baac70/src/depos.for#L144).
The ordinary crossing search then finds deposition, and the existing
zero-carrier check stays in place. The three-segment regression fails
on `91121295`. With the fix the trace load remains at station 99, the
toe has zero load and zero capacity, and the routing state marks the
flow end.

## Verification

Run `cargo test --locked --lib h65_erod`. Repeat the [manual H565
checks](width.md#verification) using `p100_t0_k65/runs/p65.run.toml`.
The Kcb input SHA-256 is `e283c7ba0d9d5939c78e43018b5d708b8ec5fd5d554aa9395c98bdf43fdbde57`.
Full reports and write-pass agree byte for byte
(`e14ec9f0e957e0553a3f5e60f9e486b9c373e20506d92161f63c076f2269abc7`).
At Kcb 0.95 the original and corrected pass hashes agree
(`f27fbb9a4ffe8e365e1d017049084b620ce9add8e3038b738415082e39aac8b1`).
All 28 flux tests, the workspace suite (663 passed, five ignored),
59 Python tests and rustfmt passed.

Fortran 260430 reported a SUBEVENT that day. OFE 11 runoff over the
whole day was 0 mm in Fortran and 1.414 mm in S7. Both report zero
sediment leaving. The [hill pass comparison](width.md#native-comparison)
includes the entire history from January 1980 through December 2025.

| Quantity | Fortran 260430 | S7 |
|---|---:|---:|
| Surface volume on 26 May 1993 (m³) | 0 | 84.02 |
| Sediment export on 26 May 1993 (kg) | 0 | 0 |
| Total surface volume (m³) | 449,118.19 | 437,813.13 |
| Total sediment export (kg) | 414.13 | 19,283.05 |
| Largest volume difference, 18 February 1986 (m³) | 1,669.80 | 4,715.25 |
| Largest export difference, 24 October 2021 (kg) | 0 | 3,273.25 |
