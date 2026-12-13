# Crop nutrient stress and the archived hillslopes

The largest coupled runoff and sediment differences follow the crop
growth response to nitrogen. Supplying the same prior-day nitrogen
factor to GROW and Rust removes most of the gap on Palouse, P138,
Pullman and both spray decks. Phosphorus matters separately on the
P-limited control (1666). This is a sensitivity test. Neither the
chemistry nor the released runners were changed.

## Repeat the comparison

From the Rust repository root, provide local clones with Forest
`a18d67db0b561fe61ea03df2c2393e4594fc100f` and WEPP-WQ
`f2a99bf7906db066763f27a8f0bbb65ce84750c3` available. Rust source is
`b64f9a106062a4d466eae7807f4c1b76fc522a78`. The [script](replay.sh)
builds fresh archives with the system GNU Fortran and locked Cargo
dependencies. Allow about 4 GiB. Append `--only 1639` to focus on
Palouse. An unrestricted pass compares the resulting CSV byte for byte.

```bash
work=$(mktemp -d)
pkg=docs/work-packages/20261213_archive_parity/stress
bash "$pkg/replay.sh" "$work/run" ../wepp-forest ../WEPP-WQ
```

The [driver](../stress.py) selects all 30 coupled successes from the
[archive status](../status.csv). Cook's three water-only fallbacks
have no native stress history. The original coupled rows reproduce
the [archive](../package.md) on all 81,076 OFE-days. [Metrics](metrics.csv)
retain the first maximum absolute daily gap, values, date and full
period sums by field. The archive's precision and summation rules
apply. Each run starts at the first climate day with independent
copies of the archived inputs.

* **coupled** runs the two production models with the archived config.
* **water** leaves the chemistry configuration inactive in both.
* **n**, **p** and **both** run Rust chemistry normally but substitute
  the specified Forest factor when limiting the next day's growth.
  The other factor remains local. Every OFE starts at 1 and retains
  the previous day's values across year boundaries. The scratch code
  checks year, Julian day, OFE and complete trace consumption.
* The Palouse-only **daily**, **omit** and **combined** controls
  below retain Rust's own feedback throughout.

[Forest instrumentation](forest.diff) records the end of CONTIN's
chemistry call. WAT and ELEMENT must match the original native run
byte for byte. In `results/ID/stress.txt` each row contains year,
Julian day, OFE, N and P factors, plant N, N target, biomass, root
depth, summed nitrate and ammonium, first layer temperature, total
buried dry residue, plant P, P target, shoot mass, surface residue
and leaf area index. The [Rust instrumentation](rust.diff) changes
only the selected experiment. Each run retains its own daily files
and ledgers.

## Largest daily runoff gaps in mm

| ID | Case | Coupled | Water only | Forest N | Forest P | Both |
|---|---|---:|---:|---:|---:|---:|
| 1628 | P138 | 9.417396 | 0.081092 | 0.079641 | 9.417396 | 0.079641 |
| 1667 | Pullman SoilN | 8.370885 | 0.014165 | 0.000113 | 8.370885 | 0.000113 |
| 1668 | Pullman stock | 8.260592 | 0.006979 | 0.000996 | 8.260592 | 0.000996 |
| 1623 | Spray | 4.591797 | 0.000147 | 0.000236 | 4.591797 | 0.000236 |
| 1612 | Daily spray | 4.175727 | 0.000153 | 0.000157 | 4.175727 | 0.000157 |
| 1639 | Palouse | 1.801439 | 0.001013 | 0.080192 | 1.801439 | 0.080192 |
| 1666 | P limited | 0.089769 | 0.052065 | 0.089769 | 0.005537 | 0.005537 |

Except on 1666, the N and both daily CSVs are byte-identical, as are
P and coupled. With both factors matched, maximum daily differences
across all 30 runs are 0.0801915 mm of runoff, 0.04860143 mm/h of
peak flow and 0.001098434436 kg/m of sediment. All three are on 1639.

## Palouse from the beginning

