# H186 · Deposition between reporting stations

H186 in the +20% precipitation, −1.5 °C, Kcb 0.95 trial stopped on
8 November 2002 (day 312), OFE 1 at minute 427. The one-minute interval
had 8.2492270 × 10⁻⁸ m of runoff and no upstream sediment. ENRICH
rejected a normalized load of 37.24968288377105. The five available
class loads summed to 37.24968288376433. The deficit arose upstream
of the particle-class calculation.

## Numerical check

The final 0.01% of the 62.07 m element steepens from 0.4169 to 0.6117.
The deposition reach starts at normalized distance 0.9999 and ends at
0.9999000000498168. No reporting station lies inside it. The inlet
load is 37.249682881100306 and the interrill rate θ is 53.47632912475294.
Reconstructing the exit load from the expanded quadratic capacity
and the local rate loses precision. The terms in the capacity polynomial
are about 5,500 and nearly cancel. Even the capacity evaluated at the
rounded exit coordinate in high precision exceeds supply by
4.5 × 10⁻¹².

For zero upstream flow, define
`F(x) = φakx²/(φ+2) + (φbk+θ)x/(φ+1)`.
The solution of the WEPP deposition equation starting at u with load
L is `G(x) = F(x) + (L − F(u))(u/x)^φ`. Substituting the captured
binary64 operands a = 5512.683664184189, b = −5510.952602275883,
k = 31.57620230021252 and φ = 77579.70295969729 in 55-digit decimal
arithmetic gives **37.24968288374757** at the exit. The reach deposits
1.6755 × 10⁻¹¹ in normalized units.

When distributed routing exits deposition inside the segment before
another station and the reconstructed load exceeds inlet plus interrill
supply, it now integrates the existing DEPEQS rate plus θ from the inlet.
The regular path, station grid, particle allocation and tolerance checks
stay in place. The [regression](../../../../third_party/openwepp/erosion/erosion_continuity.rs)
ends with subcritical flow and only interrill input below the exit.
It fails on `3ccfe993` with toe load 37.2550305140195 exceeding supply
37.25503051401278. The corrected toe agrees with the analytic result
to one relative machine epsilon.

## Replay

Reproduce the [H565 checks](width.md#verification) with `h186_short`
and `p186.run.toml` using the same trial directory. Climate SHA-256
is `17be446fa130eb687353f1d25fa01029ff509e126a279ae9cc2c2f9a1ac84bbb`.
The corrected H186 pass matches the pass generated with full reports
(`f4cc47cc8a1d8364295e1682d39bc2de8191af6dd7ce1947f65fdf0e17a33f9b`).
Original forcing repeats the earlier pass byte for byte
(`5b72528e46ce71c05be903b8d4542f2cf425d3cf153d9f3c9531d9f18eb244ae`).
All 27 flux tests, the workspace suite (662 passed, five ignored),
59 Python tests and rustfmt passed.

The daily comparison uses [the same pass fields](width.md#native-comparison)
and the full 1980–2025 histories. On the affected day OFE 1 reports
94.132 mm of runoff in Fortran and 116.156 mm in Rust. Both models
run the entire storm. The daily differences include their different
hydrologic histories.

| Quantity | Fortran 260430 | S7 |
|---|---:|---:|
| Hill surface volume on 8 November 2002 (m³) | 9,563.00 | 11,312.30 |
| Hill export on 8 November 2002 (kg) | 11,380.53 | 14,839.78 |
| Total surface volume (m³) | 324,121.41 | 737,262.56 |
| Total sediment export (kg) | 135,094.52 | 613,127.16 |
| Largest volume difference, 25 October 2021 (m³) | 2,784.20 | 19,035.63 |
| Largest export difference, 25 October 2021 (kg) | 0 | 19,311.50 |
