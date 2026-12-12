# Perennial growth can exceed the crop's maximum rooting depth

**Closed.** The original failure is recorded below. In Forest `6e452014cd92146bc35ef646353462ccaa12cb7f`, GROW adds root length as a perennial gains root mass. It limits the resulting depth to the soil profile but omits the crop's RDMAX limit on this branch. The model also enforces a heat-based minimum depth during establishment, so accumulated depth can reach RDMAX before root mass reaches its own maximum. Rust `a850cbe41a564c84de8fa0f78e9d843d0b3c61dd` uses the same update in `Perennial::step`.

## Input and first affected update

Start the archived seven-year conventional corn/soybean/wheat/alfalfa rotation at year 1/day 1. The control uses the archived management unchanged. The second deck changes only the alfalfa maximum rooting depth from 2.40008 to 0.60 m. Both retain the 1.80000019 m soil profile, climate, PMET, groundwater, UI/TC and hourly water balance. The crop specifies a 0.60002 kg/m² maximum root mass and a 0.33 root-to-shoot ratio. Prior cuts and regrowth are replayed in sequence.

| GROW on OFE 1, crop 5, year 7/day 288 | Entering | Outgoing |
| --- | ---: | ---: |
| Active rooting depth (m) | 0.599661171 | 0.600472510 |
| Total root mass (kg/m²) | 0.539068639 | 0.539879978 |
| Crop maximum root depth (m) | 0.600000024 | 0.600000024 |

Shoot mass increases by 0.00245859474 kg/m². Multiplying by the 0.330000013 root-to-shoot ratio explains the root mass increment. The depth increment is the fraction of maximum root mass gained times RDMAX, about 0.0008113 m. The entering depth is legal. The outgoing depth must be at most the smaller of RDMAX and the soil depth, 0.600000024 m on this deck. The update first exceeds that bound by 0.47 mm; it reaches 0.607084751 m on day 311, about 7.08 mm over. The trace records 12 violating growth updates. At 0.60 m the production RTPART routine also switches its increment distribution between soil layers. Rust reports 0.6005006 m as day 312 begins. The unmodified control stays within its soil-limited depth.

## Runoff and reproduction

| Seven-year deck | Forest total (mm) | Rust total (mm) | Largest daily gap, OFE 1 (Forest / Rust, mm) |
| --- | ---: | ---: | --- |
| Archived control | 154.54700651 | 156.84047625 | Year 3/day 318: 0 / 3.4538422 |
| Alfalfa RDMAX = 0.60 m | 197.1123887 | 221.728493025 | Year 7/day 354: 0 / 7.2679605 |

Each pair contains 2,556 matching OFE/year/day rows. Forest WAT reports Q with seven fractional digits in scientific notation. Rust daily CSV emits decimal f32 values. Changing a rooting-depth parameter can itself change runoff. These full-period differences do not isolate the effect of the missing depth limit.

From the Rust root with a sibling Forest clone containing the indicated revision:

~~~sh
pkg=docs/work-packages/20261212_perennial_root_depth_limit
scratch=$(mktemp -d)
git -C ../wepp-forest archive 6e452014c src fpm-src | tar -x -C "$scratch"
patch --fuzz=0 -d "$scratch" -p1 < "$pkg/trace.diff"
PATH=/usr/bin:/bin:$PATH make -C "$scratch/src" clean
PATH=/usr/bin:/bin:$PATH make -C "$scratch/src" -j4 wepp_hill
cargo build --release --locked
python3 "$pkg/replay.py" "$scratch/src/wepp_hill" target/release/wepp-forest-rs "$scratch/decks"
~~~

The scratch trace brackets the root update. The generator preserves both staged decks, model logs and daily output and exits with “GROW exceeded the alfalfa rooting-depth limit” on the affected revision.

## Repair and verification

Forest fix `e3969761f`, merge `896d084521059f09261523f895a82ea7ef937942`, bounds the incremental perennial root front to RDMAX before layer partitioning in GROW and the corresponding GROW_RAP grass branch. The Forest work package of the same name contains the standalone rotation, bounded routine probe and parent-failure commands. Rust applies both crop and soil limits before assigning the shallow root fraction in `Perennial::step`.

The focused Rust regression starts with the same root stocks and shoot gain as the Forest probe. Crop-limited and soil-limited cases both finish at 0.60 m with 0.539879978 kg/m² total roots and 0.250365108 kg/m² in the top 15 cm. The deeper control reaches 0.600742936 m and takes the 42% shallow fraction. Run `cargo test --workspace --locked` and rebuild with `cargo build --release --locked`. Use the reproduction above with Forest revision `896d08452` to check the repaired models.

The seven-year rotation reaches exactly the configured single-precision limit on the first affected Forest update, year 7/day 288. The repaired Rust trace enters day 312 at 0.60 m. On the shallow deck the repaired Forest and Rust runoff totals are 198.1315054 and 221.772535535 mm. The largest daily difference between them is 7.2832217 mm (year 7/day 354, Forest 0). The largest parent-to-repair changes are +0.627201 mm in Forest (year 7/day 350) and +0.0152612 mm in Rust (year 7/day 354). Control daily runoff matched each model's parent throughout. All 25 agricultural schedules, dated harvests and the contour checks passed in Rust; the paired native runs produced byte-identical standard output for each schedule.
