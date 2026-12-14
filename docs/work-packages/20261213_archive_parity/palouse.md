# Palouse 223 P2 and the 1 mm thaw cutoff

**Held for Forest review.** Both models melt ice without moving the
front when the calculated partial retreat is at most 1 mm. A single
such decision on year 19 day 7 changes runoff three weeks later.
The earlier soil histories already differ. This trace isolates one
contributor to the gap.

## First large front separation in year 19

[Archive 1596](../../../diagnostics/hillslopes/palouse/223/p2.run)
comes from WEPPpy `06a458221f97fb424d6a84ff7024969c3c7a83d3`,
receipt `454338-68497-223` in the [inventory](../../../diagnostics/hillslopes/inventory.csv).
Replay all 30 years from year 1 with LACCROSSE 3 ESE WA weather,
one 135.9 m OFE, management 98.4 and Walla Walla silt loam 7778.
KSFLAG is 1, initial saturation is 0.75 and the restrictive footer
is `1 10000.0 0.01`. Keep gwcoeff.txt, pmetpara.txt and the empty
wepp_ui.txt and tc.txt files. Water balance is hourly. There is
no snow override or chemistry.

Forest `91c023ad6ac7fec68bba031b34d6b56067dd1e6f` and Rust
`e614162089edaa923ca263a618b964da5c0a0822` select the same
629 hourly frost branches through day 28 of year 19. At entry to
hour 22 on day 7, layer 2 fine cell 7 is fully frozen in both,
with 0.661265571 and 0.65936946 mm ice respectively. The next
hour starts with almost the same frost depth. Branch 4 melts from
below with zero surface flux and the full 3,600 seconds available.

| OFE 1, year 19 day 7 hour 23 | Forest | Rust |
|---|---:|---:|
| Entering frozen soil, mm | 8.98085069 | 8.977921 |
| Entering ice, mm water equivalent | 0.593872741 | 0.5919766 |
| Entering open soil liquid fraction | 0.0661265701 | 0.06593697 |
| Bottom heat flux, W/m² | 6.150877 | 6.150717 |
| Calculated retreat, mm | 0.999582815 | 1.002431265 |
| Remaining ice, mm | 0.527773751 | 0.5258794 |
| Remaining frozen soil, mm | 8.98085069 | 7.97549 |
| Open soil liquid fraction | 0.130983591 | 0.06593697 |
| Frost depth entering hour 24, mm | 168.980852 | 167.97549 |

[MLTBTM](https://github.com/wepp-in-the-woods/wepp-forest/blob/91c023ad6ac7fec68bba031b34d6b56067dd1e6f/src/mltbtm.for#L391-L480)
calculates the retreat, sets it to zero below 1 mm and only
updates frozen thickness for partial retreats strictly above 1 mm.
The smaller melt mixes into the old open volume or goes to spill.
[MLTTP](https://github.com/wepp-in-the-woods/wepp-forest/blob/91c023ad6ac7fec68bba031b34d6b56067dd1e6f/src/mlttp.for#L424-L502)
and Rust [Frost::thaw_front](../../../src/continuous/frost.rs#L1012-L1100)
apply the same rule. Feeding either entering state to both routines
reproduces that row's outcome in both models, including liquid.

## Independent check

The [residual thaw regression](https://github.com/wepp-in-the-woods/wepp-forest/blob/91c023ad6ac7fec68bba031b34d6b56067dd1e6f/docs/work-packages/20261211_partial_thaw_residual/package.md)
uses a uniform cell and explicitly retained this small-retreat
rule. Its physical basis is unclear. With ice depth I, frozen
thickness D and energy E per unit area, melt M = E / (335 MJ/m³).
For a partial thaw the remaining ice I − M occupies D × (1 − M/I)
at the original ice fraction. Forest's hour 23 inputs therefore
leave 7.981268 mm of frozen soil. Holding thickness fixed almost
doubles the open soil liquid fraction.

A fully frozen 10 mm cell with 2.5 mm ice under 20 W/m² for an
hour melts 0.214925 mm. Both surface and bottom routines retain
10 mm instead of 9.140299 mm and put the melt into boundary
storage. At 30 W/m² they return the expected 8.710448 mm.
A second 10 mm cell with 1.009 mm ice brackets the cutoff in
default REAL, using the existing Rust boundary test inputs.

| Energy, J/m² | Expected frozen soil, mm | Both implementations, mm |
|---:|---:|---:|
| 33800.5 | 9.000030 | 10.000000 |
| 33801.5 | 9.000000 | 10.000000 |
| 33802.5 | 8.999970 | 8.999970 |

One extra joule just above the boundary moves the front by about
1 mm instead of 0.000030 mm. Ice loss follows the energy budget
and total water closes in all nine probes. The failure is in
geometry and liquid partitioning.

## Runoff impact

Day 27 ends with 285.75 and 285.7469 mm profile water and zero
snow. Day 28 delivers 2.2 mm precipitation. After interception
the cumulative depths at 10,800 s are 2.19648401 and 2.196484 mm.
INFPAR uses the entering liquid and ice before the daily winter
update. The control takes the existing moving-front path in Forest
only at the cell and hour above, with identical entering state and
melt. All subsequent days evolve normally.

| OFE 1, year 19 day 28 | Forest | One-call control | Rust |
|---|---:|---:|---:|
| Layer 2 entering liquid, mm | 5.55976294 | 5.57470927 | 5.535116 |
| Layer 2 entering ice, mm | 3.21308128 | 3.21924663 | 3.2375928 |
| Layer 2 conductivity, m/s | 5.89355564e-10 | 5.81799053e-10 | 5.549878e-10 |
| Effective conductivity, m/s | 6.30023589e-10 | 6.25676455e-10 | 6.098546e-10 |
| Suction, m | 0.119396128 | 0.119373113 | 0.11943491 |
| Excess before recession, mm | 0.719408388 | 0.723003643 | 0.73556966 |
| Runoff, mm | 0.5544671 | 0.5582078 | 0.57301617 |
| Full 30-year runoff, mm | 703.739201591 | 703.742568791 | 703.759179599 |

Across 10,957 rows matched by OFE, year and Julian day, the largest
daily runoff gap falls from 0.01854907 to 0.01480837 mm on the
same day. The original maximum profile water gap is 0.02512 mm
on 19/081 (290.78 vs 290.75488 mm). Daily stock sums are
2615793.8 and 2615787.29865 mm-days. Forest WAT prints runoff
to seven significant digits and stocks to 0.01 mm. Rust prints
round-trip single precision.

## Reproduce

From the Rust root with Cargo, GNU Fortran, make, patch and Python 3,
supply a new scratch path and a Forest clone containing the pinned commit.

```sh
pkg=docs/work-packages/20261213_archive_parity
bash "$pkg/palouse_trace.sh" /scratch/palouse-1596 /path/to/wepp-forest
```

The [script](palouse_trace.sh) builds both pins in scratch, runs
the [bounded probe](palouse.for) with bounds checks and floating
point traps, and passes the actual heat to Rust. It verifies
single-precision equality for thickness, ice, liquid fraction and
held water. The [checks](palouse_check.py) expect the historical
defect. Observer WAT, ELEMENT and Rust daily outputs must match the
clean replay byte for byte. See `probe.log`, `matched.log`, `trace`
and each lane's `1596/forest/log` and `metrics.csv`.

Next, use the same energy fraction for ice and frozen thickness on
both faces. Check melt routing, held water and frozen-zone reserves
against the actual opened volume. Replace the historical Rust cutoff
expectation with the uniform-cell invariant, then replay both full
histories before assessing the remaining gap.
