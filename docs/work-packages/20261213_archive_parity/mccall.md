# McCall snow density and lateral flow

**Corrected in Rust.** The snowpack could finish an hour above the
maximum density even when both contributing densities were at the
limit. Carrying the excess into later hours changed snow storage and
the timing of melt. Restoring the final SNOWD check resolves both
large soil storage gaps and the leading runoff gap. The separate
slope correction below addresses a smaller discrepancy on P27.

## Reproduce

Replay the original [McCall inputs](../../../diagnostics/hillslopes/cloud/am/amateurish-regimentation/wepp/runs)
from the start of year 1 through year 10. Each has one OFE, 3,652
days, hourly water balance, soil V9002, KSFLAG 0, sand loam, parameters
1.5 and 0.3, initial saturation 0.75, footer `1 10000.0 0.01` and
management 98.4. Keep the per-deck rainfall, slope and soil, and
retain wepp_ui.txt, snow.txt, pmetpara.txt, gwcoeff.txt, tc.txt,
chan.inp and chntyp.txt. No chemistry or additional overrides.

| ID | Input | Length (m) | Cover | Plant |
| --- | --- | ---: | --- | --- |
| 87 | p61.run | 49.1 | Shrub | Shr_6877 |
| 53 | p27.run | 150.7 | Forest | Tah_4899 |
| 71 | p45.run | 141.6 | Tall grass | Tah_7670 |

Run the [diagnostic](mccall.sh) from the Rust root with a new scratch
directory. The [Forest](mccall_native.diff) and [Rust](mccall_rust.diff)
probes assume these ten-layer profiles. Each build runs clean first.
WAT, ELEMENT and Rust daily CSV must remain byte-identical after
instrumentation. All probes stay in scratch.

```bash
pkg=docs/work-packages/20261213_archive_parity
cargo test --locked --lib mccall
bash "$pkg/mccall.sh" /tmp/mccall-check /path/to/wepp-forest
```

Forest stays at `cf5f9ddac6ffef8ef74bdda574194024524b6591`.

| Stage | Rust |
| --- | --- |
| Parent | `0874bef9a2689e16c0076a1dbc9f96b45a91cf0c` |
| Snow only | `0b89c22441bf6348e96c5893c73128e0d20dbc65` |
| Revised | `016a86f1f18c7a2d1dcacc4539894932d59fdd33` |

The [checker](mccall.py) compares the hourly records at single
precision. W contains temperature, radiation, new snow depth,
liquid release and closing snow depth and density. I gives daily FIN
entering the hourly loop. P gives wet depth and layer 2 and 7
liquid and upper limits after upward redistribution. L gives
lateral flow and layer 10 closing liquid. K records the native
bottom donor and slope factor. Dates below use year/Julian day.
Paired values give Forest first and parent Rust second.

## First unequal snow state

The archived snow.txt has 32, 6243 and 15610. Forest reads these
directly in `src/infile.for` and bounds new snow in `src/stmtim.for`.
The existing maximum from `src/cclim.inc` is 522 kg/m³. A weighted
average of densities at or below this bound cannot exceed it in
exact arithmetic. Rounding the products, sum and quotient separately
can violate that invariant. SNOWD reapplies the bound at line 324
after mixing and melt. Rust previously applied it only to incoming
snow and settling.

On P61 at 1/001 hour 3, both models start at depth 0.00312899123 m
and density 522 kg/m³. At −6.6276412 °C they add 0.00156449561 m
snow with no release. Both reach 0.00469348673 m. The closing density
is 522 versus 522.000061 kg/m³. At hour 4 the depths already differ.

The regression exercises the same bound on the warm branch at
1/004 hour 3. The pack enters at depth 0.0153256673 m and density
522 kg/m³, gains 0.000742337201 m of snow and releases no water.
At the next hour both depths are 0.0160680041 m. The parent again
has 522.000061 kg/m³. The corrected result is 522 kg/m³.

## Propagation into the balance

- P61 at 7/122 hour 16 releases 0.747623213 versus 0.7518625 mm.
  Daily FIN is 25.5964417 versus 25.6006811 mm. At balance hour 20
  layer 2 holds 27.8618280 versus 27.8622508 mm against its
  27.8622508 mm upper limit. Only Rust counts layer 1 as supported.
  Wet depth is 0.600000143 versus 0.700000167 m. Lateral flow is
  0.925819390 versus 0.978617230 mm and moves from layer 8 to
  layer 1 in the parent. The daily lateral gap peaks on 7/123
  at 0.282681 mm. The profile gap peaks four days later.
- P27 at 8/161 hour 5 reaches the same decision in layer 7.
  Liquid is 58.5019998 versus 58.5032478 mm against 58.5032478 mm.
  The parent includes layer 6. Wet depth is 0.800000191 versus
  1.000000238 m and lateral flow is 0.432151282 versus 0.459304079 mm.
  The daily lateral gap reaches 0.291507 mm that day.
