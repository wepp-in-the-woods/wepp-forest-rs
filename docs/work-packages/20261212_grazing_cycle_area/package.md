# A future grazing cycle changes the current forage withdrawal

**Confirmed Forest defect at `1fb5dfa07dcbf6f73bdf509e87c39664ef6a9183`.** INFILE reads a pasture area for each cropland grazing cycle. TILAGE assigns each value in turn to the same OFE-wide `area(iplane)`. PTGRP consequently uses the last cycle's area when calculating feed demand in the first cycle. Changing a future pasture size changes the earlier withdrawal even with identical entering stocks, animals and weather.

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

The script checks both native runs and their daily output keys before exiting with “Future pasture area changed first-cycle grazing”. Each case retains its staged inputs, daily outputs and production trace. To verify Rust coverage, build with `cargo build --release --locked` and run `target/release/wepp-forest-rs run "$scratch/decks/larger_future_area/runs/p2.run"`.

On repair authorization, verify that PTGRP uses the active cycle's inputs for both intervals and retains the observed entering-to-outgoing mass balance. Check the storage of digestibility in the same TILAGE loop.
