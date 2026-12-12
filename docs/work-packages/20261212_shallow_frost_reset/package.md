# Shallow frost reset changes stored profile water

**Repaired in Forest and Rust.** Historical failure at `91054b8669bd0269438057d9cc334c27a51d14a4`.** During the hourly WINTER loop, FROSTN takes its no-frost initialization branch when frost depth falls below 1 mm and the first fine cell holds less than 0.01 mm ice. On an already initialized mesh it clears fine-cell ice and frozen thickness, then fills each fine cell using the coarse layer’s SOILW divided by layer thickness. During an intraday reset that coarse value can differ from the water currently in the fine cells. A change of representation must preserve stored water across this block. There is no precipitation, drainage, thermal update or call to another routine between the two measurements.

## First observed event

Replay the larger-future-pasture alfalfa deck from January 1. It uses climate station 454338, version 7778 soil (mukey 68497), the donor sidecars and hourly balance. The first reset with measurable surface ice after hour 1 occurs on OFE 1, simulation year 1, Julian day 356, hour 3. Entering frost depth is 0.08413312 mm and the first fine cell contains 0.00267928 mm ice. Top-layer coarse SOILW is 25.4510976 mm.

| Stored water (mm) | Entering reset | Leaving reset | Change |
| --- | ---: | ---: | ---: |
| Top layer, fine liquid plus ice | 25.55277482 | 25.45109727 | −0.10167755 |
| Whole profile, including reserves | 237.63103209 | 237.55175457 | −0.07927752 |

The trace sums in double precision using the model’s single-precision state. For each fine cell it sums ice water equivalent and liquid concentration times unfrozen thickness. The profile total also includes every NWFRZZ layer reserve and both boundary stores WATPDG and WATBTM. The different changes in the two rows reflect offsetting changes in deeper layers. The profile loses water even after accounting for those offsets.

## Reproduce

From the Rust checkout, with Forest available at `../wepp-forest`, run in Bash. The grazing trace is required by the existing deck generator/checker. The frost trace adds read-only measurements on either side of the production reset. Native trace values are in metres.

~~~bash
export PATH=/usr/bin:/bin:$PATH
d=$(mktemp -d)
rev=91054b8669bd0269438057d9cc334c27a51d14a4
ag=docs/work-packages/20261212_grazing_cycle_area
pkg=docs/work-packages/20261212_shallow_frost_reset
git -C ../wepp-forest archive "$rev" src fpm-src | tar -x -C "$d"
git -C ../wepp-forest show "$rev:$ag/trace.diff" | patch --fuzz=0 -p1 -d "$d"
patch --fuzz=0 -p1 -d "$d" < "$pkg/trace.diff"
make -C "$d/src" clean && make -C "$d/src" -j4 wepp_hill
python3 "$ag/replay.py" "$d/src/wepp_hill" "$d/decks"
rg 'RESET_IN|RESET_OUT' "$d/decks/larger_future_area/native.log"
~~~

## Repair and verification

Forest merge `151095a40924a63493816d6b563c5cf98e4fe25e` and the Rust continuous hillslope runner both import the daily coarse soil water on the first active frost call. Subsequent shallow resets compute the thawed concentration from the layer’s current fine-cell liquid and residual ice. The fine mesh retains 25.552775 mm on the ten-cell input recorded above. A first-call control at the same hour imports 25.451098 mm. The five-year traced Forest run preserves the full profile within 0.000003 mm at all seven observed intraday resets with measurable surface ice.

Rust parent `f789ce4` used the coarse stock for the intraday case. Run `cargo test --workspace --locked` for the identical-input regression in `shallow_reset_preserves_intraday_water_and_imports_the_next_days_stock`. To repeat the deck comparison, build Rust with `cargo build --release --locked`, then run the corrected Forest package’s replay command with `--rust /absolute/path/to/target/release/wepp-forest-rs`. The package includes the parent failure, independent conserved-stock calculation and both routine and full-history reproduction commands. [Forest work package](https://github.com/wepp-in-the-woods/wepp-forest/blob/151095a40924a63493816d6b563c5cf98e4fe25e/docs/work-packages/20261212_shallow_frost_reset/package.md)

On the larger-future-pasture deck the full five-year runoff totals changed from 43.6473541 to 43.6200579 mm in Forest and from 43.03941566 to 43.61267945 mm in Rust. All 1,826 daily keys matched. The largest runoff difference remains on year 5, day 362. Forest produces 1.123749 mm and Rust produces 0.9712831 mm, a gap of 0.1524659 mm (previously 0.68066908 mm). The remaining difference is open.
