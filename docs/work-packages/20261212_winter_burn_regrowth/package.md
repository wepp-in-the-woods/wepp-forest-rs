# Terminated winter wheat regrows after a spring burn

**Closed.** Forest and Rust now remember that the annual stand has ended until it is planted again.

**Parent evidence.** Forest `5efa0f18848156fe35e9f20af51e2bb255562c54` and Rust `ee8890a0b41e826d5b2f2669cc580d7995e0ce9c` resume annual growth after the burn operation has cleared live shoots, roots and cumulative heat. A terminated annual stand must stay inactive until another planting.

## Input and first affected day

Replay the archived continuous no-till winter wheat rotation from year 1/day 1. The carry-in wheat has a scheduled grain harvest on day 227 and the next sowing on day 274. Change the annual residue-management field to a burn on day 170. Run both full residue consumption and zero consumption. Use a day-170 contact herbicide as a control: this also transfers the live shoots and roots and leaves existing surface residue intact. The zero-consumption burn and herbicide therefore enter and leave the treatment with identical traced stocks. The full burn checks that the defect also occurs when existing surface fuel is consumed. Soil, climate, sidecars, hourly water balance and all other management inputs are common.

On OFE 1/day 170, PTGRA enters with 2.19014978 kg/m² live shoot mass and 0.547537446 kg/m² live root mass. All three treatments end with zero heat, shoots, canopy and live roots. The first divergence in annual development occurs on day 171, when both burned stands accumulate 11.75 °C·days and the herbicide control remains at zero. No intervening planting occurs.

| Native observation, year 1, OFE 1 | Herbicide | Zero-consumption burn | Full-consumption burn |
| --- | ---: | ---: | ---: |
| First new shoot mass, end of day 175 (kg/m²) | 0 | 0.000618157 | 0.000618157 |
| Entering day 195, live shoots (kg/m²) | 0 | 0.052311793 | 0.056914199 |
| Day-227 grain yield (kg/m², output precision 0.001) | No harvest | 0.023 | 0.025 |
| End of day 275, heat after scheduled planting (°C·days) | 9.35000038 | 9.35000038 | 9.35000038 |

PTGRA resets the crop on the burn day. Its subsequent guard tests whether the Julian burn date is greater than the planting date. For this winter crop, day 170 is less than day 274 because the existing crop was planted the previous autumn. The guard permits GROW to run again. Rust's `Annual::step` uses the same ordering. At its before-growth boundary on day 195 Rust reports 0, 0.052985784 and 0.057685267 kg/m² of shoots for the three treatments.

| One-year runoff (mm), 365 matched OFE/year/day keys | Forest total | Rust total |
| --- | ---: | ---: |
| Herbicide | 7.2076635 | 7.2013046 |
| Zero-consumption burn | 5.7166945 | 5.7099114 |
| Full-consumption burn | 5.7460395 | 5.7387841 |

The largest absolute daily cross-model difference in each case is 0.0034157 mm on day 25 (Rust lower), before the event. Forest WAT prints Q in scientific notation with seven fractional digits. Rust CSV uses decimal f32 values.

## Reproduce

From the Rust checkout, with a sibling Forest checkout containing the named revision:

~~~sh
pkg=docs/work-packages/20261212_winter_burn_regrowth
scratch=$(mktemp -d)
git -C ../wepp-forest archive 5efa0f188 src fpm-src | tar -x -C "$scratch"
patch --fuzz=0 -d "$scratch" -p1 < "$pkg/trace.diff"
PATH=/usr/bin:/bin:$PATH make -C "$scratch/src" clean
PATH=/usr/bin:/bin:$PATH make -C "$scratch/src" -j4 wepp_hill
cargo build --release --locked
python3 "$pkg/replay.py" "$scratch/src/wepp_hill" target/release/wepp-forest-rs "$scratch/decks"
~~~

The replay checks native treatment stocks, fall replanting and the control's inactive stand. It exits with “Burned winter wheat resumed development on day 171 before replanting” on the affected revision. Both model logs and daily water outputs are retained.

## Repair and verification

Forest fix `8bc2b1544` landed on the default branch at `88826894e58d5c2390d6bc1cbb6e4ae611dd058a`. Rust was revised from `c783845`. Each implementation reuses its existing stand-termination flag and clears it on planting. The bounded regressions cover a spring burn through the original grain harvest, an autumn burn across January, and growth after the next sowing, including a burn at sowing. [Forest work-package with the bounded parent failure, input archive and paired replay](https://github.com/wepp-in-the-woods/wepp-forest/tree/88826894e58d5c2390d6bc1cbb6e4ae611dd058a/docs/work-packages/20261212_winter_burn_regrowth)

The day-170 burn leaves zero heat, shoots, canopy and live roots. On the repaired deck these values remain zero through day 273. Both models omit the day-227 grain harvest and grow the autumn planting. Full-burn runoff totals are 7.2429405 mm in Forest and 7.2365831 mm in Rust across 365 matched daily keys. The largest daily Rust–Forest difference is −0.0034157 mm on day 25, before the treatment. The zero-consumption burn and herbicide control give identical daily runoff in both models.

All 234 locked workspace tests, 25 agricultural schedules, and harvest and contour checks passed. The nine two-year corn/soybean residue-burn decks retained byte-identical Forest WAT and Rust daily CSV outputs versus the previous repair. Retain the paired winter-wheat replay when changing annual crop termination.
