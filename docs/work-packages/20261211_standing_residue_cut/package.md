# A standing residue cut creates dry matter in a crop rotation

**Closed.** On Forest default `504fe806c005d13ba4f313b9bacb78f75885e08f`, DECOMP's annual standing-residue cut subtracts the cut mass once from standing residue (RMAGT) and adds that amount to every active flat-residue cohort (RMOGT). The ridge and rill arrays receive the same repeated transfer. Cutting standing residue lays material on the ground. The sum of standing and flat dry matter must be conserved across this operation.

## First event and independent check

Start the archived corn/soybean fall moldboard rotation at year 1/day 1, with grain harvest on day 288. In the soybean phase alone, enable management option 4 on day 289. Compare a zero cut to a 50% cut. Use the original climate, soil, tillage sequence, PMET, groundwater, UI/TC sidecars and hourly water balance. At the first scheduled cut (OFE 1, year 2/day 289), all entering stocks agree. The observation points immediately bracket DECOMP's cut, after daily decomposition and before tillage.

| Dry matter (kg/m²) | Before cut and after zero cut | After 50% cut |
| --- | ---: | ---: |
| Standing | 0.00521116005 | 0.00260558003 |
| Flat, soybean (slot 1) | 0.281298608 | 0.283904195 |
| Flat, corn (slot 2) | 0.00277537061 | 0.00538095087 |
| Flat, corn (slot 3) | 0.000393048715 | 0.00299862865 |

The physical transfer is 0.00260558002 kg/m². Each of the three flat slots receives it. Summing the printed REAL stocks gives an excess of 0.005211167 kg/m² (52.11 kg/ha). The zero-cut control conserves mass exactly. This check sums RMAGT and RMOGT only. Ridge and rill are spatial representations of flat residue and are excluded from that sum.

Across the 730 matched OFE/year/day records, WAT runoff totals are 29.40611552 mm for the zero cut and 29.40566106 mm for the 50% cut. The largest daily difference occurs on year 2/day 361 (13.09653 versus 13.09617 mm). These totals compare two management choices on the defective revision. The measured repair impact follows below.

## Reproduce

From the Rust repository, using a sibling Forest clone and a fresh scratch directory:

~~~sh
pkg=docs/work-packages/20261211_standing_residue_cut
scratch=$(mktemp -d)
git -C ../wepp-forest archive 504fe806c src fpm-src | tar -x -C "$scratch"
patch -d "$scratch" -p1 < "$pkg/trace.diff"
PATH=/usr/bin:/bin:$PATH make -C "$scratch/src" -j4 wepp_hill
python3 "$pkg/replay.py" "$scratch/src/wepp_hill" "$scratch/decks"
~~~

The trace records pre- and post-operation stocks by cohort. The generator uses the committed agricultural management archive, verifies the event keys and identical entering stocks, and exits unsuccessfully if the cut creates or destroys dry matter.

## Rust baseline

At Rust `0753fc9431e519de00b7217875c08f79e626bbd0`, the input parser recognizes `YearlyAnnualExtension::Cut`. The continuous driver rejects the staged deck with `unsupported crop growth or management schedule`. Reproduce with `target/release/wepp-forest-rs run "$scratch/decks/half/runs/p2.run"` after a locked release build.

## Verified repair

Forest fix `fd85e6dc8` landed in default-branch merge `947f5e8926dfb0669c2a27f1b48a9b5b67444436`. DECOMP tracks standing residue with the newest cohort and uses that cohort for natural flattening. The repair credits the scheduled cut to the same cohort's ridge, rill and weighted flat stocks. The native probe checks one through three cohorts, unequal ridge and rill masses, and zero, half and full cuts. [Forest work-package](https://github.com/wepp-in-the-woods/wepp-forest/blob/947f5e8926dfb0669c2a27f1b48a9b5b67444436/docs/work-packages/20261211_standing_residue_cut/package.md)

In Rust, the continuous driver executes option 4 during daily residue processing, after natural flattening and before any same-day tillage. The operation generates no harvest export. On the half-cut deck, corrected Forest and Rust both retain 0.00260558 kg/m² standing and about 0.2870728 kg/m² flat. Only soybean receives the cut mass. The two older corn cohorts in Forest retain 0.00277537061 and 0.000393048715 kg/m². The repaired native mass-balance residual is 0.000000007 kg/m² at printed precision. Rust reports the same two grain harvests in both decks.

| Two-year runoff, 730 OFE/year/day keys (mm) | Zero cut | Half cut |
| --- | ---: | ---: |
| Forest parent | 29.40611552 | 29.40566106 |
| Forest repair | 29.40611552 | 29.40609197 |
| Rust repair | 29.375515677 | 29.375191106 |

On the half-cut deck, the largest parent-to-repair daily runoff change in Forest is +0.00034 mm on year 2/day 361. Across models, the maximum absolute daily difference in either deck is 0.017414 mm on year 2/day 1, before the cut (Forest 10.49679 mm, Rust 10.479376 mm).

To verify both models, repeat the build above with Forest revision `947f5e892` in a fresh scratch directory. Run the script once with the Rust release binary:

~~~sh
cargo test --workspace --locked
cargo build --release --locked
python3 "$pkg/replay.py" "$scratch/src/wepp_hill" "$scratch/verified" --rust-binary target/release/wepp-forest-rs
~~~

The script checks the native transfer by cohort, the Rust standing and flat masses on the cut date, and every Rust daily key. The 25-deck agricultural replay with harvest checks and the contour checks also passed.

**Maintenance.** Retain the same-input stock tests and full-history comparison when changing standing residue operations.
