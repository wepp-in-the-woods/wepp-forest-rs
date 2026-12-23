# H565 · A positive rill width on the receding limb

The +20% precipitation, −1.5 °C, Kcb 0.95 calibration run stopped
on 4 January 2005 at minute 425 on OFE 5 of 7. During this five-minute
interval, inflow was 6.164565716344106 × 10⁻⁹⁰ m²/s. The toe had
zero runoff and incoming sediment was zero. At 1 m spacing Gilley's
relation gave a positive width of 1.0529770287944998 × 10⁻²⁷ m.
Rust rejected it because the generic geometry check required at least
10⁻¹² m.

Forest [SHEARS](https://github.com/wepp-in-the-woods/wepp-forest/blob/dac3c950d8b16cc73774bf5ce2e7e11f80baac70/src/shears.for#L81-L123)
uses 10⁻¹² m for the wetted perimeter when calculating hydraulic radius.
[PARAM](https://github.com/wepp-in-the-woods/wepp-forest/blob/dac3c950d8b16cc73774bf5ce2e7e11f80baac70/src/param.for#L242)
requires a positive width to normalize load. The Rust continuity reader
now accepts any finite positive width. It retains the perimeter check
and uses the calculated width without a floor. No flux equation changed.

## Verification

The reduced single-reach test fails on `5a771549` with
`DirectDomainViolation` for `erosion.wave1.width_m`. With the fix, the
same interval has zero detachment, deposition and export. Zero, negative,
infinite and NaN widths still fail. All 26 flux tests, the workspace
suite (661 passed, five ignored), 59 Python tests and rustfmt passed.

Run the focused check from the repository root. For the 46-year replay
use the [paired capture](../paired.md) with the precipitation and
snow edits above. All other H565 inputs match the paired deck.

```bash
cargo test --locked --lib h565_trace
cargo build --locked --release
runs=/home/workdir/blackwood-s7-11-wJBQjzfU/rerun/calibration/rust/p120_t15/runs
target/release/wepp-forest-rs write-pass "$runs/p565.run.toml" > "$(mktemp)"
```

The climate SHA-256 is `5cce7f1d21c64d38ba02e22eddee9bad9c8630a1c5fc92c22c4a60f8ccbe09c0`.
Both Rust output modes produced the same 16,802-day pass
(`972906bbd1a0e0f5f1af837bae5f0d2d72c0cf7b78d7b57841a8eddacf40e85d`).
The original forcing produced a byte-identical pass before and after
the fix (`3ed4d3e37f111b08c2aeb15a6a7b8272e112c64922cbe89c5f517fae6e6b8030`).

## Native comparison

Both models report zero runoff and sediment leaving OFE 5 on 4 January
2005. The archived 260430 hill executable uses single precision and its
own hydrology, so this comparison only checks the daily outcome. The
table covers the whole hill including the downstream OFEs. It uses
native EVENT fields at five significant digits and Rust pass Parquet
values. Sediment is surface volume times the sum of five concentrations.
Dates span 1 January 1980 to 31 December 2025.

| Quantity | Fortran 260430 | S7 |
|---|---:|---:|
| Surface volume on 4 January 2005 (m³) | 87.118 | 82.514 |
| Export on 4 January 2005 (kg) | 0 | 0 |
| Total surface volume (m³) | 3,776,610.49 | 3,610,807.37 |
| Total sediment export (kg) | 442,275.34 | 496,736.61 |
| Largest volume difference, 19 November 1983 (m³) | 9,470.20 | 380.39 |
| Largest export difference, 24 October 2021 (kg) | 9,216.28 | 17,506.34 |