- P45 at 2/144 hour 23 exhausts the pack with 0.089188543 versus
  0.101820675 mm released. FIN is 63.0274415 versus 63.0400702 mm.
  The daily runoff gap is 0.012547 mm. Wet layer decisions agree.

Winter hours and balance hours are separate clocks. WATBAL_HOURLY
distributes daily FIN over the day. The snow correction alone
matches all six W fields and all hourly wet depths on the three
decks. No change to the saturation criterion was needed.

| ID | Winter hours | Parent unequal releases | Parent unequal wet depths |
| --- | ---: | ---: | ---: |
| 87 | 60,264 | 158 | 8 |
| 53 | 61,368 | 276 | 18 |
| 71 | 61,272 | 180 | 0 |

## Matched lateral flow

P27 at 1/001 hour 1 has zero FIN and only the bottom donor.
At slope 0.367086828, the inclination agrees at 0.351815104 radians.
The sine is 0.344602287 versus 0.344602317. With identical liquid
0.0263863392 m, threshold 0.0163754784 m, upper limit 0.0726791844 m,
thickness 0.200000048 m and conductivity 1.66315003e-5 m/s,
withdrawal is 4.86859153e-6 versus 4.868592e-6 m. The single-donor
test failed with the snow change alone. Both balances now use the
existing portable arctangent and sine from ASPECT and WATBAL
(`src/portable_math.c`, `src/deterministic_trig.for`). The corrected
withdrawal and closing liquid 0.0263814703 m match Forest.

## Daily and full-period comparisons

WAT prints profile and lateral flow to 0.01 mm and runoff with
seven decimal places in scientific notation. Rust retains CSV precision.
The table gives each run's largest absolute daily gap in mm,
with Forest and Rust values on that date. Flux sums are mm and
profile sums are mm-days. The [metric changes](mccall_impact.csv)
retain the other fields.

| ID and quantity | Rust | Date | Forest | Rust value | Gap | Forest sum | Rust sum |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 87 profile | Parent | 7/127 | 353.37 | 354.1234 | 0.7534 | 856991.27 | 857007.92642 |
| 87 profile | Revised | 1/008 | 296.36 | 296.355 | 0.005 | 856991.27 | 856991.70368 |
| 87 lateral | Parent | 7/123 | 20.64 | 20.357319 | 0.282681 | 6015.62 | 6015.52158275 |
| 87 lateral | Revised | 9/137 | 9.41 | 9.405004 | 0.004996 | 6015.62 | 6015.55038321 |
| 87 runoff | Parent | 8/108 | 17.98753 | 17.990307 | 0.002777 | 237.2201156 | 237.2228813 |
| 87 runoff | Revised | 3/108 | 24.675 | 24.674995 | 0.000005 | 237.2201156 | 237.22009885 |
| 53 profile | Parent | 8/163 | 382.6 | 382.23682 | 0.36318 | 859356.47 | 859348.569698 |
| 53 profile | Revised | 1/124 | 443.46 | 443.465 | 0.005 | 859356.47 | 859356.56434 |
| 53 lateral | Parent | 8/161 | 10.3 | 10.591507 | 0.291507 | 7321.94 | 7322.07508852 |
| 53 lateral | Revised | 9/192 | 2.24 | 2.244998 | 0.004998 | 7321.94 | 7321.89863936 |
| 53 runoff | Parent | 10/154 | 0.9128153 | 0.91994375 | 0.00712845 | 157.2332769 | 157.24037461 |
| 53 runoff | Revised | 5/133 | 16.12909 | 16.129087 | 0.000003 | 157.2332769 | 157.23328176 |
| 71 profile | Parent | 7/142 | 594.49 | 594.50336 | 0.01336 | 1068375.17 | 1068376.35282 |
| 71 profile | Revised | 1/164 | 269.17 | 269.175 | 0.005 | 1068375.17 | 1068375.41914 |
| 71 lateral | Parent | 8/149 | 5.86 | 5.8650537 | 0.0050537 | 8689.36 | 8689.31076008 |
| 71 lateral | Revised | 10/245 | 0.33 | 0.32500246 | 0.00499754 | 8689.36 | 8689.26805857 |
| 71 runoff | Parent | 2/144 | 22.3164 | 22.328947 | 0.012547 | 562.090501 | 562.112763 |
| 71 runoff | Revised | 6/135 | 31.32329 | 31.323284 | 0.000006 | 562.090501 | 562.0905084 |

All 391 Rust workspace tests passed. The snow-only replay changed
505 metrics on 62 decks. Two [full replays](package.md) with both
corrections agreed on 1,674 outcomes including both expected failures,
20,064 metrics and every paired daily CSV, WAT and ELEMENT file.
Against the parent, 190 Rust histories changed across 1,183 metrics.
All changed histories use hourly balance. Native output stayed
identical. The largest increases in maximum daily profile and runoff
gaps were 0.00006 mm on 1156 and 0.000003 mm on 440. The matched
checks above support retaining both corrections.
