# Alfalfa freeze and evaporation

## Rainfall energy repair in Rust

Forest `f5080644ec1b6450cb24b88a7d5f8b2487ab8731`, Rust parent
`e8fdf0147938ff7d51d89b178a0d4f7f96e8183f`. Use the larger-future-area
alfalfa replay from year 1 day 1, station 454338, soil 7778 mukey 68497,
donor sidecars and hourly balance. The earliest observed cumulative
energy discrepancy is after year 1 day 38 (0.9 mm rain). On day 39
Forest enters SOIL with 75008.0781 J/m² and Rust with 75009.484 J/m².

The pinned openWEPP adapter at ce22bcd stores times and intensities
separately. Forest DISAG starts TIMEM at zero. IDAT pairs INTSTY(i) with
TIMEM(i+1) − TIMEM(i). The local forest_event_shape returns each
interval's ending second and rate. The old sliding windows paired the
previous rate with the next duration, omitting the first duration and
last rate. This made a single interval contribute zero and changed energy
when constant rain was split. The fix starts at zero and accumulates
one REAL storm before adding it to antecedent energy, as in CONTIN.
Both hillslope and channel callers use this helper.

On OFE 1 year 5 day 105, plowing clears RKECUM. The six intervals of the
10.8 mm storm in the regression give 214.638947 J/m² in native IDAT,
354.68488 before and 214.63895 after in Rust. Day 106 INFPAR conductivity
is 8.99389306e−6 m/s, versus 8.989911e−6 before and 8.993893e−6 after.
On day 328 the accumulated energy changes from 5092.205 to 1755.6145 J/m²,
matching Forest. Both new regressions fail on the parent.

~~~bash
export PATH=/usr/bin:/bin:$PATH
d=$(mktemp -d)
a=docs/work-packages/20261212_grazing_cycle_area
b=docs/work-packages/20261212_first_hour_frost_ice
p=docs/work-packages/20261212_alfalfa_exchange
git -C ../wepp-forest archive f5080644ec1b6450cb24b88a7d5f8b2487ab8731 src fpm-src "$a" "$b" | tar -x -C "$d"
for patchfile in "$d/$a/trace.diff" "$d/$b/trace.diff" "$p/energy.diff"; do
    patch -d "$d" -p1 --fuzz=0 < "$patchfile"
done
make -C "$d/src" clean && make -C "$d/src" -j4 wepp_hill
cargo test --workspace --locked
cargo build --release --locked
python3 "$d/$b/replay.py" "$d/src/wepp_hill" "$d/decks" --rust "$PWD/target/release/wepp-forest-rs"
grep -E 'RAINKE +5 +105 |TILL +5 +106 ' "$d/decks/five-year/native.log"
python3 docs/work-packages/20261211_agricultural_management/replay.py "$d/ag"
~~~

RAINKE prints year, day, J/m² and pairs of starting second and m/s,
ending at zero intensity. TILL ends with the entering energy. All 246
Rust tests and 25 agricultural schedules pass. The five-year daily CSV
is unchanged. Forest and Rust runoff totals are 43.6642694 and
43.61845306 mm, with a maximum absolute difference of 0.1095894 mm
on year 5 day 362 (1.086441 and 0.9768516 mm). Forest Q prints seven
significant digits, Rust round-trip f32. Next trace year 5 day 110 hour
1, when the same surface and lower heat fluxes give different front depths.
