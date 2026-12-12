# Established annual roots exceed RDMAX on initialization

**Closed.** The original failure follows. Forest `058449198dc5358df7c519553053135babc36bc3` initializes a living annual's roots in INIT1 before the first daily water balance. The initial depth estimate is the root-to-shoot ratio times canopy height. INIT1 caps it at the soil depth and omits the crop maximum rooting depth (RDMAX). The resulting depth also determines how the initial root mass is distributed by layer. Rust `dee1f9af80154bf97b3fc3996e166037fc9df59c` uses the same rule in Annual::establish.

## First failure and controls

Start with the archived continuous no-till winter-wheat schedule, one OFE, soil 7778 (mukey 68497), donor climate and hourly water balance. The replay retains the donor UI, TC, PMET and groundwater sidecars. Run each case from January 1 for the full year.

| Case | Initial cover | Crop max (m) | Expected depth (m) | INIT1 depth (m) | Rust day 1 entering depth (m) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Archived inputs | 0.20 | 1.49989 | 0.03019894 | 0.03019894 | 0.030198935 |
| Established-canopy control | 0.80 | 1.49989 | 0.15121719 | 0.15121719 | 0.15121719 |
| Same canopy, shallow-root variant | 0.80 | 0.15 | 0.150000006 | 0.151217192 | 0.15121719 |

The third case changes only RDMAX relative to the second. The trace at the return from INIT1 gives a 0.604868770 m canopy, ratio 0.25 and soil depth 1.80000019 m on both. The independent depth bound is the minimum of the height-derived estimate, RDMAX and soil depth. Forest crosses that bound by 1.217 mm before any growth update. RDMAX is represented as 0.150000006 m in single precision.

Both 80% cover cases enter with 0.0773768276 kg/m² total live roots. INIT1's partition rule places the entire stock in the top 15 cm when the rooted depth ends there. In the shallow variant, INIT1 puts only 0.0464260988 kg/m² in that layer and assigns 0.0309507307 kg/m² (40%) to 15–30 cm. The split is appropriate for the deeper control. Rust's day 1 trace exposes the depth, and Annual::establish selects its shallow fraction from that depth.

## One-year runoff

Each comparison joins 365 daily rows on OFE, simulation year and Julian day. Forest WAT prints Q with seven fractional digits in scientific notation. Rust daily CSV prints decimal f32 values. All quantities below are mm. These paired runs characterize the affected revisions; a patch impact requires comparisons at fixed input between revisions.

| Case | Forest total | Rust total | Largest daily difference, Forest / Rust |
| --- | ---: | ---: | --- |
| Archived | 7.4478210 | 7.4414209 | Year 1/day 25, 0.644676 / 0.6412008 |
| Established canopy | 10.952271 | 10.9498265 | Year 1/day 25, 4.617821 / 4.6153765 |
| Shallow roots | 10.952523 | 10.9500785 | Year 1/day 25, 4.617821 / 4.6153765 |

## Reproduce

From the Rust checkout with a sibling Forest clone containing the indicated revision:

~~~sh
pkg=docs/work-packages/20261212_annual_initial_root_depth
scratch=$(mktemp -d)
git -C ../wepp-forest archive 058449198 src fpm-src | tar -x -C "$scratch"
patch --fuzz=0 -d "$scratch" -p1 < "$pkg/trace.diff"
PATH=/usr/bin:/bin:$PATH make -C "$scratch/src" clean
PATH=/usr/bin:/bin:$PATH make -C "$scratch/src" -j4 wepp_hill
cargo build --release --locked
python3 "$pkg/replay.py" "$scratch/src/wepp_hill" target/release/wepp-forest-rs "$scratch/decks"
~~~

Both controls pass. The shallow case exits with “INIT1 annual rooting depth or layer partition violates the crop limit”. Each case retains its staged inputs, both daily model outputs and the two traces.

## Verified repair

Forest fix `e9108da18` is included in merge `1fb5dfa07dcbf6f73bdf509e87c39664ef6a9183`. Use that revision in place of the parent in the reproduction command above to check the repaired deck.

Forest INIT1 and Rust Annual::establish now apply both the crop and soil depth limits before assigning the initial live roots to layers. In the 80% canopy case, total live root mass stays at 0.0773768276 kg/m². At the 0.15 m crop limit all of it falls in the top 15 cm. The focused regressions also check a 0.12 m soil-limited case and the 0.151217192 m deeper control with a 60%/40% split. The Forest work package of the same name includes the bounded production INIT1 probe, its parent STOP 1, the input archive reference and the full deck replay.

On the shallow deck, the repaired 365-day runoff totals are 10.952129 mm for Forest and 10.9496899 mm for Rust. The largest change relative to each parent is on OFE 1, day 25. Forest changes from 4.617821 to 4.617367 mm and Rust from 4.6153765 to 4.6149235 mm. Both controls preserve every daily runoff value in each model. Across all 25 archived agricultural schedules, the native standard outputs matched the parent byte for byte. Rust passed all 237 workspace tests, the 25-schedule harvest replay and the contour check.
