# A future grazing cycle changes the current forage withdrawal

**Repaired in Forest and implemented in Rust.** The defect was first confirmed at `1fb5dfa07dcbf6f73bdf509e87c39664ef6a9183`. INFILE reads a pasture area for each cropland grazing cycle. TILAGE assigns each value in turn to the same OFE-wide `area(iplane)`. PTGRP consequently uses the last cycle's area when calculating feed demand in the first cycle. Changing a future pasture size changes the earlier withdrawal even with identical entering stocks, animals and weather.

## Input and first failure

The generator uses the archived alfalfa-with-cuttings management, donor climate, version 7778 soil (mukey 68497), slope and sidecars from the agricultural work package. The donor uses hourly water balance. Replay January 1 through the end of year 1. Replace year 1's cuts with two grazing intervals, days 190–191 and 230–231 (end exclusive). Both use one animal, body weight 500 kg and digestibility 0.6. The control assigns 10,000 m² to both cycles. The variant doubles only the day 230 pasture area. The two generated managements therefore differ by one field; cycle 1 specifies 10,000 m² in both.

| PTGRP on OFE 1, year 1/day 190, cycle 1 | Equal areas | Larger future pasture |
| --- | ---: | ---: |
| Entering shoot mass (kg/m²) | 0.483176649 | 0.483176649 |
| Pasture area used (m²) | 10,000 | 20,000 |
| Forage withdrawn (kg/m²) | 0.00176228548 | 0.00088114274 |
| Retained shoot mass before growth (kg/m²) | 0.481414378 | 0.482295513 |

The independent first-cycle calculation for both decks is `0.1 × 500^0.75 × 1 / (0.6 × 10000)` kg/m². PTGRP's before/after records confirm that half the required mass is withdrawn in the variant. The full-year runoff totals are 10.7275595 and 10.7254835 mm over 365 matching OFE/year/day rows. The largest daily difference is 0.002076 mm on day 349 (4.977350 versus 4.975274 mm at WAT precision). The totals include the intended later stocking-density change. The earlier same-input event establishes the defect.

Rust at `11486e03dad4ddf4231a961979650b48bf872510` parses the per-cycle fields but its continuous hillslope runner rejects this management with “unsupported crop growth or management schedule”. There is no comparable Rust grazing output at this revision.

## Reproduce

From the Rust root with a sibling Forest checkout containing the indicated commit:

~~~sh
pkg=docs/work-packages/20261212_grazing_cycle_area
scratch=$(mktemp -d)
git -C ../wepp-forest archive 1fb5dfa07 src fpm-src | tar -x -C "$scratch"
patch --fuzz=0 -d "$scratch" -p1 < "$pkg/trace.diff"
PATH=/usr/bin:/bin:$PATH make -C "$scratch/src" clean
PATH=/usr/bin:/bin:$PATH make -C "$scratch/src" -j4 wepp_hill
python3 "$pkg/replay.py" "$scratch/src/wepp_hill" "$scratch/decks"
~~~

The checker runs five decks. Against this parent it exits with “larger_future_area: wrong grazing cycle inputs on day 190”. Each case retains its staged inputs, daily outputs and production trace.

## Repair and replay

Forest merge `ba1c07ea8d80c3b583f64f1ef2c949c4651b799d` stores area and digestibility alongside each cycle’s herd and body weight. Rust now executes cropland perennial grazing, advances the cycle at its exclusive end, applies the minimum standing-mass threshold and debits available shoot mass before growth. The Rust parent was `26e90b1677a61b7e2cd4b2fa7f292ffffc23fd75`.

To replay the repair, repeat the commands above using that Forest merge, a fresh scratch directory, and the repair’s trace patch exported with `git -C ../wepp-forest show "ba1c07ea8:$pkg/trace.diff"`. Build with `cargo build --release --locked` and append `--rust "$PWD/target/release/wepp-forest-rs"` to the Python command. The checker compares both withdrawals against independent demand and uses zero-herd controls on each date to measure the Rust mass debits.

Both future-input variants now withdraw 0.00176228548 kg/m² on day 190. On day 230 the larger pasture withdraws 0.00088114274 and the changed digestibility withdraws 0.00132171402 kg/m². All five one-year decks match on 365 daily keys. The largest daily runoff difference between implementations is 0.000008 mm, on day 22. On the complete five-year larger-pasture deck the largest remaining difference is in year 5, day 362, during the replant/cutting year. Forest produces 1.087203 mm and Rust 0.40653986 mm. Investigate that event separately. The Forest package records parent failures, corrected values, full-period totals and the bounded routine reproducer. [Forest grazing work package](https://github.com/wepp-in-the-woods/wepp-forest/blob/ba1c07ea8d80c3b583f64f1ef2c949c4651b799d/docs/work-packages/20261212_grazing_cycle_area/package.md)
