# Slope radiation changes the meltwater reaching the soil

**Corrected in Rust and replayed.** The [two-day FIN check](p351.md#daily-balance-sensitivity-on-1412)
isolated the daily water difference on
[1412](../../../diagnostics/hillslopes/cloud/si/single-input-acceptance-20260925/wepp/runs/p1.run).
Both meltwater inputs now agree with Forest without substitutions.

## First difference

The deck uses McKenzie Bridge RS OR, 2020–2021, two 10 m OFEs, slope
0.1, azimuth 180°, BOULDERCREEK soil 7777, KSFLAG 1, initial saturation
0.42, restrictive conductivity 0.46 mm/h and management 98.4. Retain
`frost.txt` and daily balance. There is no `wepp_ui.txt`.

ASPECT converts the 44.17° station latitude and slope to 0.671243370
radians of equivalent latitude in Forest. Parent Rust returns 0.6712434,
one single-precision step away. On 2020/003 with 151 langleys, SUNMAP
gives 7.51289988 vs 7.512899 MJ/m² on this slope. At hour 8, RADCUR
agrees at 0.277614862 and horizontal potential agrees at 11.5950384
MJ/m². HR_TMP delivers 0.179878026 vs 0.179878011 MJ/m² to MELT.
The snow history then affects both soil storage and percolation.

Rust used platform single-precision functions in parts of ASPECT,
PSOLR, SUNMAP, RADCUR and HRTMP. Forest links `src/portable_math.c`
and `src/deterministic_trig.for`. Use the same bounded sine and cosine
kernel throughout solar forcing, and evaluate inverse trig and powers
in double precision before rounding to REAL. The existing equations
come from openWEPP `ce22bcd`, `runtime_inputs/06_simimpl28_hourly_forcing.rs`.
There is no adjustment to melt rates or drainage criteria.

## Independent reproduction

Use Forest `77f6f327fbb3081ab3685af17b7a20b7802a8287`, Rust parent
`38724452f3b090b74dae1203c3900603567a1376` and corrected Rust
`39ecbfa3042958be4de261cc217b38340b35d21a`. From the Rust root run

```bash
pkg=docs/work-packages/20261213_archive_parity
work=$(mktemp -d)
bash "$pkg/solar_check.sh" "$work/solar" ../wepp-forest
cargo test --workspace --locked mckenzie_bridge_slope_radiation_reaches_melt
```

The focused test failed on the parent's equivalent latitude. The
[separate driver](solar_check.sh) builds the production routines with
the native makefile's math wrappers and compiles each Rust revision
directly. It supplies identical daily radiation and temperature
extremes for all 731 days. All 17,544 corrected records match as
single-precision values, including geometry, day length, declination,
radiation, cloud fraction, hourly ratio and air temperature before
smoothing. This check calls the routines at every hour independently
of whether the runner activates winter.

## Complete histories

Repeat the [archive replay](package.md#reproduce) at both revisions
using the [same Forest and WQ builds](p351.md#archive-impact). For a
focused run append `--only 1412` to both Python commands. The following
depths are in mm. WAT prints profile water to 0.01 mm, Q and deep
percolation with seven decimal places in scientific notation. Rust
values retain CSV precision.

| 1412 comparison | Forest | Parent Rust | Corrected Rust |
| --- | ---: | ---: | ---: |
| OFE 1 profile water 2020/095 | 486.69 | 486.56558 | 486.68848 |
| OFE 1 deep percolation 2020/100 | 12.88375 | 12.823799 | 12.883754 |
| Q sum, 1,462 OFE-days | 67.164568 | 67.16464578 | 67.16458488 |
| Deep percolation sum | 4820.07818632 | 4820.07606891 | 4820.07835102 |

Maximum profile difference fell from 0.12442 to 0.005 mm and deep
percolation from 0.059951 to 0.000070 mm. The largest Q difference
fell from 0.0000207 to 0.000008 mm (OFE 2, 2020/319, 15.79748 vs
15.797488). P351 retains its 0.000010 mm maximum Q difference.

All 1,674 outcomes held and all 1,672 paired native WAT and ELEMENT
histories were byte-identical to the previous run. Rust daily CSVs
changed for 1,547 histories. [6,197 replacement rows](solar_impact.csv)
cover 1,325 histories with changes to the archived metrics. Applying
these after the drainage rows reproduces all 20,064 metrics.

* Of the changed histories, maximum Q differences shrank on 184,
  held on 1,286 and grew on 77. The largest increase was 0.0007214 mm
  on 709. The largest increase in maximum profile difference was
  0.01810 mm on 610 (now 0.03175 mm on 1993/103).
* On 1372, maximum snow and profile differences fell from 0.629566
  and 0.59547 to 0.005 mm each. On 618, the maximum peak difference
  fell from 0.219873 to 0.00047442 mm/h. ELEMENT prints peaks to
  0.001 mm/h.

## Next water-only histories

Replay Pullman 2 NW WA from 1986 through 2024 in order. Both decks
use one OFE, 7778, KSFLAG 1, management 98.4 and hourly balance.
Keep the archived sidecars. Neither control selects chemistry.

* [733, P133](../../../diagnostics/hillslopes/cloud/fr/fractious-injustice/wepp/runs/p133.run)
  already differs on 1986/363 (Q 1.057462 vs 1.056223 mm).
  On 1987/011 profile water is 600.32 vs 600.3583 mm. On day 12
  the liquid input agrees to printed precision (1.45 vs 1.4466796 mm)
  while Q is 0.3753808 vs 0.32511538 mm. Compare entering ice and
  infiltration before the largest difference on 1987/037 (6.638028
  vs 6.461435 mm). Q sums are 688.886490599 vs 687.96243485 mm.
* [738, P138](../../../diagnostics/hillslopes/cloud/fr/fractious-injustice/wepp/runs/p138.run)
  ends 2014/328 with profile water 447.57 vs 447.57187 mm and snow
  2.17 vs 2.1700091 mm. The next day's 19.2 mm rain plus melt gives
  21.37 vs 21.37001 mm of liquid input and Q of 3.173054 vs
  3.0124257 mm. Check the distribution of the 2.32 mm of native
  entering ice by layer and the timing of thaw. Q sums are
  637.35997962 vs 637.202080172 mm.
