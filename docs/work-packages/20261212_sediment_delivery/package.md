# Cropland interrill sediment delivery

## Repaired and verified

Rust `4a2ff68f86e353a45c7236db433f562508862796` fixes the class composition
on parent `72c9a94b78ccc3afa894e6371a41937c3edb8e1a`. The native reference
is Forest `48e50aa5b3c6bd3d17d820ca565e981163bf1a7a`.

On OFE 1 of the conventional corn/soybean/wheat/alfalfa rotation,
year 6 day 41, Forest PARAM receives 0.0118894931 m random roughness.
The delivered fraction of interrill material is 0.918056548. The
original Rust calculation applied this ratio to the mass but passed the
unfiltered soil proportions into ENRICH. This overrepresented particles
that settle before reaching the rill. The parent pass test also fails on
the conservation rotation that day, with clay fraction 0.036400 against
Forest 0.039609.

| Conventional rotation class | Parent share | Fixed share | Forest pass share |
| --- | ---: | ---: | ---: |
| Clay | 0.036400 | 0.039649 | 0.039649 |
| Silt | 0.466000 | 0.507594 | 0.50759 |
| Small aggregates | 0.252000 | 0.274493 | 0.27449 |
| Large aggregates | 0.178799 | 0.129778 | 0.12978 |
| Sand | 0.066801 | 0.048486 | 0.048486 |

Forest src/param.for lines 418–464 calculates each delivered mass as
soil fraction times class delivery probability. Their sum is INTDR.
Dividing each mass by INTDR gives FIDEL. The weights sum to one when
delivery is positive and no delivered class can exceed its supply.
Zero delivery gives five zeros. Rill detachment still uses the original
soil composition. Pinned openWEPP ce22bcd provides the probability
equations in erosion_operands.rs and identifies cropland FIDEL as an
extension in erosion_enrichment.rs. Rust now computes both outputs from
the same five products and passes FIDEL to the existing continuity solve.

## Reproduction

Run from the Rust repository with its sibling Forest checkout. The
agricultural archive supplies all sidecars, soil 7778, mukey 68497,
station 454338 and hourly balance. All simulations start on day 1.
The native reference uses a scratch build with read-only trace writes.

~~~bash
set -euo pipefail
export PATH="/usr/bin:/bin:$PATH"
pkg=$PWD/docs/work-packages/20261212_sediment_delivery
ag=$PWD/docs/work-packages/20261211_agricultural_management
peaks=$PWD/docs/work-packages/20261212_ag_peaks
forest=48e50aa5b3c6bd3d17d820ca565e981163bf1a7a
d=$(mktemp -d)
mkdir "$d/native" "$d/parent" "$d/for" "$d/rs"
git -C ../wepp-forest archive "$forest" src fpm-src | tar -x -C "$d/native"
patch -d "$d/native" -p1 --fuzz=0 <"$peaks/trace.diff"
(cd "$d/native/src" && make clean && make -j8 wepp_hill)
cargo test --workspace --locked
cargo build --release --locked
python3 "$ag/replay.py" "$d/ag" --check-harvest
python3 "$ag/check_contour.py" "$d/ag"
python3 "$peaks/check.py" "$d/native/src/wepp_hill" target/release/wepp-forest-rs "$d/ag" "$d/paired"
export WEPP_AG_PAIRED="$d/paired"
cargo test --release --locked --test ag_sediment -- --ignored
~~~

Run the same pass test on the parent. It must fail on a class comparison.

~~~bash
git archive 72c9a94 | tar -x -C "$d/parent"
cp tests/ag_sediment.rs "$d/parent/tests/"
if (cd "$d/parent" && cargo test --locked --test ag_sediment -- --ignored) >"$d/red.log" 2>&1; then
    exit 1
fi
grep 'class 1: Rust' "$d/red.log"
~~~

All 256 ordinary tests passed. The separately staged pass test decodes
the actual Rust binary and matches all 157 Forest EVENT dates in the 25
single-OFE decks. Only two pass events carry sediment because the pass
requires at least 1 mm of runoff. On both, all five concentrations
(kg/m³) and shares agree within half a unit of Forest's five significant
digits plus 1e-7. The 19,349 daily rows in the 25 CSVs are byte-identical
to the parent. All 213 active peak dates remain within 0.01 mm/h.

## Separate flow sensitivity from sediment routing

The ten daily exports include eight below the pass threshold. Use the
following additional diagnostic in the same shell. It records native
SLOSS AVSOLE (including side export), class shares, runoff and effective
duration. For each export it calls Rust erosion::route a second time
with the native depth and duration, preserving Rust's own preceding
history and other operands. The temporary call uses a private boundary
and width. The script checks the regular daily output against the
uninstrumented CSV for each exporting schedule.

~~~bash
git -C ../wepp-forest archive "$forest" src fpm-src | tar -x -C "$d/for"
git archive 4a2ff68 | tar -x -C "$d/rs"
patch -d "$d/for" -p1 --fuzz=0 <"$pkg/forest.diff"
patch -d "$d/rs" -p1 --fuzz=0 <"$pkg/rust.diff"
(cd "$d/for/src" && make clean && make -j8 wepp_hill)
(cd "$d/rs" && cargo build --release --locked)
(cd "$d" && python3 "$pkg/matched.py")
~~~

[All ten paired results](matched.csv) use native default REAL trace
precision and Rust round-trip values. Maximum absolute class share
error is 7.71e-7. The largest mass difference remains conventional year
6 day 41. Native runoff of 0.00340672932 m and duration 3283.76660 s
bring the Rust export from 0.11802423708 to 0.11810829923 kg/m against
0.118108362 kg/m in Forest. This isolates the main sensitivity to the
hydrologic inputs. The diagnostic substitution is confined to scratch.

| Sum over the suite (kg/m) | Export |
| --- | ---: |
| Forest | 0.204848655800 |
| Rust, independent history | 0.204761605005 |
| Rust, matched event depth and duration | 0.204848651792 |

The independent difference is −0.0425%. The class correction preserves
total mass on these schedules. Further reduction in the mass difference
can start with the entering frost and cover history on the conventional
rotation. FRWATC subtracts residual water from total ice to form FRZW,
so a negative FRZW alone does not establish negative physical ice.
