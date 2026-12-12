# Surface thaw counts the starting half-cell twice

## Repair and verification

Forest [merged the MLTTP work package](https://github.com/wepp-in-the-woods/wepp-forest/blob/f01414b235784c0ca94c1d354115c13958904304/docs/work-packages/20261212_surface_thaw/package.md)
at verified remote default `f01414b235784c0ca94c1d354115c13958904304`.
Rust `4a89b429534c80245a8c8db86f720e77ed56a85d` repairs the same
calculation relative to `b4826a53fbedaa270a0b0e999a7baa164247a01d`.
The pinned openWEPP ce22bcd frost helper recomputes a path from depth.
Here the Forest model retains fine-cell conductivities. Both repairs
preserve the minimum for the initial flux and replace it at the first
boundary with cover plus the full cell at its post-thaw conductivity.

The original production probe failed on both parents. At year 1 day 79
hour 10 the corrected ice is 0.14336186 mm in Forest and 0.14336187 mm
in Rust. The Rust test includes a 0.5 mm prior thaw. The zero-thickness
marker test now checks the full 10 mm of soil above the second cell once
the marker melts. The Forest replay measured 28 direct crossings into
cell 2 with excess resistance before repair and zero after.

~~~bash
export PATH=/usr/bin:/bin:$PATH
cargo test --workspace --locked
cargo build --release --locked
d=$(mktemp -d)
python3 docs/work-packages/20261211_agricultural_management/replay.py "$d/ag"
rust=$PWD/target/release/wepp-forest-rs
# In a Forest checkout of the merge linked above
(cd ../wepp-forest && bash docs/work-packages/20261212_surface_thaw/reproduce.sh "$rust")
~~~

All 249 tests and 25 schedules passed. Across 19,349 matched days, 13
Rust schedules changed printed runoff. The largest change was +0.700739 mm
in conventional winter wheat, OFE 1 year 1 day 359 (9.864604 to 10.565343 mm).

The five-year alfalfa runoff sums are now 43.3047175 mm in Forest and
43.31715203 mm in Rust. The largest change within each model was year 5
day 362, from 1.133331 to 0.8692129 mm in Forest and 0.9768516 to
0.7796599 mm in Rust. The largest remaining intermodel difference is
0.111846 mm at OFE 1 year 5 day 348 (10.94587 versus 11.057716 mm).
Trace that event from the repaired history if the investigation resumes.

## Original evidence

Confirmed in Forest `2bb3f454a9f1d2f3e1bc0818253a30adbdabe5ae` and Rust
`ca8bd1a335d83340ad0c5ce79690492c76e26372`. The following values and
probe commands describe those revisions.

## First crossing from a shallow start

The five-year larger-future-pasture alfalfa replay first crosses a cell
from a thaw depth below 1 mm on OFE 1, year 1, day 79, hour 10. The surface
is frozen, with no snow, ponding or reserve. Residue is 5.41908201 mm deep.
Surface temperature is 15.1642628 °C. The top 100 mm layer has ten equal
cells, density 1200 kg/m³ and conductivity multiplier 1.

| Cell | Frozen thickness (mm) | Ice water (mm) | Liquid concentration | Flag |
| --- | ---: | ---: | ---: | ---: |
| 1 | 10 | 0.880677602 | 0.131873339 | 1 |
| 2 | 5.06095961 | 0.673222006 | 0.152819306 | 2 |

MLTTP in src/mlttp.for initializes QOUTDM with residue plus a half-cell
minimum at line 205. After 2164.19629 s the first cell has thawed.
Line 281 adds the full thawed length divided by its new conductivity.
Rust's thaw_fine_top_with_resistance_feedback carries the same initial
term into the next step. Cell 2 has ice at its top, so the path to ice
now consists of residue and exactly 10 mm of thawed soil.

The first cell's liquid concentration becomes 0.000880677602 / 0.01.
The model conductivity law gives (0.5096 + 7.4493 θ − 8.7484 θ²) ×
(0.0014139 × 1200 − 1.0588) = 0.70025904 W/(m K). Series resistance
is 0.00541908201 / 0.05 + 0.010 / 0.70025904 = 0.12266207 m² K/W.
Forest uses 0.125519201, an excess of 0.005 / 1.75 within REAL precision.
The initial minimum has no separate physical length after the crossing.

Surface flux should be 123.62634 W/m². Forest gives 120.812294 W/m².
Subtracting flux × (3600 − 2164.19629) / 335000 from 0.673222006 mm
gives **0.14336183 mm** of ice remaining. Forest gives 0.155422792 mm
and Rust 0.15542279 mm. The probes allow 0.00001 mm rounding error.

## Bounded production calls

Run in Bash from the Rust repository. Forest prints resistance, flux and
cell 2 ice in mm then exits with STOP 2. Rust fails the same ice check.
Both probes isolate the upper two cells with the deeper cells ice-free.

~~~bash
export PATH=/usr/bin:/bin:$PATH
p=$PWD/docs/work-packages/20261212_surface_thaw
d=$(mktemp -d /home/workdir/thaw-XXXXXXXX)
export TMPDIR=$d
a=docs/work-packages/20261212_grazing_cycle_area
b=docs/work-packages/20261212_first_hour_frost_ice
git -C ../wepp-forest archive 2bb3f454a9f1d2f3e1bc0818253a30adbdabe5ae src fpm-src "$a" "$b" | tar -x -C "$d"
(cd "$d" && gfortran -std=legacy -fcheck=all -ffpe-trap=invalid,zero,overflow \
    -finit-local-zero -fno-align-commons -mcmodel=medium -no-pie -I src \
    "$p/thaw.for" src/{mlttp,locate,wepp_observe}.for -o thaw)
"$d/thaw"
mkdir "$d/rs"
git archive ca8bd1a335d83340ad0c5ce79690492c76e26372 | tar -x -C "$d/rs"
cat "$p/thaw.rs" >> "$d/rs/src/continuous/frost.rs"
(cd "$d/rs" && cargo test --release --lib --locked thaw_crossing_day79 -- --nocapture)
~~~

## Continuous replay

Continue in the same shell. Use the donor sidecars, soil 7778, mukey
68497, station 454338 and hourly balance from the linked staging scripts.

~~~bash
for f in "$d/$a/trace.diff" "$d/$b/trace.diff" "$p/trace.diff"; do
    patch -d "$d" -p1 --fuzz=0 < "$f"
done
make -C "$d/src" clean && make -C "$d/src" -j4 wepp_hill
(cd "$d/rs" && cargo build --release --locked)
python3 "$d/$b/replay.py" "$d/src/wepp_hill" "$d/decks" --rust "$d/rs/target/release/wepp-forest-rs"
awk '$1=="MELT" && $7>0 && $8<0.001' "$d/decks/five-year/native.log" | head
~~~

MELT prints year, day, hour, layer, cell, elapsed seconds, entering thaw
depth (m), resistance, flux, temperature, residue depth (m), density,
conductivity multiplier, pond and reserve (m), then liquid concentration,
ice (m), frozen thickness (m) and flag for cells 1–3. There are 35 such
later steps across 29 hours.

Across 1,826 matched OFE/year/day keys, Forest runoff totals 43.7705701 mm
and Rust 43.61845306 mm (seven significant digits and round-trip f32
per daily value respectively). The maximum absolute difference is 0.1564794 mm
on OFE 1 year 5 day 362, with 1.133331 versus 0.9768516 mm. No rain fell.
Both models depleted the prior snow stock (6.39 mm at Forest report precision,
6.3907433 mm in Rust). The following INFPAR inputs already differ.

| Year 5 day 362 | Forest | Rust |
| --- | ---: | ---: |
| Canopy fraction | 0 | 0 |
| Residue cover fraction | 0.338512152 | 0.33866155 |
| Top ice FRZW (mm) | 7.84657151 | 6.467877 |
| Top ST (mm) | 1.31502014 | 1.8781034 |
| Conductivity (m/s) | 4.24428714e−9 | 4.634685e−9 |
| Suction (m) | 0.119556926 | 0.11904007 |

Day 361 top ice already differed (7.19013065 versus 6.374009 mm).
The shared thaw error does not establish the cause of the runoff difference.
