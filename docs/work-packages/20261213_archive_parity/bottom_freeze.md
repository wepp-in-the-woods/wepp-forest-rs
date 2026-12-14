# Pullman bottom freezing spends time in an already frozen cell

**Repaired in both models.** See the [corrected replay](#corrected-replay).

## Original failure

On both controls the first failure is OFE 1, 1986/039, hour 5.
In FRZNG, a fully frozen cell with
no migration, zero remaining thickness and zero latent heat demand
consumes one second. That time belongs to the next cell. This is the
bottom-freezing path (FRZFLG 1). The [Grand Lake correction](grand_lake.md)
covers the separate top-freezing path (FRZFLG 2).

## Replay

[733, P133](../../../diagnostics/hillslopes/cloud/fr/fractious-injustice/wepp/runs/p133.run)
and [738, P138](../../../diagnostics/hillslopes/cloud/fr/fractious-injustice/wepp/runs/p138.run)
use Pullman 2 NW WA weather, one OFE, hourly balance, 7778 soil,
KSFLAG 1, management 98.4, initial saturation 0.75 and the restrictive
layer line `1 10000.0 0.01`. P133 uses Palouse-Thatuna silt loams on
300 m and P138 uses Palouse silt loam on 63.6 m. Keep all inventoried
sidecars including `wepp_ui.txt`. Neither control selects chemistry.

From the Rust repository root with a Forest clone next to it, run

```bash
pkg=docs/work-packages/20261213_archive_parity
work=$(mktemp -d)
bash "$pkg/bottom_freeze.sh" "$work/check" ../wepp-forest
```

The [script](bottom_freeze.sh) exports Forest
`77f6f327fbb3081ab3685af17b7a20b7802a8287` and Rust
`b50c0cae7e9fe511975009f942a9611f93b1bb61`. The [probe](bottom_freeze.diff)
applies only to a scratch copy. It checks the instrumented Forest WAT
and ELEMENT against clean outputs byte for byte. Each control replays
1986–2024 from the start. The script asserts the parent failure and
compares two independent single-hour substitutions per deck. A
`lookup` file supplies the geometric face to LOCATE on one call inside
FRZNG. Only the working indices change. FRDP, FRZDP, the heat path,
water, ice and forcing remain as calculated for the entering history.

## First failure

Five full 10 mm cells give FRDP 0.0499999970 m. Forest
`src/frostn.for:387` calls LOCATE with the starting convention.
Truncating the depth in millimetres selects layer 1 cell 5.
`src/frzng.for:166–171` takes LNFRST and FLNFRS directly.
The flag is 1 and frozen thickness equals the entire cell thickness.
VARTHK, HTREQ and QWET are all zero. Line 525 raises FLFZT to one
second and line 669 debits it from the hour. Cell 5 advances zero
and its stored liquid fraction is reset to the dry point.

P133 enters with QHTOUT −70.4022446 and QDRY 3.83830690 W/m².
Cell 6 has 0.0164122175 mm of ice, liquid fraction 0.279872596 and
10 mm of unfrozen thickness. With the same inputs, looking up the
50 mm face starts in cell 6. The required energy is 937573.188 J/m²
in both cases. The ratio of the advances follows 3599/3600.

| 1986/039 hour 5, cell 6 | Parent | Geometric lookup |
| --- | ---: | ---: |
| Time available (s) | 3599 | 3600 |
| P133 frozen thickness (mm) | 2.55514565 | 2.55585555 |
| P133 ice water equivalent (mm) | 0.731527456 | 0.731726177 |
| P138 frozen thickness (mm) | 2.57540448 | 2.57612043 |
| P138 ice water equivalent (mm) | 0.750566949 | 0.750765670 |

Rust `src/continuous/frost.rs` selects the first cell with unfrozen
thickness in `freeze_fine_front_with_resistance_feedback`. In the
scratch hourly trace P133 cell 6 ends at 2.55585555 mm and 0.731726177
mm ice. Review the separate dry-point reset on a revisited full cell
when the Forest behavior is settled.

## Deck impact

The parent starts in a full cell 329 times on P133 and 311 on P138.
The later controls independently change 1986/344 hour 4 at 50 mm on
P133 and 2014/316 hour 24 at 60 mm on P138. The next cell advances
3.18242400 vs 3.18330782 mm on P133 and 2.40601203 vs 2.40668072 mm
on P138. No control changes more than one hour's starting lookup.

WAT Q in mm uses scientific notation with seven decimal places. Rust
keeps the printed CSV values. Sums cover 14,245 daily rows per deck.

| Q (mm) | Forest parent | First control | Later control | Rust |
| --- | ---: | ---: | ---: | ---: |
| P133 1987/037 | 6.638028 | 6.638028 | 6.638027 | 6.461435 |
| P133 sum | 688.8864905988 | 688.8864995988 | 688.8864397688 | 687.96243485014 |
| P138 2014/329 | 3.173054 | 3.173054 | 3.174093 | 3.0124257 |
| P138 sum | 637.35997962 | 637.36000472 | 637.36104812 | 637.202080172 |

The two event rows show the largest parent–Rust daily gaps, 0.176593
and 0.1606283 mm. Changing the first lookup alone moves Q by at most
0.000010 and 0.000020 mm, both on 1986/055. The later controls move
Q by at most 0.000036 mm on 1987/004 and 0.001039 mm on 2014/329.
These checks establish a time accounting defect. Attribution of the
full runoff differences remains open.

## Corrected replay

The [Forest work package](https://github.com/wepp-in-the-woods/wepp-forest/blob/a430e57c95d2b0089858a50c3f963b3d048aee4a/docs/work-packages/20261213_bottom_freeze/package.md)
landed on `wepp_260430_negmeltfix_comparator` at
`a430e57c95d2b0089858a50c3f963b3d048aee4a`, verified against remote
HEAD. Both builds completed all 55 watchlist cases. The 61 focused
Forest checks passed. The wider Forest suite reproduced three failures
and three setup errors on the parent. Rust passed formatting, 367
workspace tests and the locked release build. Three external replay
tests were ignored by the default workspace run.

Forest [845805e21](https://github.com/wepp-in-the-woods/wepp-forest/commit/845805e21a2fb2203878c6c796df1ea5f78fbd1a)
shares the existing top-freezing check with bottom freezing. At the
initial lookup it skips fully frozen cells without changing heat
resistance, consuming time or resetting their liquid fraction.
The [production probe](https://github.com/wepp-in-the-woods/wepp-forest/blob/845805e21a2fb2203878c6c796df1ea5f78fbd1a/docs/work-packages/20261213_bottom_freeze/probe.for)
checks both decks at the 50 mm face, a 100 mm layer boundary and
profile end. Six of 18 controls fail on the Forest parent. All pass
after the change at both -O0 and -O2. The full histories have zero
starts in a fully frozen cell, down from 329 and 311.

Rust `c638067af05b99682c9b901aed9e784c1efcccd1` removes a separate
write to the dry point on the rounded lookup. The active cell already
received the whole hour. On the parent the focused P133 test changed
the skipped liquid fraction from 0.28 to 0.134. Rust now preserves it
and matches the corrected single-precision cell 6 frozen depths and ice
stocks in the table above for both P133 and P138. The P143 profile-end
test now requires all frozen cells to keep their entering state.

Use the original [reproducer](bottom_freeze.sh) for the single-hour
ablation. To check the production change from the Rust root with a
Forest clone containing the completed package, run

```bash
pkg=docs/work-packages/20261213_archive_parity
work=$(mktemp -d)
bash ../wepp-forest/docs/work-packages/20261213_bottom_freeze/replay.sh "$work/pair"
cargo fmt --all --check
cargo test --workspace --locked
cargo build --release --locked
python3 -B "$pkg/run.py" "$work/pullman" "$work/pair/fixed/src/wepp_hill" \
    "$work/pair/fixed/src/wepp_hill" target/release/wepp-forest-rs --only 733 738
python3 -B "$pkg/compare.py" "$work/pullman" --only 733 738
```

The two focused controls use no chemistry. For the full archive use
the [separate WQ build](package.md#reproduce) at
`f2a99bf7906db066763f27a8f0bbb65ce84750c3` in the chemistry slot and
remove the ID filters. Compare with Forest `77f6f327f` and Rust
`6506529b06be226347c44c7b3a68e426e591b827` before the corrections.

| Q (mm) | Corrected Forest | Corrected Rust | Absolute difference |
| --- | ---: | ---: | ---: |
| P133 1987/037 | 6.461435 | 6.461435 | 0 |
| P133 new maximum, 1997/050 | 0.7555075 | 0.7555261 | 0.0000186 |
| P133 total | 687.9624288795 | 687.96243485014 | 0.00000597064 |
| P138 2014/329 | 3.012409 | 3.0124257 | 0.0000167 |
| P138 new maximum, 1986/357 | 3.827018 | 3.826994 | 0.000024 |
| P138 total | 637.20202934 | 637.202080172 | 0.000050832 |

The repeated correction closes the large event differences left by
the isolated single-hour controls. P133 maximum profile difference
fell from 1.2744 to 0.00656 mm and maximum sediment delivery difference
from 0.2843571927 to 0.0005053458 kg/m. P138 maximum peak difference
fell from 0.0785694 to 0.0004894 mm/h.

All 1,674 outcomes held. The 1,672 paired Rust daily files matched
byte for byte. Native WAT or ELEMENT changed in 331 histories. Of
these, maximum daily Q gaps shrank on 273, held on 31 and grew on 27.
[1,596 changed metrics](bottom_impact.csv) across 327 histories
reconstruct all 20,064 comparisons after the solar update.

* The largest increase in maximum Q difference was 0.00748 mm on
  tile 1608 (2015/362, 19.04641 vs 19.029182 mm).
* On Grand Lake bed 36, archive 1503, the maximum daily Q difference
  fell from 0.034301 to 0.000004 mm. Maximum profile difference grew
  from 0.19357 to 0.29709 mm (2021/128, 113.38 vs 113.08291 mm).
  Evaporation differs by 0.2882884 mm on 2021/121 and deep percolation
  by 0.11218434 mm on 2021/216. These remain open.
