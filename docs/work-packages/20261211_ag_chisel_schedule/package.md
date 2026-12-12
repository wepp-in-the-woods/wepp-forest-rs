# Same-day chisel operations in Forest

**Completed.** Forest merged the repair at `8dc51eb25`. The original defect and parent measurements follow. Forest `273fb50d055d819f6e7a4d523f1edb714845d76a`, Rust `ff41798`, OFE 1 of `SprWht,WntrWht,Grbz_AS.man`. The invariant is that each scheduled implement takes effect once on its specified date, in file order. The first violation in this deck is year 1, Julian day 258.

## Routine and deck evidence

Surface sequence 1 contains dates 105, 258, 258, 263, 263 and 268. On each double-pass date the management requests CHISEL_950245 at 0.076 m followed by CHISEL_950246 at 0.178 m. At the end of day 258, native NEWTIL receives sequence 1, count 6, plane 1 and current index 2. It returns old index 2 and sets the active index to 4 (day 263). Entry 3 (day 258) never reaches SOIL. NEWTIL requires the candidate date to be strictly later than the old entry's date. CONTIN calls DECOMP and SOIL once, then advances the index at the end of the day.

A source build traced from day one through the complete rotation, with scratch writes inside the scheduled SOIL branch and immediately before NEWTIL returns, gave these year-1 records. Indices are one-based.

| Day | Native SOIL entries | Depth applied (m) | End-of-day NEWTIL index change |
| --- | --- | ---: | --- |
| 105 | 1 | 0.038 | 1 → 2 |
| 258 | 2 | 0.076 | 2 → 4 |
| 263 | 4 | 0.076 | 4 → 6 |
| 268 | 6 | 0.038 | 6 → 6 |

Rust's production day-258 trace lists implement IDs 2 and 3. Its soil update iterates the dated operations in file order and ages the soil once. The earlier [agricultural replay](../20261211_agricultural_management/package.md) checked the Rust response to removing the two second passes. Forest has no second-pass entry state on either date.

## Reproduce

Start in the Rust checkout with a Forest clone at `../wepp-forest`. The bounded driver uses the original production routine and the six dates from the input schedule. Its expected output on the pinned revision is `2 4 263`. The first pending operation by file order is `3 258`.

~~~sh
scratch=$(mktemp -d)
ref=273fb50d055d819f6e7a4d523f1edb714845d76a
git -C ../wepp-forest archive "$ref" src fpm-src | tar -x -C "$scratch"
pkg=docs/work-packages/20261211_ag_chisel_schedule
gfortran -I"$scratch/src" "$pkg/probe.for" "$scratch/src/newtil.for" -o "$scratch/probe"
"$scratch/probe"
make -C "$scratch/src" -j4 wepp_hill
cargo build --release --locked
python3 docs/work-packages/20261211_agricultural_management/replay.py "$scratch/decks" --check-harvest
runs="$scratch/decks/SprWht,WntrWht,Grbz_AS/runs"
target/release/wepp-forest-rs run "$runs/p2.run" --trace 1 258 > /dev/null
(cd "$runs" && "$scratch/src/wepp_hill" < p2.run)
~~~

The replay uses soil version 7778, mukey 68497, the archived slope, climate and management, groundwater and Penman–Monteith sidecars, and the empty UI and TC files. The native WAT header confirms hourly seepage. The climate starts in calendar year 1. All 1,095 OFE/year/day keys matched.

| Quantity (mm) | OFE/year/day | Rust | Forest |
| --- | --- | ---: | ---: |
| First runoff difference above 0.00005 mm | 1/1/19 | 0.16371378 | 0.1901391 |
| Profile water at close of day before first double pass | 1/1/257 | 331.245 | 331.22 |
| Runoff on first double-pass day | 1/1/258 | 0 | 0 |
| Largest absolute daily runoff difference | 1/2/1 | 16.216364 | 0 |
| Full-period runoff | 1/years 1–3 | 63.81738285 | 33.55896944 |

Native WAT prints Q in scientific notation with seven fractional digits and profile water to 0.01 mm. Rust daily CSV prints round-trippable single-precision values. State and runoff already diverge before the first chisel date. The corrected full-period comparison below measures the effect of executing the two missing passes.

## Verified Forest repair and Rust review

Forest patch `d5764cadd` landed on the remote default branch `wepp_260430_negmeltfix_comparator` at `8dc51eb259896e9bbfd9ee80299142eb7d04a859`. Its self-contained deck and bounded NEWTIL regression reproduce the parent skip and the corrected dispatch. DECOMP and SOIL both execute entries 2, 3 on day 258 and 4, 5 on day 263. The undisturbed primary-layer ages at the respective passes are 458, 458 and 463, 463 days. [Forest work package](https://github.com/wepp-in-the-woods/wepp-forest/blob/8dc51eb259896e9bbfd9ee80299142eb7d04a859/docs/work-packages/20261211_ag_chisel_schedule/package.md)

The Rust hillslope selects every entry matching the day from the active phase in file order. Residue decays and naturally flattens once. Each implement then flattens and mixes the residual pools in turn. SOIL counts the day once and resets only the clocks of disturbed layers. The existing two-implement soil regression checks roughness carryover and undisturbed-layer age. The new Rust regression supplies Forest’s day-258 entering residue stocks, checks both passes’ intermediate and final stocks and balances total dry matter after each pass. Rust production behavior already satisfies this invariant.

| OFE 1 runoff (mm) | Parent Forest | Corrected Forest | Rust |
| --- | ---: | ---: | ---: |
| Year 2/day 1 | 0 | 16.21074 | 16.216364 |
| Year 2/day 32 | — | 9.224340 | 9.256210 |
| Three-year total | 33.55896944 | 63.86884160 | 63.81738285 |

Year 2/day 1 has the largest daily parent-to-corrected Forest difference. Year 2/day 32 has the largest remaining daily Rust–Forest difference. The Rust run used production source from `53c748c`. All 222 workspace tests passed, as did the release replay of all 25 decks with their scheduled harvest checks and the controlled contour comparison. The edited Rust source passed rustfmt. Workspace-wide formatting reports the same four existing differences in `src/impoundment.rs` as the parent.

**Next action.** Retain the native stock checks and full agricultural corpus as regression coverage.
