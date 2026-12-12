# Same-day chisel operations in Forest

**Halted at a confirmed Forest scheduling defect.** Forest `273fb50d055d819f6e7a4d523f1edb714845d76a`, Rust `ff41798`, OFE 1 of `SprWht,WntrWht,Grbz_AS.man`. The invariant is that each scheduled implement takes effect once on its specified date, in file order. The first violation in this deck is year 1, Julian day 258.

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

Native WAT prints Q in scientific notation with seven fractional digits and profile water to 0.01 mm. Rust daily CSV prints round-trippable single-precision values. State and runoff already diverge before the first chisel date. The fraction of the January runoff gap attributable to Forest skipping the implement remains unmeasured.

**Next action.** Await authorization for a Forest repair. Verify the parent failure and corrected same-day execution through both residue and soil updates, with daily aging once, before measuring the deck impact.
