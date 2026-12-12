# Adding flat soybean residue changes the decay rate of standing corn

**Confirmed Forest defect.** At Forest `80d95df43a5d33c23a655382819515042f451c26`, DECOMP computes the standing stock's daily decay using `oratea(iresd(1,iplane))`. Operation 10 adds material to a new flat cohort and changes IRESD(1) to its plant type. Standing corn then decays with the added material's coefficient. Rust `e56b45e81c27d291c7e90c0ba72d8ed3957e9d35` also selects the newest flat cohort's surface rate in `ResidueCover::decay_stocks`.

## First divergence

Replay the archived two-year corn/soybean fall moldboard rotation from year 1/day 1. Replace its day-305 implement with a flat-residue addition without disturbance (code 10, 0.1 kg/m²). Compare corn and soybean additions; only the added material's plant index changes. Keep the climate, soil, PMET, groundwater, UI/TC, hourly water balance and all preceding management. On OFE 1 the first crop and initial residue are both corn. The two decks reach the end of day 305's standing update with 0.158700317 kg/m² and enter day 306 with that same stock.

| OFE 1, year 1/day 306 | Corn addition | Soybean addition |
| --- | ---: | ---: |
| Standing mass entering DECOMP (kg/m²) | 0.158700317 | 0.158700317 |
| Standing environment index | 0.0613139085 | 0.0613139085 |
| Coefficient applied to standing mass | 0.00650000013 | 0.0130000003 |
| Standing mass immediately after decay (kg/m²) | 0.158637077 | 0.158573881 |
| Standing mass after daily flattening (kg/m²) | 0.157050714 | 0.156988144 |
| Rust standing mass after flattening (kg/m²) | 0.15705071 | 0.15698814 |

The existing standing corn mass must use its own decay coefficient under identical forcing. The independent check is `entering_mass * exp(-environment_index * corn_rate)`. The soybean addition makes Forest lose an extra 0.000063196 kg/m² (0.632 kg/ha) in that first decay step. The two plants have the same daily standing fraction (0.99), so that parameter does not explain this difference. Differences in flat residue cover between the two materials are expected and are excluded from the check.

Daily WAT runoff totals and Rust daily runoff totals are 0 mm for both decks, with a maximum difference of 0 mm across 730 matching OFE/year/day rows. The event stocks and forcing discriminate between the implementations' actual behavior and the physical invariant.

## Reproduce

From the Rust root with a sibling Forest clone:

~~~sh
pkg=docs/work-packages/20261211_standing_residue_source
scratch=$(mktemp -d)
git -C ../wepp-forest archive 80d95df43 src fpm-src | tar -x -C "$scratch"
patch --fuzz=0 -d "$scratch" -p1 < "$pkg/trace.diff"
PATH=/usr/bin:/bin:$PATH make -C "$scratch/src" -j4 wepp_hill
python3 "$pkg/replay.py" "$scratch/src/wepp_hill" "$scratch/decks"
~~~

The generator stages the committed agricultural input archive, checks equality of entering standing stocks and forcing, and exits unsuccessfully on the affected revision when the soybean-addition deck violates the corn decay equation. To inspect Rust's result on the same inputs:

~~~sh
cargo build --release --locked
for case in corn soy; do
    target/release/wepp-forest-rs run "$scratch/decks/$case/runs/p2.run" --trace 1 306 > "$scratch/$case.csv" 2> "$scratch/$case.log"
    rg before_growth "$scratch/$case.log"
done
~~~

**Next action.** On repair authorization, verify standing residue identity through flat additions, daily decay and flattening, and check the destination type of any material laid on the ground.
