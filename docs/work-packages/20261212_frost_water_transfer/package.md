# Frost exchange drops small daily water changes

Confirmed in Forest `f01414b235784c0ca94c1d354115c13958904304` and Rust
`c9b53554b063b503308e9039e81f7b161eeecf96`. Await authorization to repair
Forest. Production sources remain unchanged.

## First observed transfer

On OFE 1, year 1, Julian day 116, hour 1, shallow frost persists near the
surface. Layer 9 is fully unfrozen. Its ten cells have identical volumetric
water content 0.457634181, dry point 0.0810000002 and total layer thickness
0.200000048 m. There is no reserve, ice or incoming deficit. ST measures
available water above the dry point. The previous published YST is
0.0753268525 m and the new ST after the day 115 balance is 0.0753273964 m.

Forest src/frwatc.for lines 173–175 accept a change of 5.43892384e−7 m
because its magnitude exceeds 1e−7 m. Dividing by the open thickness
gives a concentration increment of 2.71946127e−6. Line 251 requires
more than 1e−5, so all ten cells stay unchanged. There is no pending
stock for the skipped change. FRWATC(0) overwrites ST and YST from
the mesh at lines 130–132. Rust Frost::ingress_layer and
aggregate_active_layers_from_fine_state have the same behavior.

With no intervening flux, exchanging representations must preserve ST.
The bounded probes reproduce the recorded layer as a single layer,
establish YST by aggregation, set ST, then transfer in both directions.
The continuous run also redistributes water between calls. The table
isolates the exchange alone, with printed values rounded from REAL/f32.

| Case | Requested ST (m) | Forest returned (m) | Rust returned (m) |
| --- | ---: | ---: | ---: |
| No change | 0.0753268525 | 0.0753268525 | 0.0753268525 |
| Larger gain | 0.0753299966 | 0.0753299966 | 0.0753299966 |
| Day 116 | 0.0753273964 | 0.0753268525 | 0.0753268525 |

The lost 0.000543892384 mm spans 73 representable f32 steps at this
depth. The probes allow 3e−8 m (about four steps). Both controls pass.
A repair should check small gains and withdrawals, the earlier depth
cutoff, partially frozen cells, reserves and dry-point limits. Check the
round trip independently of runoff.

## Bounded reproduction

Run in Bash from wepp-forest-rs with a sibling wepp-forest repository.
Set TMPDIR to a writable location. The final Forest case stops with
code 2. The Rust assertion fails on the same input after both controls.

~~~bash
export PATH=/usr/bin:/bin:$PATH
p=$PWD/docs/work-packages/20261212_frost_water_transfer
d=$(mktemp -d)
a=docs/work-packages/20261212_grazing_cycle_area
b=docs/work-packages/20261212_first_hour_frost_ice
git -C ../wepp-forest archive f01414b235784c0ca94c1d354115c13958904304 src fpm-src "$a" "$b" | tar -x -C "$d"
(cd "$d" && gfortran -std=legacy -fcheck=all -ffpe-trap=invalid,zero,overflow \
    -finit-local-zero -fno-align-commons -mcmodel=medium -no-pie -I src \
    "$p/transfer.for" src/frwatc.for -o transfer)
"$d/transfer" <<< .0753268525
"$d/transfer" <<< .07533000
"$d/transfer" <<< .0753273964
mkdir "$d/rs"
git archive c9b53554b063b503308e9039e81f7b161eeecf96 | tar -x -C "$d/rs"
cat "$p/transfer.rs" >> "$d/rs/src/continuous/frost.rs"
(cd "$d/rs" && cargo test --release --lib --locked day116_frost_water_transfer -- --nocapture)
~~~

## Full history

Continue in the same shell. The staging scripts use the larger-future-pasture
alfalfa rotation, original donor sidecars, soil 7778, mukey 68497,
station 454338 and hourly balance from the first day of year 1.

~~~bash
python3 "$p/trace.py" "$d"
for f in "$a" "$b"; do patch -d "$d" -p1 --fuzz=0 <"$d/$f/trace.diff"; done
make -C "$d/src" clean && make -C "$d/src" -j8 wepp_hill
(cd "$d/rs" && cargo build --release --locked)
python3 "$d/$b/replay.py" "$d/src/wepp_hill" "$d/decks" --rust "$d/rs/target/release/wepp-forest-rs"
python3 "$p/check.py" "$d/decks/five-year/native.log"
~~~

The checker found 21 unchanged, reserve-free, fully open layer transfers
with an initial mesh matching YST and a change above the depth cutoff.
The largest skipped magnitude was about 0.001971 mm on year 2 day 8,
layer 3. The trace uses printed REAL values. The day 116 probe retains
the original single-precision subtraction.

Across 1,826 matching OFE/year/day keys, runoff totals were 43.3047175 mm
in Forest and 43.31715203 mm in Rust (seven significant digits and
round-trip f32 per daily Q). The maximum absolute difference was
0.111846 mm on OFE 1 year 5 day 348 (10.94587 and 11.057716 mm).
Both received 8.5 mm precipitation and 8.4 mm carried snow water,
giving 16.90 mm liquid input. Additional scratch traces at INFPAR exit
and the corresponding Rust storm inputs gave the following values.

| Day 348 | Forest | Rust |
| --- | ---: | ---: |
| Canopy fraction | 0 | 0 |
| Residue cover fraction | 0.341488242 | 0.34163642 |
| Top FRZW (mm) | 7.10058026 | 7.1122395 |
| Top ST (mm) | 0.630510971 | 0.63049205 |
| Conductivity (m/s) | 3.06034642e−9 | 2.9457254e−9 |
| Suction (m) | 0.128724679 | 0.12850079 |

Top FRZW already differed on day 347 (7.80563988 and 7.817162 mm).
The contribution of the shared exchange defect to the intermodel gap
has not been established.
