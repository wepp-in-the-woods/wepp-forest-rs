# Perennial termination leaves the live rooting depth active

**Closed.** The parent evidence below records the original failure.

**Parent behavior.** In Forest `88826894e58d5c2390d6bc1cbb6e4ae611dd058a`, PTGRP terminates the alfalfa stand on its scheduled stop date and transfers its roots through RESUP. The live root mass is cleared, but RTD, the crop's current rooting depth in metres, still describes the terminated stand. The subsequent management phase inherits that value until planting resets it. Rust `59b1f36f201b118f1139ea8295389b6317a15920` clears the active root depth in its perennial stop branch.

## First reproducible event

Use the archived five-year “alfalfa with cuttings” management without editing its operations. Retain the donor climate, soil, PMET, groundwater, UI/TC and hourly water balance. Replay from year 1/day 1. The alfalfa is established, with live roots despite zero shoots at the end of winter. On OFE 1/year 5/day 105 the management explicitly terminates the perennial. A new stand is scheduled for planting on day 130.

| Forest routine boundary, year 5 | Live root depth (m) | Total live roots (kg/m²) | Live roots in upper 15 cm (kg/m²) |
| --- | ---: | ---: | ---: |
| Day 105, entering PTGRP | 1.80000019 | 0.600019991 | 0.252008379 |
| Day 105, leaving PTGRP | 1.80000019 | 0 | 0 |
| Day 106, entering next phase | 1.80000019 | 0 | 0 |
| Day 129, last day before sowing | 1.80000019 | 0 | 0 |
| Day 130, leaving planting | 0 | 0 | 0 |

After termination there is no living root system to supply a positive crop rooting depth. Dead-root stocks and soil profile depth are separate state variables. Rust traces zero live root depth and zero shoots on day 106 before growth. The failing check uses the Forest stop-day state itself and does not depend on either model's runoff.

Across 1,826 matched OFE/year/day rows, total runoff is 102.1732352 mm in Forest and 102.232064577 mm in Rust. The largest absolute daily difference is on year 5/day 359, at 0.3339695 and 0.3792749 mm respectively. These full-deck comparisons include other implementation differences. The measured defect is the retained root depth; its contribution to water fluxes has not been isolated. Forest WAT prints Q in scientific notation with seven fractional digits and Rust emits decimal f32 values.

## Reproduce

From the Rust checkout with a sibling Forest clone containing the indicated revision:

~~~sh
pkg=docs/work-packages/20261212_perennial_stop_root_depth
scratch=$(mktemp -d)
git -C ../wepp-forest archive 88826894e src fpm-src | tar -x -C "$scratch"
patch --fuzz=0 -d "$scratch" -p1 < "$pkg/trace.diff"
PATH=/usr/bin:/bin:$PATH make -C "$scratch/src" clean
PATH=/usr/bin:/bin:$PATH make -C "$scratch/src" -j4 wepp_hill
cargo build --release --locked
python3 "$pkg/replay.py" "$scratch/src/wepp_hill" target/release/wepp-forest-rs "$scratch/deck"
~~~

The trace brackets PTGRP's daily management update in scratch. The replay saves both models' logs and outputs and exits with “PTGRP retained active root depth after terminating the perennial stand”.

## Repair and validation

Forest fix `0aa9af98b` clears RTD after PTGRP calls RESUP to terminate the stand. The merge on the remote default branch is `6e452014cd92146bc35ef646353462ccaa12cb7f`. The bounded production probe checks cutting, freezing and termination with the same entering live-root stocks as the real stop-day event, and verifies the shallow dead-root transfer. [Forest work-package, archived inputs and reproducer](https://github.com/wepp-in-the-woods/wepp-forest/tree/6e452014cd92146bc35ef646353462ccaa12cb7f/docs/work-packages/20261212_perennial_stop_root_depth)

In the five-year replay, depth falls from 1.80000019 m to zero on year 5/day 105 and stays zero through the next planting on day 130. All eight standard Forest output files, including water balance and yield, were byte-identical to the parent. The maximum and full-period parent-to-repair runoff differences are both 0 mm on this deck. A separate paired replay of all 25 agricultural schedules also produced byte-identical standard Forest outputs for each schedule.

Rust already clears active depth on termination. The updated regressions explicitly check that freezing and cutting preserve the live root system and that active depth remains zero on the following inactive day. Existing checks verify both shallow and deep dead-root transfers. All 234 locked workspace tests, 25 agricultural release replays, harvest checks and contour checks passed.
