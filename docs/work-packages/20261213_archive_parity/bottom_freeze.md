# Pullman bottom freezing spends time in an already frozen cell

**Halted on a confirmed Forest defect.** On both controls the first
failure is OFE 1, 1986/039, hour 5. In FRZNG, a fully frozen cell with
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

The recommended Forest correction is to advance the bottom starting
indices past verified full cells before charging time or triggering
a revisit. Preserve the heat path and genuine partial cells. Check
the handling of cell flags, liquid fraction and refreezing at layer
boundaries with matched inputs before replaying both full histories.
