# Pullman P16 bottom thaw overfills the unfrozen part of a cell

**Held for Forest review.** [Archive 1429](../../../diagnostics/hillslopes/cloud/su/subtle-shipowner/wepp/runs/p16.run)
is Subtle Shipowner P16, one OFE, Pullman 2 NW WA, 1986–2000.
Use soil 7778 with KSFLAG 1, the 0.01 mm/h restrictive layer,
management 98.4, hourly balance, archived sidecars and no chemistry.
Forest `61bcd8a83c079102be01b9ae9f0ffd0ee5ee490e` and Rust
`97a735b8cc6d96276d1fb046c1b5c8a3268e13d4` are unchanged.

## First observed crossing in the small bottom melt branch

[MLTBTM lines 419–456](https://github.com/wepp-in-the-woods/wepp-forest/blob/61bcd8a83c079102be01b9ae9f0ffd0ee5ee490e/src/mltbtm.for#L419-L456)
holds the frozen thickness fixed for small retreats. It puts all
meltwater into the same cell when more than 1 mm is open. The available
pore volume also depends on porosity and the water already there.
SLSW is the volumetric liquid fraction of the unfrozen part of the cell.
WATBAL_HOURLY line 294 gives porosity as UL / DG + THETDR.

On **1986/43 hour 22**, soil layer 1, fine cell 5, the 10 mm cell
has 8.18707142 mm frozen, 1.81292836 mm open, 1.93338457 mm of ice
equivalent and no reserve. The initial liquid fraction is 0.505349576
and the porosity is 0.520894170. The cell can accept only
`1.81292836 × (0.520894170 − 0.505349576) = 0.02818124` mm.
Net heat of 3.68873811 W/m² for 3,600 seconds melts 0.03964017 mm
using 335 MJ/m³. Forest leaves 1.89374445 mm of ice and raises the
liquid fraction to **0.527214825**, exceeding capacity by 0.011459 mm.
Water is conserved locally but the partition is infeasible.

On **1990/361 hour 24**, layer 1 cell 6, the open thickness stays
1.54227391 mm. The liquid fraction goes from 0.994885445 to
**1.02457774** with 4.26134682 W/m² net heat. The water alone exceeds
the entire open volume. Across the history this branch crosses porosity
from within capacity 18 times and crosses from at most one to above
one twice. These counts exclude updates that start above each bound.

The Rust [thaw_front](../../../src/continuous/frost.rs) uses the same
open-thickness test for surface and bottom thaw. Review both directions.
A repair must account for excess water and latent heat. Simply capping
the concentration would lose water.

## Runoff investigation

On 1990/362 hour 15 the Forest and Rust liquid fractions in cell 6 were
0.914732039 and 0.91487193. The conductivity polynomial in FROSTN is
near zero here. Lower heat flux was 0.967966676 vs 0.6838919 W/m².
By 1991/14 the entering top-cell ice was 1.963584 vs 1.990776 mm.
The previous evening's total soil water was 361.27 vs 361.2634 mm
and snow was 26.38 vs 26.383478 mm. On 1991/14 both received 5.1 mm
precipitation. Rain plus melt was 27.46 vs 27.455938 mm.
GRNA received effective conductivity 9.32642763e-9 vs 8.069988e-9 m/s
and calculated 15.5213615 vs 16.313581 mm of runoff before recession
infiltration. The largest daily WAT runoff difference was **0.79836 mm**,
15.35245 vs 16.15081 mm. Across 5,479 days the totals were 278.3117797
and 279.115983014 mm. See [output precision](package.md).
The cell violation is independently reproducible. Its contribution to
the January runoff gap remains unmeasured until a corrected replay.

## Reproduce

From the Rust repository root with a Forest clone containing the pinned
revision, run the [driver](pullman_trace.sh) in a fresh directory.

```bash
pkg=docs/work-packages/20261213_archive_parity
work=$(mktemp -d)
bash "$pkg/pullman_trace.sh" "$work/native" ../wepp-forest
cargo build --release --locked
hill="$work/native/native"
python3 -B "$pkg/run.py" "$work/pair" "$hill" "$hill" target/release/wepp-forest-rs --only 1429
python3 -B "$pkg/compare.py" "$work/pair" --only 1429
grep '^1429,runoff_mm,' "$work/pair/metrics.csv"
```

The [observer](pullman_trace.diff) runs only in scratch. The driver
compares WAT and ELEMENT byte for byte against the unmodified binary
and checks both melt calculations. Each record starts with year, Julian
day, hour, layer and cell. BTMIN gives thickness, frozen depth, ice,
liquid fraction, porosity, net flux, elapsed time and water reserve.
BTMSMALL gives melt ratio, retreat, open thickness and liquid fraction.
BTMOUT gives frozen depth, ice, liquid fraction and time used. Lengths
are metres, flux is W/m² and time is seconds.
