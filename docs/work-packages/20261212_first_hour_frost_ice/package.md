# The first active frost hour discards ice carried across a day boundary

**Confirmed Forest defect at `25c2381ce045a3157334365e0e1a7fb4aa387f65`.** When an initialized profile has a shallow front, FROSTN_HOUR resets the fine mesh. On the first active hour of the day it fills the cells from the new coarse **liquid** stock, SOILW, and clears their ice. Residual ice from the preceding day is separately accounted for in the fine mesh. Clearing it must preserve its water equivalent.

## Repair and verification

Forest merge `4404f505a253048be3c305e41ea57f2a74ba3ccc` includes the bounded probe, failing parent result, five-year deck checker and fix. Rust parent `fc112dbe47ea6d20cfda0833de276b79baee23e2` reproduces the same loss in `Frost::reset_unfrozen_cells`. Both repairs sum the layer’s fine-cell ice and daily liquid before writing the uniform concentration. Rust initializes new fine cells with zero ice.

Run `cargo test --workspace --locked` for the focused conservation regression and the surrounding suite (243 passed). The focused regression covers the observed ice in the top cell, the same stock split across two cells, and zero ice. The repaired Forest probe retains 20.16254545 mm against 20.16254527 mm entering. After `cargo build --release --locked`, run the Forest work package’s corrected replay with `--rust "$PWD/target/release/wepp-forest-rs"` from this checkout, supplying absolute paths for the traced Forest executable and fresh destination.

The five-year runoff totals are 43.6642694 mm in Forest and 43.61845306 mm in Rust. The largest of the 1,826 matched daily differences is 0.1095894 mm at OFE 1, year 5, day 362 (1.086441 and 0.9768516 mm). The first-hour water-loss defect is closed. The day-362 runoff difference remains open. The following sections preserve the original investigation at its recorded revisions.

## First observed input and result

Run the larger-future-pasture agricultural alfalfa deck from January 1, year 1, using the original climate station 454338, soil format 7778 (mukey 68497), hourly balance and donor sidecars. On OFE 1, year 5, day 5, hour 3, the first active frost call sees an initialized mesh, bulk frost depth zero, and a surface ice stock below the 0.01 mm reset threshold. The preceding day’s corrected daily exchange published this same ice stock. Top-layer thickness is 100 mm, frozen thickness is 0.05015451 mm, and dry-point concentration is 0.096. The layer reserve and both boundary stores are zero.

| Top-layer water (mm) | Entering | After reset |
| --- | ---: | ---: |
| Liquid | 20.16087994 | 20.16087950 |
| Ice water equivalent | 0.00166533 | 0 |
| Total | 20.16254527 | 20.16087950 |

The coarse ice independently reconstructs as FRZW plus dry-point concentration times frozen thickness, or −0.00314951 + 0.096 × 0.05015451 = 0.00166532 mm. WATBAL_HOURLY computes SOILW from available liquid and dry-point liquid in unfrozen soil. Incoming liquid plus independently recorded ice is therefore the reference for the newly thawed mesh. The missing 0.00166577 mm exceeds the rounding difference of 0.00000044 mm in the zero-ice control.

## Bounded production-routine reproduction

Run in Bash from the Rust checkout with a sibling Forest repository. Both calls run production FROSTN_HOUR and stop at the first LOCATE, before heat transfer or redistribution. The patch adapts the existing bounded Forest driver to the recorded first-hour inputs.

~~~bash
export PATH=/usr/bin:/bin:$PATH
rev=25c2381ce045a3157334365e0e1a7fb4aa387f65
pkg=$PWD/docs/work-packages/20261212_first_hour_frost_ice
d=$(mktemp -d)
git -C ../wepp-forest archive "$rev" src fpm-src | tar -x -C "$d"
git -C ../wepp-forest show "$rev:docs/work-packages/20261212_shallow_frost_reset/probe.for" > "$d/probe.for"
patch -d "$d" -p1 --fuzz=0 < "$pkg/probe.diff"
(cd "$d" && gfortran -cpp -fcheck=all -finit-local-zero -fno-align-commons \
    -mcmodel=medium -no-pie -I src src/frostn.for probe.for -o probe)
"$d/probe" dry
"$d/probe" ice
~~~

The zero-ice control passes. With residual ice the production routine retains exactly the same liquid stock and exits with STOP 2.

## Deck reproduction and remaining runoff difference

Using the scratch archive above, build the deck generator’s grazing trace and the read-only first-hour trace. Retain the first four years so day 5 has the correct entering history.

~~~bash
ag=docs/work-packages/20261212_grazing_cycle_area
git -C ../wepp-forest show "$rev:$ag/trace.diff" | patch -d "$d" -p1 --fuzz=0
patch -d "$d" -p1 --fuzz=0 < "$pkg/trace.diff"
make -C "$d/src" clean && make -C "$d/src" -j4 wepp_hill
python3 "$ag/replay.py" "$d/src/wepp_hill" "$d/decks"
mkdir -p "$d/five/output"
cp -a "$d/decks/larger_future_area/runs" "$d/five/"
sed -i 'N;$!P;$!D;s/^1\n0$/5\n0/' "$d/five/runs/p2.run"
(cd "$d/five/runs" && "$d/src/wepp_hill" < p2.run > ../native.log)
rg 'CARRY_IN|CARRY_OUT' "$d/five/native.log"
~~~

The trace reports metres. CARRY_IN gives year, day, hour, OFE, layer, liquid, fine ice, reserve, FRZW, frozen thickness, dry point, layer thickness, bulk frost depth and the two boundary stores. CARRY_OUT gives the same key followed by retained fine liquid, ice and reserve.

The largest runoff difference over 1,826 matched days remains year 5/day 362 (Forest 1.086465 mm, Rust 0.9712831 mm). Five-year totals are 43.6643014 and 43.61267945 mm. At that event native INFPAR returns conductivity 4.33944303e-9 m/s and suction 0.119741693 m; Rust reports 4.64785e-9 m/s and 0.119052365 m. The contribution of the much earlier ice loss to this difference is undetermined. Rust at `87708756161193ccbf084c618e3d410aa083d281` also fills the mesh from coarse liquid in the first-call branch of `reset_unfrozen_cells`. An identical-input Rust check is pending.
