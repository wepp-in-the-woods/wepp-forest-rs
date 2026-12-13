# Grand Lake P23 freezes an already frozen cell

**Corrected in Forest and verified in Rust.** When the upper layer
freezes over a thawing lower front (FRZFLG 2),
rounding the depth of a cell face can put the starting point back in
a full cell. With zero unfrozen thickness, zero migration and zero
advance there is no latent heat demand in that cell. It must consume
no time. Starting there also changes whether the next cell receives
front advance or refreezing of stored water.

## Verified correction

The [Forest work package](https://github.com/wepp-in-the-woods/wepp-forest/blob/61bcd8a83c079102be01b9ae9f0ffd0ee5ee490e/docs/work-packages/20261213_freeze_start/package.md)
includes the committed P23 files and a bounded production FRZNG probe.
Verified the remote default branch at merge
`61bcd8a83c079102be01b9ae9f0ffd0ee5ee490e` with the tested source tree.
The [source change](https://github.com/wepp-in-the-woods/wepp-forest/commit/49313438af961dc5014f3de324314e204c7fcf7e)
skips fully frozen cells at the upper front before the first heat
step. It preserves LOCATE, the heat path, partial cells and refreezing
after a real advance. Starts in a full cell fall from 538 to zero
in this branch. The corrected history repeats all affected hours.
The one-hour experiment below remains tied to the parent.

Rust `61436a73f5c53876aee4bc87c5992cec6a73d1e7` passes the already
selected cell to the advance routine. The existing physical selection
was correct. The advance now uses the same starting point as the
refreezing check. Bottom freezing keeps its separate dry-point rule.
The [matched regression](../../../src/continuous/frost.rs) supplies
the two measured surface temperatures, thermal resistances, lower
heat fluxes, active stocks and a 109.9 mm partial-cell control to the
production routine. It checks native ice and frozen thickness, flag,
unchanged liquid, reserve and surrounding cells. With no migration,
the independently available ice equivalent is the absolute surface
heat flux times 3,600 seconds divided by 335 MJ/m³.

| OFE 1 daily runoff (mm) | Parent Forest | Corrected Forest | Rust |
|---|---:|---:|---:|
| 2021/85 | 1.745401 | 0.3136489 | 0.3211129 |
| 2021/92 | 19.92747 | 16.79530 | 16.804667 |
| Full period | 168.19546089 | 154.29578829 | 154.379545445 |

The maximum daily gap drops from 3.122803 mm to 0.012133 mm
(2022/61, Forest 8.432958 and Rust 8.445091). Full-period Rust
runoff exceeds Forest by 0.083757155 mm. The maximum profile water
gap drops from 6.33462 to 0.04924 mm and peak from 0.53832 to
0.00346316 mm/h. No reported sediment leaves the plane.

### Full archive

Replayed all 1,674 inputs with identical [statuses](status.csv).
The Rust parent was `0d9927ae7194467d6980e9a3f91cef6220b1e4d2`,
Forest parent `a18d67db0b561fe61ea03df2c2393e4594fc100f` and
WEPP-WQ `f2a99bf7906db066763f27a8f0bbb65ce84750c3` throughout.
All 1,672 comparable Rust daily files matched byte for byte.
In Forest, 66 WAT and 59 ELEMENT files changed across 67 decks.
[Replacement rows](freeze_impact.csv) include all affected IDs.
The parent replay exactly matches the previous results through
[return flow](return_impact.csv).

| Maximum daily runoff gap (mm) | ID | Before | After |
|---|---:|---:|---:|
| Low severity fire | 1514 | 3.122803 | 0.012133 |
| Short grass | 1518 | 2.990977 | 0.023162 |
| Shrub | 1522 | 2.551715 | 0.0270543 |
| Skid | 1526 | 0.0325446 | 0.0774766 |
| Tall grass | 1530 | 2.822481 | 0.044049 |

Across the 67 histories the runoff maximum decreased for 21, increased
for 12 and stayed unchanged for 34. The largest increase was on
[skid sandy loam](../../../diagnostics/hillslopes/forest2006/skid-sandy-loam/p23.run)
on 2022 day 61. Forest changed from 6.175508 to 6.130576 mm while
Rust gave 6.2080526 mm. Three-year totals were 125.134344771,
124.969347052 and 125.336226131 mm respectively. Retain the
difference for separate investigation.

### Repeat the corrected result

Use the [archive recipe](package.md#reproduce) with each pair of
revisions above. Keep both output trees. The following commands run
from the Rust repository root with parent and fixed pointing to the
two scratch directories. Formatting and all 352 Rust tests passed.

```bash
cargo test --locked --lib grand_lake_top_freezing_starts_below_full_cells
pkg=docs/work-packages/20261213_archive_parity
python3 -B "$pkg/rain_impact.py" "$parent/archive" "$fixed/archive" >"$fixed/freeze.csv"
cmp "$pkg/freeze_impact.csv" "$fixed/freeze.csv"
```

## First failure on the parent

The [Grand Lake control](../../../diagnostics/hillslopes/forest2006/low-sev-fire-sandy-loam/p23.run)
is inventory 1514, OFE 1, 2020–2022, soil 2006.2, KSFLAG 1, management
98.4, hourly balance, no chemistry. Retain all archived sidecars and
the restrictive layer line `1 25.0 0.00036` below the 400 mm sandy loam.
The full history has 538 starts in a full cell in the traced branch.

At 2020 day 346 hour 24 the first ten 10 mm cells are completely frozen.
[WATDST](https://github.com/wepp-in-the-woods/wepp-forest/blob/a18d67db0b561fe61ea03df2c2393e4594fc100f/src/watdst.for#L373-L399)
sums the thicknesses in single precision. TFRDP is 0.0999999866 m.
[LOCATE](https://github.com/wepp-in-the-woods/wepp-forest/blob/a18d67db0b561fe61ea03df2c2393e4594fc100f/src/locate.for#L48-L132)
truncates the starting index to layer 1 cell 10.
[FRZNG](https://github.com/wepp-in-the-woods/wepp-forest/blob/a18d67db0b561fe61ea03df2c2393e4594fc100f/src/frzng.for#L480-L518)
applies its one-second minimum to this empty step. Layer 2 cell 1
advances 1.55530893 mm in the remaining 3,599 seconds. Passing the
geometric 100 mm face to LOCATE alone starts in layer 2 cell 1 and
gives 1.55574107 mm over 3,600 seconds. The ratio of advances matches
3599/3600. Printed daily runoff is unchanged throughout this replay.

## First 110 mm case

On 2021 day 77 hour 24, eleven full cells give TFRDP 0.109999985 m.
The next cell has ice at the bottom (flag 3), 5.42886928 mm frozen,
0.528737961 mm ice water equivalent and liquid fraction 0.341103613.
The layer has 11.2491697 mm stored water. Surface heat flux is
−1.42633390 W/m² and QDRY is zero in both runs.

| Result in FRZNG | Reconstructed lookup | Geometric lookup |
|---|---:|---:|
| Starting layer, cell | 2, 1 | 2, 2 |
| Time spent in the full cell (s) | 1 | 0 |
| Time in FRZNW (s) | 3599 | 0 |
| Cell 2 frozen thickness after (mm) | 5.42886928 | 5.47380513 |
| Cell 2 ice water equivalent after (mm) | 0.544047856 | 0.544065726 |
| Cell 2 flag after | 3 | 2 |
| Layer 2 stored water after (mm) | 11.2338597 | 11.2491697 |

The empty step triggers the [revisit branch](https://github.com/wepp-in-the-woods/wepp-forest/blob/a18d67db0b561fe61ea03df2c2393e4594fc100f/src/frzng.for#L242-L266).
At the geometric face FRZNG enters cell 2 directly. This experiment
isolates a starting-cell error. The priority of refreezing after an
actual advance is a separate model decision. Preserve genuine partial
cells and check both sides of the face when fixing Forest.

## Runoff impact

Each control changes only one LOCATE argument on one call, keeping
FRZDP, heat flux, geometry, water and ice stocks intact. The 110 mm
control starts from the original history, independent of the 100 mm
control. WAT Q is in mm with seven significant digits. Totals sum
the 1,096 daily outputs. Rust prints round-trip single precision.

| Runoff (mm) | Forest parent | 110 mm control | Rust |
|---|---:|---:|---:|
| 2021 day 85 | 1.745401 | 0.3136473 | 0.3211129 |
| 2021 day 92 | 19.92747 | 16.79530 | 16.804667 |
| Full history | 168.19546089 | 154.29573370 | 154.379545445 |

Day 92 has both the largest parent–Rust gap (3.122803 mm) and
the largest response to the lookup (3.13217 mm). Before day 85,
Forest and Rust both have 54.30 mm snow water and about 114.11 mm
profile water. With 2.80 mm liquid input, fine-cell ice matters for
infiltration. At FRSOIL entry layer 2 cell 2 contains 3.382791 versus
2.089158 mm ice water equivalent. There is already a difference on
2020 day 345 (0.947577 versus 1.124671 mm), before the first failing
lookup. The single-hour control leaves a 0.083812 mm period difference.

[Rust](../../../src/continuous/frost.rs) selects the first cell with
remaining unfrozen thickness in `freeze_fine_front_with_resistance_feedback`.
It separately revisits cells after completing a front step.

## Reproduce the original diagnostic

Use Rust `37566506d93fd1b52296857a445d164c6a3e62bb` for the runner and
the scripts from this package. From the Rust repository root run

```bash
pkg=docs/work-packages/20261213_archive_parity
work=$(mktemp -d)
bash "$pkg/grand_lake.sh" "$work/gl" ../wepp-forest
native="$work/gl/parent"
cargo build --locked --release
python3 -B "$pkg/run.py" "$work/archive" "$native" "$native" target/release/wepp-forest-rs --only 1514
python3 -B "$pkg/compare.py" "$work/archive" --only 1514
grep '^1514,runoff_mm,' "$work/archive/metrics.csv"
```

The [script](grand_lake.sh) builds Forest
`a18d67db0b561fe61ea03df2c2393e4594fc100f` in scratch. It checks
the [observer](grand_lake.diff) against unmodified WAT and ELEMENT
byte for byte, verifies identical inputs at each selected hour and
checks both outcomes. In each trace, FRONT gives date, hour, depths
(m), indices, QHTOUT, QDRY and surface thaw depth. IN gives layer,
cell, thickness, flag, frozen depth, ice, liquid fraction and layer
reserve. STEP gives layer, cell, unfrozen thickness, advance, seconds
and migration rate. REFREEZE gives indices and seconds offered and
used. OUT records both layer 2 cells before bottom melt. Depths and
water equivalents are in metres and the migration rate is in m/s.
