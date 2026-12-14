# Palouse 223 P2 and the 1 mm thaw cutoff

**[Corrected in both models](#corrected-replay).** Both parents melt ice without moving the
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

## Corrected replay

[Forest work package](https://github.com/wepp-in-the-woods/wepp-forest/blob/28b81edd1541d9d4ab5adf8d42e2f981ede3d951/docs/work-packages/20261213_thaw_retreat/package.md)
at verified remote default `28b81edd1541d9d4ab5adf8d42e2f981ede3d951`
has the production sources from `6958d7bf3b133b2e38e9783665afc0282c170377`.
Rust `b3aecd003c14cd513fb74fdb2223e9b3c346d1c2` applies the same
energy fraction to ice and front retreat. Each face mixes melt,
held water and the exposed share of the layer reserve over the
new open volume, then routes excess according to capacity.
When a displacement rounds away in a closed cell, the melt still
moves to storage. No minimum partial retreat or residual ice
cutoff remains in the thaw update.

The native parent fails 15 of 26 controls. Accepting equality
alone still fails 13. Both corrected routines pass at -O0 and
-O2. On all 26 calls the [matched check](retreat_match.sh) found
identical single-precision frozen depth, ice, open liquid fraction,
held water, reserve, reserve depth and frost flag in Rust and
Forest. The original P2 call now leaves 7.98126776 mm frozen.
Replaying the entire history changes the entering state as well.

| P2, OFE 1 | Forest parent | Rust parent | Forest corrected | Rust corrected |
|---|---:|---:|---:|---:|
| Runoff 5/019, mm | 0 | 0 | 13.92566 | 13.925655 |
| Runoff 19/028, mm | 0.5544671 | 0.57301617 | 0.5448992 | 0.544896 |
| Total runoff, mm | 703.739201591 | 703.759179599 | 785.30549552 | 785.304956152 |

The largest Forest change occurs on 5/019. Both histories supply
19.892028 mm liquid. Entering first-layer FRZW rises from 0.879656
to 1.877597 mm and effective conductivity falls from 1.37937349e-7
to 1.79965853e-9 m/s. The corrected models' largest daily runoff gap
is 0.0007067 mm on 13/026 (1.838866 vs 1.8381593 mm). Maximum
profile water difference is 0.0057 mm on 30/358 (240.06 vs 240.0543
mm). Stock sums are 2585382 and 2585381.47494 mm-days.

### Rust freezing front

The first candidate fixed only thaw. On P2 its maximum daily gap
rose to 0.1584097 mm on 11/363 (3.815797 vs 3.9742067 mm).
[Palouse P3](../../../diagnostics/hillslopes/cloud/pa/palouse-harvest-local-20261202/wepp/runs/p3.run)
made the cause clearer. Archive 1341 covers 2008–2013, one OFE,
hourly 7778 soil, KSFLAG 1, restrictive footer `1 10000.0 0.01`,
management 98.4 and MOSCOW U OF I ID forcing. Retain chan.inp,
chntyp.txt, gwcoeff.txt, pmetpara.txt, tc.txt and wepp_ui.txt.

At entry to 2009/345 hour 20, the surface cell has a 0.081593 mm
opening and the lower front is 28.635848 mm deep in cell 3.
Surface and lower heat fluxes are −10.361381 and 9.974612 W/m².
Forest FRZNG branch 1 advances cell 3 to 8.650364 mm frozen.
Rust took the first open cell, refreezing the surface to 9.932751 mm
and leaving cell 3 at 8.635849 mm. That changed the next branch.
Rust now locates the active front as FROSTN and FRZNG do and proceeds
downward from there. Branch 2 separately uses Forest's strict
surface restart rule above 1 mm. Its basis is undocumented. The
focused test brackets that decision and keeps it separate from melt.

All 382 hourly branch decisions matched over days 335–351 after
replaying the preceding history. The peak daily runoff difference
on 2009/350 fell from 2.9462416 mm (7.60656 vs 4.6603184) to
0.000006 mm (7.60656 vs 7.606566). Over 2,192 dates the corrected
totals are 15.60332 and 15.6033264 mm. The test
`palouse_bottom_freezing_advances_below_the_shallow_surface_opening`
replays that three-cell state with the captured forcing.

### Archive verification

Run from the Rust root with FOREST and WQ set as in the
[build procedure](../20261213_hillslope_support/performance.md#reproduce).
Use the revisions above and WEPP-WQ `f2a99bf7906db066763f27a8f0bbb65ce84750c3`.
Rebuild both native executables used by the archive. The three Cook
fallbacks run the chemistry host with configuration disabled. An
older host left 2.403458 mm runoff difference on 1484. Rebuilding
with the fixed Forest reduced it to 0.000004 mm.

```bash
pkg=docs/work-packages/20261213_archive_parity
cargo fmt --all --check
cargo test --workspace --locked
cargo build --release --locked
bash "$pkg/retreat_match.sh" "$work/matched" "$FOREST"
python3 -B "$pkg/run.py" "$work/archive" "$work/src/wepp_hill" \
    "$work/binary/wepp_hill" target/release/wepp-forest-rs --jobs 24
python3 -B "$pkg/compare.py" "$work/archive"
cmp "$pkg/status.csv" "$work/archive/status.csv"
sha256sum "$work/archive/metrics.csv"
```

All 377 workspace tests passed. Both complete passes reproduced the
expected statuses and the metrics digest
`30ce1058d18d63fc2befdc92230a8382bfd52fdbd30d6d27b4a266ea1aff193c`.
[3,282 updated rows](retreat_impact.csv) cover 365 controls.
The largest water-only daily runoff gap is now 0.029986 mm on 714
in 1996/039 (12.97854 vs 12.948554 mm, totals 567.94629752 and
567.91608261 mm). Profile water gaps grew to 1.00498 mm on 633
and 0.71175 mm on 1605. Coupled chemistry remains open. On 1623,
the 2015/193 runoff gap rose from 4.595955 to 6.078407 mm. Forest
reports 26.06011 mm and Rust 19.981703 mm, with full sums of
442.758288438 and 437.100148469 mm.
