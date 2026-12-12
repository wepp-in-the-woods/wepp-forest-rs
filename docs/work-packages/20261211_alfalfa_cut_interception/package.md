# Alfalfa cutting and live mass used for interception

**Halted at a confirmed Forest defect.** Forest `8dc51eb259896e9bbfd9ee80299142eb7d04a859`, Rust `95e97bd26a348218e6467fc64a7cac734c8e4d38`. On OFE 1 of `alfalfa with cuttings.man`, the first cut occurs in calendar/simulation year 1, Julian day 152. PTGRP exports shoots and updates structural mass (VDMT), but leaves the exported mass in TLIVE. IDAT uses TLIVE for cropland canopy interception. The invariant is that live shoots removed from the field cease contributing to canopy rainfall storage.

## First failing transition

Both entering stocks are 0.0601725802 kg/m². The canopy is 0.599616826 m high with cutter height 0.149990007 m, maximum height 0.800109982 m and height coefficient 23. PTGRP's inverse height equation leaves 0.00902575068 kg/m² of shoots. The exported 0.0511468276 kg/m² closes the shoot balance. With equal entering live and structural mass and no growth in the cutting call, subtracting the export gives the same retained live mass. Forest instead returns TLIVE = 0.0601725802 kg/m². Rust's production cutting routine closes both balances on the same operands. Each receives one cut, with crop type 2, cutter below the canopy and export enabled.

## First wet event after cutting

A day-one replay of all five years reached IDAT on year 1/day 162 with 2.30 mm rain and zero melt. Both models had canopy fraction 0.4975695. Forest's live mass was 0.100310974 kg/m², Rust's 0.04916414 kg/m². Their difference equals the day-152 export to the precision of the trace. With identical cover, the model's canopy capacity was **0.29425384 mm in Forest and 0.14889016 mm in Rust**. These are the plant requests before allocation between canopy and residue. The trace sampled Forest immediately after the PLAINT assignment and Rust immediately after the call to `event::interception`.

Across all 1,826 matched OFE/year/day rows, full-period runoff was 96.03256624 mm in Forest and 102.232062607 mm in Rust. The largest absolute daily difference was on year 4/day 4, at 3.438431 and 5.147889 mm respectively. WAT prints runoff in mm with seven fractional digits in scientific notation. The 13 forage cuts yielded 2.468 kg/m² in Forest (sum of yields printed to 0.001 kg/m²) and 2.4334065 kg/m² in Rust. These whole-run differences include all model differences. A repaired Forest replay is needed to isolate the cut debit's full-period effect.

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

**Next action.** Obtain authorization for a Forest repair. Verify the positive and zero-export branches, the first wet event, and the full rotation. Keep the historical comparison tied to its recorded revisions.