[Input 1639](../../../../diagnostics/hillslopes/watchlist/palouse-buried-residue/p2.run)
is a 30-year single-OFE Pullman wheat and barley rotation with hourly
balance, V7778, KSFLAG 1, management 98.4, stock rate 0.8 and the
initial buried residue in layer 1. On year 1 day 151 both models
have 536.403 kg/ha biomass and 802.643 mm rooting depth. This is the
first day the N growth factors differ. Forest has 9.480399 kg N/ha
in the plant against demand 18.919506. Rust has 9.376538 against
18.919464. The zero-growth boundary is half of demand plus half of
0.0001 kg/ha. The stocks fall on opposite sides.

The [matched-input probe](probe.sh) links computeNutrientStress from
the built WQ library and extracts the stock Rust stress function
from the pinned source. Using the same single-precision inputs gives
0.006344051 and 0.006344004 for the Forest pair, zero in both for
the Rust pair. On day 152 Forest biomass reaches 537.327 kg/ha while
Rust remains at 536.403. On day 155 WAT transpiration reaches 0.76
versus 0.7504649 mm. The first daily sediment gap above 0.0051 kg/m
occurs in year 2 on day 124 at 2.940 versus 2.825853 kg/m.

Before the year 28 day 150 storm, Forest and Rust respectively have
310.18 and 309.86038 mm soil water, 317.111 and 296.388 kg/ha
biomass and 141.645 mm root depth. The previous day's N factors
are already close at 0.954115 and 0.954006. Matching the entire
history captures accumulated differences.

| 28/150, 36.4 mm precipitation | Forest | Rust | Rust with Forest N history |
|---|---:|---:|---:|
| Runoff (mm) | 7.198942 | 7.240339 | 7.198940 |
| Peak (mm/h) | 16.366 | 16.627121 | 16.366330 |
| Sediment (kg/m) | 36.787 | 38.621164 | 36.788098 |
| 30-year total sediment (kg/m) | 104.518 | 108.799281 | 104.520136 |

## What changes nitrogen availability

The [earlier decomposition investigation](../../20261212_wq_hunt/package.md#diagnostic-substitutions)
identified different choices for solute transport and residue turnover.
Here **daily** moves nitrate once per layer from top to bottom using
the combined downward, lateral and runoff depth, excluding upward
transfers. It keeps Rust's chemistry. **omit** disables only the
nitrate transfer to active organic N during decomposition. **combined**
does both. All three use the unmodified Palouse input.

| Through 1/151, kg N/ha | Plant | Nitrate | Gas loss | Bottom export | Lateral export |
|---|---:|---:|---:|---:|---:|
| Forest | 9.480399 | 3.159195 | 51.3904 | 10.5284 | 0.2940 |
| Rust | 9.376538 | 1.731286 | 58.8202 | 1.8643 | 2.9247 |
| Daily | 9.374850 | 3.157358 | 51.3623 | 10.5285 | 0.2940 |
| Omit | 9.583999 | 1.733117 | 58.8483 | 1.8643 | 2.9247 |
| Combined | 9.582306 | 3.159188 | 51.3905 | 10.5285 | 0.2940 |

Plant and nitrate are end-of-day stocks. The last three columns are
sums of N ledger fluxes since day 1. Rust immobilizes 0.238861 kg N/ha
in that period. Daily routing brings exports close but leaves the
largest sediment gap at 1.83235 kg/m. Omission alone reduces it to
0.14366 and both changes to 0.06323 kg/m. Even the combined case
overshoots plant N on day 151 and leaves a 1.095 mm peak daily runoff
difference over 30 years. The split between nitrate accessible to
roots and the lower profile still needs a layer-level comparison.

Keep the actual withdrawal order and donor-limited immobilization.
An upward water transfer can carry dissolved N. Moving that N again
requires a subsequent withdrawal. The residue transfer credits active
N by the amount it removes from nitrate. Across the original 10,957
days the largest absolute N ledger residual from opening stock plus
external inputs less exports and closing stock is 0.0000121 kg/ha or
less in Forest and below 1e-11 in Rust. Balance checks do not select
a turnover rate. These controls attribute the hydrology response and
leave independent chemistry validation open.
