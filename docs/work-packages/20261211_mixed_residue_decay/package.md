# Older residue uses the newest crop’s decomposition constant

**Completed.** Forest patch `20888d774` landed on its remote default branch `wepp_260430_negmeltfix_comparator` in merge `95af34ce2`. The [native work package](https://github.com/wepp-in-the-woods/wepp-forest/blob/95af34ce2c35760add813331af639ec26dd2fbca/docs/work-packages/20261211_mixed_residue_decay/package.md) contains the driver, full deck replay and 25-deck comparison.

**Parent reproduction.** In the conventional-tillage corn, soybean, wheat and four-year alfalfa rotation, the first failing flat rill-residue update occurs on OFE 1, calendar year 1, Julian day 106. DECOMP tracks bromegrass in slot 2. The management deck assigns that crop an above-ground decomposition constant of 0.009. Slot 1 holds alfalfa with a constant of 0.015. DECOMP selects the slot 1 constant before entering the loop over residue types.

With fixed environmental forcing, each identified crop’s flat residue must decay according to its own above-ground decomposition constant. Forest defines ORATEA by plant type in src/cdecvar1.inc. DECOMP documents the exponential update for flat residues, including the fertility and particle-size factors. The probe reads the stored rill stock after the production update and its lower bound. It computes the expected stock from the entering stock, the slot’s crop identity and the same forcing.

| Quantity | Year 1, day 106 |
| --- | ---: |
| Entering bromegrass rill residue (kg/m²) | 0.00570892636 |
| Flat residue environmental index | 0.401634723 |
| Fertility and particle-size factors | 1.0 each |
| Forest stored residue (kg/m²) | 0.00567463599 |
| Expected bromegrass residue (kg/m²) | 0.00568832736 |

## Reproduction

Forest revision `1ba274c283e06c269f77e8e11e4a73c3394f9751`. Rust revision `f40f1b88164e001cc9f8653adfd1f0bebc10a5ab`. Run from the Rust checkout with a sibling Forest clone and the agricultural replay archive available. The staged 7778 soil, original sidecars and hourly balance setting match the agricultural corpus. The run starts on day one. The diagnostic checks every identified flat rill cohort and stops with code 41 at the first difference exceeding four single-precision epsilons scaled to the mass.

~~~sh
scratch=$(mktemp -d)
probe="$PWD/docs/work-packages/20261211_mixed_residue_decay/trace.patch"
git -C ../wepp-forest archive 1ba274c28 src fpm-src | tar -x -C "$scratch"
(cd "$scratch" && patch -p1 < "$probe")
make -C "$scratch/src" -j4 wepp_hill
cargo build --release --locked
python3 docs/work-packages/20261211_agricultural_management/replay.py "$scratch/decks" --check-harvest
runs="$scratch/decks/corn,soybean,wheat,alfalfa(4yrs)- conv till/runs"
(cd "$runs" && "$scratch/src/wepp_hill" < p2.run)
~~~

## Whole-deck context and Rust review

Across 2,556 daily rows the seven-year runoff totals were 154.81728211 mm in Forest and 162.0567515 mm in Rust. The largest daily difference occurred on OFE 1, year 7, Julian day 317, at 1.063112 mm and 6.964184 mm respectively. Forest WAT reports runoff with seven fractional digits in scientific notation. These comparisons motivated the trace. The runoff impact attributable to residue decay requires a parent-to-corrected replay.

Rust’s ResidueCover::decay in src/continuous/plant.rs likewise uses one surface rate across cohorts. Adding residue can replace that rate while older residue remains. The native reproducer establishes the flat rill-stock defect. The repair below also exercises buried residue and independently tracked roots.

## Repair and verification

Rust now stores the surface decomposition constant with each ridge, rill and buried shoot cohort. Roots shift on root transfer independently of surface updates. Each root cohort stores shallow mass, deep mass and the dying crop’s root rate. Initial residue, added residue, annual harvest and perennial termination all use that representation. When the third slot combines older material, its rate follows the type retained by native RESUP. Rust’s continuous management driver supports residue addition code 10. Forest also exercises code 12 in its bounded regression.

The regression `day_106_mixed_residue_keeps_crop_rates` calls the production stock update with the native environmental index. An addition leaves both the older shoot rate and the previous root rate intact. A subsequent transfer of roots with zero decomposition checks that the older deep roots continue decaying independently. The older flat stock equals **0.00568832736 kg/m²** in both corrected implementations. All 224 tests passed with `cargo test --workspace --locked`. After `cargo build --release --locked`, all 25 release replays completed with their scheduled harvest checks.

| OFE 1 runoff (mm) | Parent Forest | Corrected Forest | Parent Rust | Corrected Rust |
| --- | ---: | ---: | ---: | ---: |
| Seven-year total | 154.81728211 | 154.57667648 | 162.05675150 | 156.86477946 |
| Year 7, Julian day 14 | 4.545064 | 4.358727 | 4.6104584 | 4.5898223 |

Year 7/day 14 shows the largest native change. Eleven of the 25 agricultural decks changed full-period native runoff. The largest remaining corrected Rust–Forest daily gap on the conventional-tillage rotation occurs on year 3/day 318 at **3.4556673 mm** in Rust and **0 mm** in Forest.

**Next action.** Retain the native routine regression and Rust cohort regression for future residue and root bookkeeping changes.
