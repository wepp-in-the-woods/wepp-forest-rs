# A standing residue cut creates dry matter in a crop rotation

**Confirmed Forest defect.** On Forest default `504fe806c005d13ba4f313b9bacb78f75885e08f`, DECOMP's annual standing-residue cut subtracts the cut mass once from standing residue (RMAGT) and adds that amount to every active flat-residue cohort (RMOGT). The ridge and rill arrays receive the same repeated transfer. Cutting standing residue lays material on the ground. The sum of standing and flat dry matter must be conserved across this operation.

## First event and independent check

Start the archived corn/soybean fall moldboard rotation at year 1/day 1, with grain harvest on day 288. In the soybean phase alone, enable management option 4 on day 289. Compare a zero cut to a 50% cut. Use the original climate, soil, tillage sequence, PMET, groundwater, UI/TC sidecars and hourly water balance. At the first scheduled cut (OFE 1, year 2/day 289), all entering stocks agree. The observation points immediately bracket DECOMP's cut, after daily decomposition and before tillage.

| Dry matter (kg/m²) | Before cut and after zero cut | After 50% cut |
| --- | ---: | ---: |
| Standing | 0.00521116005 | 0.00260558003 |
| Flat, soybean (slot 1) | 0.281298608 | 0.283904195 |
| Flat, corn (slot 2) | 0.00277537061 | 0.00538095087 |
| Flat, corn (slot 3) | 0.000393048715 | 0.00299862865 |

The physical transfer is 0.00260558002 kg/m². Each of the three flat slots receives it. Summing the printed REAL stocks gives an excess of 0.005211167 kg/m² (52.11 kg/ha). The zero-cut control conserves mass exactly. This check sums RMAGT and RMOGT only. Ridge and rill are spatial representations of flat residue and are excluded from that sum.

Across the 730 matched OFE/year/day records, WAT runoff totals are 29.40611552 mm for the zero cut and 29.40566106 mm for the 50% cut. The largest daily difference occurs on year 2/day 361 (13.09653 versus 13.09617 mm). These totals compare two management choices on the defective revision. The runoff effect of a repair has yet to be measured.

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

## Rust disposition

At Rust `0753fc9431e519de00b7217875c08f79e626bbd0`, the input parser recognizes `YearlyAnnualExtension::Cut`. The continuous driver rejects the staged deck with `unsupported crop growth or management schedule`. Reproduce with `target/release/wepp-forest-rs run "$scratch/decks/half/runs/p2.run"` after a locked release build.

**Next action.** On repair authorization, test the standing-to-flat transfer with one and multiple cohorts. Check mass conservation and the receiving residue type in addition to total runoff.
