# Grazing leaves live shoot mass above total shoot mass

**Repaired in Forest and Rust.** Historical reproduction follows. At Forest `ba1c07ea8d80c3b583f64f1ef2c949c4651b799d`, PTGRP removes forage from total aboveground shoot mass (VDMT) and retains the entering live shoot mass (TLIVE). Live shoots are part of total shoots, so TLIVE must lie in [0, VDMT] immediately after the withdrawal. The Rust perennial grazing branch at `b8408c074013ab68198f9d1c024a12f7c281b721` also subtracts demand from `plant.mass` alone. Its continuous runner uses the separate `live_mass` stock for interception.

## First event

Replay the archived alfalfa case from January 1. On OFE 1, simulation year 1, Julian day 190, both shoot stocks enter PTGRP at 0.483176649 kg/m². Cycle 1 has one 500 kg animal, 10,000 m² pasture and digestibility 0.6. The independent demand is `0.1 × 500^0.75 / (0.6 × 10000)`. The production routine correctly computes 0.00176228548 kg/m². All entering shoots are live, so the entire withdrawal must come from live shoots.

| Day 190, before regrowth | Total retained (kg/m²) | Live retained (kg/m²) |
| --- | ---: | ---: |
| Expected, one animal | 0.481414378 | 0.481414378 |
| Forest, one animal | 0.481414378 | 0.483176649 |
| Forest, zero animals | 0.483176649 | 0.483176649 |

The defect is visible at the assignment before growth or any water-balance update. On day 230 in the larger-future-pasture case, the retained total is 0.666789830 kg/m² and live mass is 0.669433236 kg/m². The previous repair already selects the correct active-cycle demand on both dates.

## Reproduce

From the Rust checkout, with Forest available at `../wepp-forest`, run in Bash. The first trace patch exposes demand to the existing deck generator and checker. The second records both shoot stocks immediately around the debit. The checker verifies cycle inputs and demand. Inspect the two LIVE records in each log to test the additional stock invariant.

~~~bash
export PATH=/usr/bin:/bin:$PATH
rev=ba1c07ea8d80c3b583f64f1ef2c949c4651b799d
pkg=docs/work-packages/20261212_grazing_cycle_area
d=$(mktemp -d)
git -C ../wepp-forest archive "$rev" src fpm-src | tar -x -C "$d"
git -C ../wepp-forest show "$rev:$pkg/trace.diff" | patch -d "$d" -p1 --fuzz=0
patch -d "$d" -p1 --fuzz=0 < docs/work-packages/20261212_grazing_live_mass/live.diff
make -C "$d/src" clean && make -C "$d/src" -j4 wepp_hill
python3 "$pkg/replay.py" "$d/src/wepp_hill" "$d/decks"
for case in larger_future_area no_first_herd; do
    rg -m2 'LIVE_IN|LIVE_OUT' "$d/decks/$case/native.log"
done
~~~

## Five-year runoff investigation

On the full larger-pasture deck, OFE 1, year 5, day 362, Forest and Rust already have different hydraulic inputs before routing. Native INFPAR returns conductivity 4.35617364e-9 m/s and suction 0.119498506 m. Rust reports 6.1761756e-9 m/s and 0.11905403 m. Runoff is 1.087203 and 0.40653986 mm, respectively. The five-year totals are 43.6451294 and 43.03718579 mm over 1,826 matched records. Attribution of this winter event remains open. The day-190 mass violation is independently reproducible in the first year.

## Repair verification

Forest merge `91054b8669bd0269438057d9cc334c27a51d14a4` and the Rust companion both debit live shoots when the active cycle takes forage. Each stock is bounded at zero. This follows the existing live-first cutting convention. The day-190 case now retains 0.481414378 kg/m² in each stock in both models. The zero-herd control retains 0.483176649 kg/m² in each. Focused tests also exercise a mixed live/nonlive stock, limited live material, demand exceeding total forage, and the threshold for grazing.

Build Rust with `cargo build --release --locked`. From the repaired Forest checkout, the [Forest work package](https://github.com/wepp-in-the-woods/wepp-forest/blob/91054b8669bd0269438057d9cc334c27a51d14a4/docs/work-packages/20261212_grazing_live_mass/package.md) supplies the bounded PTGRP probe, instrumented deck checker, and parent/repair reproduction commands. Pass the absolute path to the Rust release binary with `--rust` to run both models on all five decks.

On the larger-future-pasture deck, the repaired one-year runoff totals are 10.7265455 mm in Forest and 10.72653564 mm in Rust. Across 1,826 matched rows over five years they are 43.6473541 and 43.03941566 mm. The separate year-5/day-362 winter discrepancy remains open (1.087196 versus 0.40652692 mm).
