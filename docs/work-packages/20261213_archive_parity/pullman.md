# Pullman P16 bottom thaw overfills the unfrozen part of a cell

**Repaired and verified in both models.** [Archive 1429](../../../diagnostics/hillslopes/cloud/su/subtle-shipowner/wepp/runs/p16.run)
is Subtle Shipowner P16, one OFE, Pullman 2 NW WA, 1986–2000.
Use soil 7778 with KSFLAG 1, the 0.01 mm/h restrictive layer,
management 98.4, hourly balance, archived sidecars and no chemistry.
The original trace used Forest `61bcd8a83c079102be01b9ae9f0ffd0ee5ee490e` and Rust
`97a735b8cc6d96276d1fb046c1b5c8a3268e13d4`.

## Parent failure and first observed crossing in the small bottom melt branch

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

The original Rust [thaw_front](../../../src/continuous/frost.rs) used the same
open-thickness test for both directions. Capping the concentration
without moving the excess would lose water.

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
The replay below measures the combined effect of the two thaw paths.

## Reproduce the original trace

For the historical Rust comparison use a checkout at `7ef168e`.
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

## Repair and paired history

Forest [01b433db0, merged as 78ebc782a](https://github.com/wepp-in-the-woods/wepp-forest/blob/78ebc782ac175e6282e880350c97ba894f4e6464/docs/work-packages/20261213_melt_capacity/package.md)
and Rust `a0ed17eca3f81c807df2802b81693f2273d79828` now use the
open thickness and the layer's total porosity. Each thaw routine
mixes melt, held water and any release from the frozen zone, then
routes excess toward the surface or bottom. A receiver gets at most
its unfilled open pore volume. The remainder stays in the corresponding
boundary store. The pre-existing thin-cell rule still displaces the
whole pulse. The new limit uses soil properties, with no fitted
constant. The Rust translation uses Forest's single-precision products
for melted and remaining ice, including bottom thaw.

The controlled 1986/43 input now leaves SLSW at 0.520894170 and
transfers 0.011459 mm. With 10 mm open below, a receiver starting
at 0.25 ends at 0.251145899. The Rust tests also cover the reverse
direction, saturation, a partially frozen receiver with a different
porosity, and held surface water. On the parent the two test donors
ended at 0.5272148 and above 1.29 respectively. Heat-only tests now
declare positive pore capacity instead of using an empty soil record.

The instrumented Forest history showed 18 new bottom and 15 new
surface crossings on the parent and zero after repair. All 7,496
updated cells with open depth finished within capacity. The largest
absolute change in profile liquid, ice, frozen reserve and held water
across one update was 3.803e-10 m. The Forest package includes the
independent oracle, the identical-state 1990/361 probe, complete
staged P16 inputs and replay script.

On 1991/14 both models now report zero runoff. Ending profile water
is 388.29 vs 388.2859 mm. The final largest daily runoff gap is
0.0011054 mm on 1989/47, 1.965096 vs 1.9662014 mm. The 5,479-day
sums are 262.5648846 vs 262.56619338 mm. Peak, sediment and total
profile water differ by at most 0.000622 mm/h, 0.000294771 kg/m
and 0.23535 mm.

## Refreezing the returned water

The first repaired comparison exposed a Rust error on
[regional tile P2, ID 1619](../../../diagnostics/hillslopes/tile/regional-0.001-derived/hourly/p2.run).
This is a 2014–18 hourly run with soil 2006.2, the 0.001 lower
boundary, management 98.4, wepp_ui.txt and no chemistry. On 2017/15
hour 24, FRZNG receives 0.523979892 mm of surface water, a surface
temperature of −4.70830870 °C and cover resistance of 0.301902443 m² K/W.
A flux of 15.3057623 W/m² can freeze only 0.164479832 mm.
Forest uses the full hour. Rust recovered 3599.999756 seconds from
rounded ice and advanced the surface front with the remaining time.
The frozen thickness barely moved but the flag changed from 3 to 2.
That misplaced 7.87321 mm of frozen soil at the surface instead of
leaving the upper 2.12679 mm thawed.

Rust `23c9f92f4931ff0b11a00446ed0628dd0b8365de` uses the native
heat comparison before division. The regression failed with flag 2
and now preserves flag 3, 0.359500060 mm ponded and 2.41508335 mm
of ice immediately after refreezing. The intermediate 2017/17 runoff
gap of 1.4600471 mm is gone. The largest remaining gap is
0.000737 mm on 2015/362, 25.5132 vs 25.513937 mm, with sums of
521.66866159 vs 521.670114391 mm over 1,826 days.
The [scratch trace](melt_trace.sh) prints temperature, cover resistance,
lower heat, surface cooling, water frozen, seconds, initial pond and
resulting ice in native SI units.

## Full archive

Compare Forest `61bcd8a83` and Rust `7ef168e` with Forest
`01b433db0` and Rust `23c9f92`. Both use WEPP-WQ
`f2a99bf7906db066763f27a8f0bbb65ce84750c3`. All 1,674 outcomes
matched [status.csv](status.csv), including two malformed inputs
and three water-only fallbacks. Of 1,672 paired histories, Forest WAT
or ELEMENT changed on 355 and Rust daily output on 362. The
[replacement rows](melt_impact.csv) cover 362 distinct histories.
They reconstruct all 20,064 current metric rows in the
[package order](package.md). All 361 Rust workspace tests passed.

| Maximum daily absolute difference | Smaller | Unchanged among affected histories | Larger |
|---|---:|---:|---:|
| Runoff | 174 | 28 | 160 |
| Peak | 154 | 42 | 166 |
| Sediment leaving OFE | 134 | 116 | 112 |
| Total profile water | 140 | 56 | 166 |
| Tile | 2 | 357 | 3 |

The largest increase in runoff gap was [P144](p144.md), later traced
to an empty cell and corrected in both models. The coupled P138 watchlist
case 1628 had a sediment gap increase from 0.5863398753 to
1.363718888 kg/m on the maximum-day comparison. The new maximum
is on 1997/350, 43.414 vs 44.777718888 kg/m.

To reproduce the full table, use the [build commands](../20261213_hillslope_support/performance.md#reproduce)
through the WQ build with each Forest revision, and build each Rust
revision with `cargo build --release --locked`. Run [run.py](run.py)
and [compare.py](compare.py) for each pair using the [archive
instructions](package.md#reproduce). With both output directories,
run the following from the Rust repository root.

```bash
pkg=docs/work-packages/20261213_archive_parity
python3 -B "$pkg/rain_impact.py" "$before" "$after" >"$work/melt.csv"
cmp "$pkg/melt_impact.csv" "$work/melt.csv"
```

For the native refreezing trace, negative reserve reproducer and
three affected paired histories, use the [short replay](p144.md#reproduce-the-historical-failure).
