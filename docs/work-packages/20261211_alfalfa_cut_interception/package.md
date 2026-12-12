# Alfalfa cutting and live mass used for interception

**Completed.** The [Forest work package](https://github.com/wepp-in-the-woods/wepp-forest/blob/1ba274c283e06c269f77e8e11e4a73c3394f9751/docs/work-packages/20261211_alfalfa_cut_interception/package.md) landed in patch `deaee5820` and merge `1ba274c28`, verified on remote default branch `wepp_260430_negmeltfix_comparator`.

**Parent reproduction.** Forest `8dc51eb259896e9bbfd9ee80299142eb7d04a859`, Rust `95e97bd26a348218e6467fc64a7cac734c8e4d38`. On OFE 1 of `alfalfa with cuttings.man`, the first cut occurs in calendar/simulation year 1, Julian day 152. PTGRP exports shoots and updates structural mass (VDMT), but leaves the exported mass in TLIVE. IDAT uses TLIVE for cropland canopy interception. The invariant is that live shoots removed from the field cease contributing to canopy rainfall storage.

## First failing transition

Both entering stocks are 0.0601725802 kg/m². The canopy is 0.599616826 m high with cutter height 0.149990007 m, maximum height 0.800109982 m and height coefficient 23. PTGRP's inverse height equation leaves 0.00902575068 kg/m² of shoots. The exported 0.0511468276 kg/m² closes the shoot balance. With equal entering live and structural mass and no growth in the cutting call, subtracting the export gives the same retained live mass. Forest instead returns TLIVE = 0.0601725802 kg/m². Rust's production cutting routine closes both balances on the same operands. Each receives one cut, with crop type 2, cutter below the canopy and export enabled.

## First wet event after cutting

A day-one replay of all five years reached IDAT on year 1/day 162 with 2.30 mm rain and zero melt. Both models had canopy fraction 0.4975695. Forest's live mass was 0.100310974 kg/m², Rust's 0.04916414 kg/m². Their difference equals the day-152 export to the precision of the trace. With identical cover, the model's canopy capacity was **0.29425384 mm in Forest and 0.14889016 mm in Rust**. These are the plant requests before allocation between canopy and residue. The trace sampled Forest immediately after the PLAINT assignment and Rust immediately after the call to `event::interception`.

Across all 1,826 matched OFE/year/day rows, full-period runoff was 96.03256624 mm in Forest and 102.232062607 mm in Rust. The largest absolute daily difference was on year 4/day 4, at 3.438431 and 5.147889 mm respectively. WAT prints runoff in mm with seven fractional digits in scientific notation. The 13 forage cuts yielded 2.468 kg/m² in Forest (sum of yields printed to 0.001 kg/m²) and 2.4334065 kg/m² in Rust. These whole-run differences include all model differences. The parent-to-corrected comparison below isolates the cut debit’s full-period effect.

## Reproduce

Run in the Rust checkout with a sibling Forest clone and gfortran. The bounded driver calls the unmodified production PTGRP. Stubs stop if it takes an unrelated growth or management branch. STOP 1 checks exported yield, STOP 2 checks structural mass closure and STOP 3 checks live mass closure. Only the third assertion fails on the pinned Forest revision.

~~~sh
scratch=$(mktemp -d)
probe="$PWD/docs/work-packages/20261211_alfalfa_cut_interception/cut.for"
git -C ../wepp-forest archive 8dc51eb25 src fpm-src | tar -x -C "$scratch"
(cd "$scratch" && /usr/bin/gfortran -cpp -fcheck=all -fno-align-commons -finit-local-zero -mcmodel=medium -no-pie -Isrc src/rap_state.f90 src/ptgrp.for "$probe" -o cut && ./cut)
cargo test --workspace --locked alfalfa_first_cut
~~~

For the complete deck, stage the archived inputs without modifications. The 7778 soil, groundwater and Penman–Monteith inputs, empty UI and TC sidecars, and hourly water-balance mode match the existing agricultural corpus.

~~~sh
cargo build --release --locked
python3 docs/work-packages/20261211_agricultural_management/replay.py "$scratch/decks" --check-harvest
make -C "$scratch/src" -j4 wepp_hill
runs="$scratch/decks/alfalfa with cuttings/runs"
(cd "$runs" && "$scratch/src/wepp_hill" < p2.run)
target/release/wepp-forest-rs run "$runs/p2.run" --trace 1 162 > "$scratch/rust.csv"
~~~

## Repair and Rust verification

The corrected native routine debits the export from entering TLIVE, bounded at zero. The first cut leaves 0.00902575254 kg/m² in TLIVE and 0.00902575068 kg/m² in VDMT. On the first wet day (1/162), the corrected native canopy request is 0.148890162 mm, matching Rust at output precision. Both use live mass 0.04916414 kg/m² and canopy fraction 0.4975695. Forest's daily WAT rows are byte-identical to its parent through day 161.

| Alfalfa rotation, OFE 1 | Parent Forest | Corrected Forest | Rust |
| --- | ---: | ---: | ---: |
| Runoff on year 4/day 4 (mm) | 3.438431 | 5.147898 | 5.147889 |
| Full-period runoff (mm) | 96.03256624 | 102.17324250 | 102.23206261 |
| Year 4/day 244 cut (kg/m²) | 0.104 | 0.087 | 0.087450616 |
| Sum of 13 reported cuts (kg/m²) | 2.468 | 2.432 | 2.4334065 |

Year 4/day 4 has the largest daily change between native revisions. The largest remaining Rust–Forest daily runoff difference occurs on year 5/day 359, at 0.37927493 and 0.33397390 mm respectively. Native yield is rounded to 0.001 kg/m² per cut before summing.

The Rust production code already subtracts positive export, bounds retained live mass at zero, and preserves it on a zero-export cut. The revised first-cut regression tests equal, unequal and insufficient live stocks against the same native PTGRP inputs. The zero-export test also asserts that live mass survives the cut. All 223 workspace tests passed with `cargo test --workspace --locked`. After `cargo build --release --locked`, all 25 agricultural decks passed their scheduled harvest checks and the controlled contour comparison passed. All four native decks containing alfalfa cuts changed. The other 21 generated byte-identical output files across native revisions.

**Next action.** Retain the paired live-stock regression and full-rotation replay for future changes to cutting or interception.
