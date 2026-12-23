# H562 and H513 · Capacity at the end of deposition

With +20% precipitation, −1.5 °C and Kcb 0.65, two hills stopped on a
class supply deficit. The [H186 correction](deposition.md) left the
failure unchanged. The load at the end of the first deposition region
was feasible. The next search immediately restarted deposition on
the rising part of the capacity curve.

| Operand | H562 | H513 |
|---|---:|---:|
| Date | 28 October 2016 | 21 May 2018 |
| OFE, start minute, duration (min) | 5, 253, 1 | 4, 49, 1 |
| Inflow (m²/s) | 0.00002903894 | 0.00002667041 |
| Incoming mass (kg) | 0.00116058 | 0.00039229 |
| Exit coordinate | 0.9998430411163243 | 0.9998533294155918 |
| Normalized exit load | 5025.506157272617 | 0.7824838355355301 |
| Capacity with DEPOS operation order | 5025.506157272665 | 0.782483835535561 |
| Capacity with Horner evaluation | 5025.506155967159 | 0.7824838349885448 |
| Capacity maximum coordinate | 0.9999187502391211 | 0.9999218935291271 |
| Rejected downstream load | 5049.205338528211 | 0.7879953284768764 |

The two evaluations of the same quadratic placed the incoming load
on opposite sides of capacity. The inlet comparison in EROD now uses
the same operation order as DEPOS. This retains the raw sign for
negative capacity, the dry boundary rule, downstream search, allocation
limits and all flux tolerances. See [Forest EROD](https://github.com/wepp-in-the-woods/wepp-forest/blob/dac3c950d8b16cc73774bf5ce2e7e11f80baac70/src/erod.for#L150-L178).

## Independent check

The regression holds load constant between crossings. With no interrill
or rill input and a concave capacity curve, the next deposition onset
must lie after the maximum at −b/(2a) and before the toe where capacity
falls below load. On `402eae31` the onset for H562 equaled the first
exit. Both now cross on the falling limb and conserve the intervening
load. Run `cargo test --locked --lib blackwood_rising`. All 29 flux
tests, the workspace suite (664 passed, five ignored), 59 Python tests
and rustfmt passed.

Repeat the [manual checks](width.md#verification) with
`p120_t15_k65/runs/p562.run.toml` and `p120_t15_k65/runs/p513.run.toml`.
The corrected full reports completed with all five water checks over
16,802 days. Both original-input passes matched the earlier S7 passes
byte for byte. On the affected days H562 OFE 5 had 22.397 mm runoff
in Fortran and 19.637 mm in S7. H513 OFE 4 had 19.864 and 24.473 mm.

[Hill pass fields and precision](width.md#native-comparison) cover
January 1980 through December 2025.

| Hill and quantity | Fortran 260430 | S7 |
|---|---:|---:|
| H562 surface volume, affected day (m³) | 903.88 | 830.52 |
| H562 export, affected day (kg) | 522.74 | 382.52 |
| H562 total surface volume (m³) | 2,196,871.17 | 2,152,879.20 |
| H562 total export (kg) | 199,295.50 | 344,738.18 |
| H562 largest volume difference, 13 March 2016 (m³) | 8,549.50 | 775.54 |
| H562 largest export difference, 24 October 2021 (kg) | 9,450.69 | 2,867.88 |
| H513 surface volume, affected day (m³) | 770.47 | 1,758.82 |
| H513 export, affected day (kg) | 0 | 0.009 |
| H513 total surface volume (m³) | 3,297,862.28 | 3,108,096.81 |
| H513 total export (kg) | 105,986.09 | 245,091.04 |
| H513 largest volume difference, 30 December 2005 (m³) | 51,363.00 | 12,398.98 |
| H513 largest export difference, 19 December 1981 (kg) | 51.80 | 8,677.38 |
