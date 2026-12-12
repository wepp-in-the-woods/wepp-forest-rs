# Alfalfa freeze and evaporation

## Confirmed Forest defect in FRZNG

Halted at Forest `f5080644ec1b6450cb24b88a7d5f8b2487ab8731`, Rust
`6202b1aba21b944c50cba4c02af3c844e39597af`. Await fresh Forest repair
authorization. The rainfall energy correction below is independent.

### First observed crossing

On OFE 1 year 5 day 110 hour 1, the bulk front starts at zero. The 100 mm
surface layer has ten 10 mm cells, dry-point and liquid concentrations
0.096, consolidated density 1200 kg/m³ and no ice. Both models enter with
zero canopy cover and 0.326718 mm residue depth. There is no snow, cover
resistance, ponding or migrating water. Air temperature is −3.813477 °C.
Surface temperature is −0.821819127 °C and lower heat flux is
+7.66352129 W/m². The first cell finishes after 2611.60449 s.

For a homogeneous frozen path the thermal resistance per unit area equals
length divided by conductivity. The 200 mm tilled zone has conductivity
1.75 W/(m K). At the 10 mm interface the frozen contribution must be
0.010/1.75 = 0.005714286 m² K/W, independent of the starting depth.
FROSTN_HOUR (src/frostn.for line 556) applies a minimum 5 mm initial
distance. FRZNG (src/frzng.for lines 289–297) adds the full 10 mm advance
to that minimum. QOUTDM becomes 0.008571428 m² K/W, equivalent to 15 mm
of frozen soil. The real front is only 10 mm deep.

FRZNG also tests the hour's entering FRDP at line 313 when applying the
dry surface term VARDM. Hour 1 retains 0.003425580 m² K/W at the second
cell. Keeping this term fixed and correcting only frozen length changes
the surface flux from −68.50201 to −89.91589 W/m² and predicts an end
depth of 12.52792 mm. Re-evaluating the dry term at the current front
as Rust does gives −143.81835 W/m² and 14.18454 mm. The dry term's
intended duration should be reviewed separately. Hour 22 isolates the
frozen length error with VARDM zero throughout.

| Day 110 case | Start (mm) | Frozen path used at 10 mm (mm) | Forest end (mm) | Rust end (mm) |
| --- | ---: | ---: | ---: | ---: |
| Hour 1 | 0 | 15 | 11.869791 | 14.184540 |
| Hour 22 | 2.531686 | 12.468314 | 12.016784 | 12.585406 |
| Minimum-depth control | 5 | 10 | 13.754686 | 13.754686 |

At hour 22 the second cell starts after 2079.98413 s. Its observed flux
is −61.04654 W/m² against −76.11474 W/m² for the actual path. Advance
equals net cooling times remaining seconds divided by liquid concentration
and latent heat (335 MJ/m³ of water). The Rust probe checks this budget
independently for all three inputs. The two nonzero starting depths use
uniform liquid concentration and initial ice equal to depth times that
concentration. These bounded inputs retain the relevant thermal operands.

Day 110 ends with Forest soil evaporation 0.83 mm and total profile water
249.26 mm against Rust 0.8481811 and 249.2417 mm. Day 111 enters INFPAR
with top FRZW 0.846770592 and 0.7552493 mm. The contribution to day 362
runoff remains unquantified.

### Bounded reproduction

Run from the Rust checkout with the sibling Forest repository. The
production FRZNG driver prints QOUTDM, QHTOUT, final frozen thickness in
metres and QWET. The recorded cases exit with STOP 2. The 5 mm control
passes. The Rust test calls the corresponding production stepping routine.

~~~bash
export PATH=/usr/bin:/bin:$PATH
p=$PWD/docs/work-packages/20261212_alfalfa_exchange
d=$(mktemp -d)
git -C ../wepp-forest archive f5080644ec1b6450cb24b88a7d5f8b2487ab8731 src fpm-src | tar -x -C "$d"
(cd "$d" && gfortran -std=legacy -fcheck=all -ffpe-trap=invalid,zero,overflow \
    -finit-local-zero -fno-align-commons -mcmodel=medium -no-pie -I src \
    "$p/front.for" src/{frzng,frznw,watdst,locate,saxfun,wepp_observe}.for -o front)
"$d/front" <<< '0 .096 -.821819127 7.66352129'
"$d/front" <<< '.0025316861 .120237909 -.434941381 7.6026988'
"$d/front" <<< '.005 .120237909 -.434941381 7.6026988'
mkdir "$d/rs"
git archive 6202b1aba21b944c50cba4c02af3c844e39597af | tar -x -C "$d/rs"
cat "$p/front.rs" >> "$d/rs/src/continuous/frost.rs"
(cd "$d/rs" && cargo test --lib --locked alfalfa_front_resistance -- --nocapture)
~~~

For the full deck add `"$p/front.diff"` to the patch list in the rainfall
energy replay below. Inspect the first crossing with

~~~bash
awk '$1=="FRONT" && $14>0 && $6>.005 && $6<.2 && sqrt((($9-$10)*1.75-$6)^2)>1.e-7 {print; exit}' "$d/decks/five-year/native.log"
~~~

FRONT gives year, day, hour, entering and working depths, layer, cell,
QOUTDM, cover resistance, VARDM, surface and lower fluxes, elapsed
seconds, surface temperature, consolidated density, liquid concentration,
soil conductivity multiplier, tillage depth, first layer depth, cell
count and dry point. Lengths are metres. The trace covers bottom freezing.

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
significant digits, Rust round-trip f32. The trace above isolates year 5 day 110 hour
1, when the same surface and lower heat fluxes give different front depths.
