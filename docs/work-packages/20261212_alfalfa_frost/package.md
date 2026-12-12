# Shallow ice omitted from reported profile water

**Confirmed Forest reporting defect.** Halted pending fresh authorization for Forest. Replayed Forest `4404f505a253048be3c305e41ea57f2a74ba3ccc` and Rust `f2a9a979d0fa600ece1787a456d0c42da8b3ffd4`. No production changes.

## First failure

On OFE 1, year 3, day 360 of the larger-future-pasture alfalfa replay, precipitation is 5.40 mm and liquid input is 9.20 mm. The ten-layer profile has 235.246554 mm of liquid. Only the top 100 mm layer holds ice. Its frozen thickness and FRDP are both 0.96650538 mm. Available liquid ST is 16.4632145 mm, dry-point concentration is 0.096 and FRZW is −0.0465582852 mm.

Full-profile water must include all liquid and ice water equivalent. WATBAL_HOURLY computes SOILW using dry-point water only in unfrozen thickness (src/watbal_hourly.for lines 1074–1082). FRWATC defines FRZW relative to dry-point water in frozen thickness. Adding this back gives −0.0465582852 + 0.096 × 0.96650538 = 0.04622623 mm of ice. Independently, the sum of fine-cell SLSIC is 0.0462262324 mm.

Lines 1143–1154 set FROZWT to zero unless FRDP exceeds 1 mm. The water file adds FROZWT to liquid for SoilWaterTotal. Both fields print to 0.01 mm.

| OFE 1 year/day | Ice reported / expected (mm) | Total reported / expected (mm) | Rust replay total (mm) |
| --- | ---: | ---: | ---: |
| 3/360 | 0.00 / 0.05 | 235.25 / 235.29 | 235.29285 |
| 5/4 | 0.00 / 0.00 | 204.88 / 204.89 | 204.88573 |

The second omission is 0.001665328 mm, independently observed at the next day's first frost call. These are the only two differences above 0.00001 mm between FROZWT and fine ice in 1,826 days. The first pre-rounding total is 235.29278 mm. Sum before rounding. The evidence establishes an output omission only.

## Reproduce in Bash from the Rust checkout

Use the original climate station 454338, soil 7778 mukey 68497, hourly mode and donor sidecars staged by the pinned replay. The checkout of Forest may be on another branch. Use its object database.

~~~bash
export PATH=/usr/bin:/bin:$PATH
rev=4404f505a253048be3c305e41ea57f2a74ba3ccc
rust=f2a9a979d0fa600ece1787a456d0c42da8b3ffd4
p=$PWD/docs/work-packages/20261212_alfalfa_frost
a=docs/work-packages/20261212_grazing_cycle_area
b=docs/work-packages/20261212_first_hour_frost_ice
d=$(mktemp -d ../ag-stock-XXXXXXXX)
d=$(realpath "$d")
export TMPDIR=$d
git -C ../wepp-forest archive "$rev" src fpm-src "$a" "$b" | tar -x -C "$d"
bash "$p/probe.sh" "$d"  # expected STOP 2
~~~

The bounded probe extracts the two unmodified accounting blocks from the pinned routine. stock.txt contains FRDP followed by ten rows of DG, THETDR, FROZEN, FRZW, ST, SOILW and fine ice in metres except dimensionless THETDR. The probe verifies liquid by layer and prints 0 and 235.246552 mm against 0.04622623 and 235.29279 mm. The last digits depend on summation precision.

~~~bash
for t in "$d/$a" "$d/$b" "$p"; do
    patch -d "$d" -p1 --fuzz=0 < "$t/trace.diff"
done
make -C "$d/src" clean
make -C "$d/src" -j4 wepp_hill >"$d/build.log" 2>&1
mkdir "$d/rs"
git archive "$rust" | tar -x -C "$d/rs"
(cd "$d/rs" && cargo build --release --locked)
exe=$d/rs/target/release/wepp-forest-rs
python3 "$d/$b/replay.py" "$d/src/wepp_hill" "$d/decks" --rust "$exe"
f=$d/decks/five-year
"$exe" run "$f/runs/p2.run" --trace 5 362 >"$d/daily.csv" 2>"$d/event.log"
grep 'HYD ' "$f/native.log" | tail -7
cp "$p/stock.txt" "$f/runs/p2.sol" "$d/rs/src/continuous/"
cat "$p/stock.rs" >> "$d/rs/src/continuous/soil.rs"
(cd "$d/rs" && cargo test --locked --lib alfalfa_shallow_stock -- --nocapture)
python3 "$p/check.py" "$f/native.log"  # expected two discrepancies
~~~

The full routine trace verifies the recorded input. The scratch Rust test supplies the same ten layers to Column::total, which returns 235.29279232 mm and passes the independent liquid-plus-ice check. Acceptance for a future repair requires both checks of native ice to pass and the printed totals above.

## Original runoff lead

Matched by OFE, simulation year and Julian day from year 1 day 1. Forest Q prints seven significant digits and Rust CSV uses shortest round-trip f32. Five-year runoff totals are 43.6642694 and 43.61845306 mm. The first difference over 0.02 mm occurs on year 5 day 343 (0.6282511 and 0.6011876 mm). The maximum is 0.1095894 mm on year 5 day 362 (1.086441 and 0.9768516 mm).

Day 361 ends with 208.67 and 208.63557 mm of profile water and 6.39 and 6.3907433 mm of snow. Day 362 has zero precipitation and 6.39 and 6.390744 mm liquid input. Native INFPAR traces zero canopy cover, residue cover 0.338515580, top FRZW 7.86171481 mm and ST 1.31253270 mm. It returns 4.33948566e−9 m/s and 0.119741760 m suction. Rust records 0.08125836 mm interception, 4.634685e−9 m/s and 0.11904007 m suction. The traces occur at different stages of the day. The reporting defect does not establish a cause for the runoff gap. Resume the paired frost and cover trace after disposition of this finding.
