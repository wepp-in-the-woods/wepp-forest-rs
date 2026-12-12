# A prior silage date suppresses the next planting of winter wheat

**Closed.** At Forest `1436c0cf68ebff883d257906ea3f68cba03235e9`, PTGRA treats every Julian day greater than the annual silage date as post-harvest. In a winter crop, the next planting occurs later in the same calendar year. PTGRA acknowledges the planting, then bypasses GROW until January. Rust `87ce2ed26a815146d5ece1157824d4e36e68c43a` implements the same guard in `Annual::step`.

## First divergence on the parent

Replay the archived one-year continuous no-till winter wheat deck from year 1/day 1. Split its two crop phases into separately addressable yearly scenarios. Both runs cut the carry-in wheat on day 227 (2.227 kg/m² in Forest's yield file), perform the same fall operations and plant wheat on day 274. In the new planting's scenario alone, request silage on day 227 of its crop cycle or leave the ordinary grain harvest at day 227. Both choices describe a future harvest. They must give identical autumn growth before that event.

The trace observes PTGRA on OFE 1, year 1, after its daily update. At planting both runs have zero cumulative heat, shoots and canopy cover. The first divergence is one day later. The control first develops shoot mass on day 285.

| Day | Silage heat (°C·day) | Control heat (°C·day) | Silage shoots (kg/m²) | Control shoots (kg/m²) |
| ---: | ---: | ---: | ---: | ---: |
| 274 | 0 | 0 | 0 | 0 |
| 275 | 0 | 9.35000038 | 0 | 0 |
| 285 | 0 | 60.0999985 | 0 | 0.00009365517 |
| 365 | 0 | 270.600037 | 0 | 0.00672750734 |

On day 365 control canopy cover is 0.0343623161, versus zero with silage scheduled. Across all 365 matching OFE/year/day keys the silage and grain-control runoff totals are 8.3035405 and 7.8788825 mm in Forest (printed WAT Q), and 8.2971833 and 7.8725260 mm in Rust (daily CSV). The largest paired daily difference in each model occurs on day 349: Forest 6.036073 versus 5.611415 mm, Rust 6.0360727 versus 5.6114154 mm. Both Rust first harvests export 2.2266529 kg/m² on day 227.

## Reproduce

From the Rust root, with a sibling Forest clone, run the following. The generator uses the committed agricultural management archive and retains the donor climate, soil, sidecars and hourly water balance. The trace only observes native state. The replay exits unsuccessfully on the affected revision when it detects unequal autumn growth.

~~~sh
pkg=docs/work-packages/20261211_winter_silage_replant
scratch=$(mktemp -d)
git -C ../wepp-forest archive 1436c0cf6 src fpm-src | tar -x -C "$scratch"
patch -d "$scratch" -p1 < "$pkg/trace.diff"
PATH=/usr/bin:/bin:$PATH make -C "$scratch/src" -j4 wepp_hill
python3 "$pkg/replay.py" "$scratch/src/wepp_hill" "$scratch/decks"
~~~

For the Rust comparison, build with `cargo build --release --locked` and run `target/release/wepp-forest-rs run "$scratch/decks/silage/runs/p2.run"`. Repeat with `control` in place of `silage`.

## Repair and validation

Forest commit `52888eb6c` landed on the remote default branch at `504fe806c005d13ba4f313b9bacb78f75885e08f`. The production routine marks the current annual stand as terminated on its silage date and clears termination at planting. The Rust repair uses the same event order. Its focused test covers autumn replanting, suppression through the former grain date, and an autumn cut followed by January. [Forest probe, archived deck and replay](https://github.com/wepp-in-the-woods/wepp-forest/blob/504fe806c005d13ba4f313b9bacb78f75885e08f/docs/work-packages/20261211_winter_silage_replant/package.md)

On repaired Forest both schedules accumulate 9.35000038 °C·days on day 275 and finish the year at 0.00672750734 kg/m² shoot mass and 0.0343623161 canopy cover. The complete 365-day WAT outputs match between the pair. The largest parent-to-repair daily runoff change is on OFE 1, year 1/day 349, from 6.036073 to 5.611415 mm.

The release Rust executable produces identical daily CSVs and harvest records for the two schedules. Each reports 2.2266529 kg/m² of silage on OFE 1, year 1/day 227. Full-year runoff is 7.8725260 mm in Rust and 7.8788825 mm in Forest. The largest cross-model difference is 0.0034157 mm on day 25 (0.6835518 mm in Rust, 0.6869675 mm in Forest), before the first cut. Both two-year soybean controls retain their dated harvests and cutter-specific export masses. All 25 existing agricultural decks and the contour checks passed.

To verify, repeat the reproduction above using Forest `504fe806c` in a fresh scratch directory, then run:

~~~sh
cargo test --workspace --locked
cargo build --release --locked
for case in silage control; do
    deck="$scratch/decks/$case/runs/p2.run"
    target/release/wepp-forest-rs run "$deck" > "$scratch/$case.csv"
    target/release/wepp-forest-rs run "$deck" --output harvest > "$scratch/$case-harvest.csv"
done
cmp "$scratch/silage.csv" "$scratch/control.csv"
cmp "$scratch/silage-harvest.csv" "$scratch/control-harvest.csv"
~~~

**Maintenance.** Retain both the winter replant and summer post-cut regressions when revising annual crop termination.
