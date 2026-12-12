# Annual silage cut uses the wrong crop’s cutter height

**Closed.** On the Forest parent, PTGRA uses the yearly phase index `nowcrp` to read `cuthgt` in its silage branch. INFILE stores cutter heights by plant scenario. For the active crop the index is `itype(nowcrp,iplane)`. The first cut in this reproducer occurs on OFE 1, calendar year 2, Julian day 236. Phase 1 is soybean (type 2). Both the comparison with canopy height and the removal calculation read the corn parameter (type 1).

## Controlled rotation replay

Forest `484e98574b4d7456888d3b807b34f6f05f8213ff`. Rust `83802d68bc8c75d76914e6d985d4c6ae25a83090`. Start with the archived two-year corn/soybean fall moldboard plow rotation. The archived rotation has grain harvests. Enable an annual silage cut in the soybean phase on day 236. Retain soil 7778, original climate and management history through the cut, PMET and groundwater files, empty UI/TC sidecars and hourly water balance. A second run raises only the soybean cutter by 0.10 m. Both replay from year 1/day 1.

The production trace records identical entering soybean canopy height (0.803597808 m) and shoot mass (0.529293001 kg/m²). Both cutters are below the canopy. The routine’s removal equation gives `shoot_mass * (canopy_height - crop_cut_height) / canopy_height`. Its mass remaining on the field plus exported dry matter must equal the entering shoot mass, with the retained proportion set by the harvested crop’s cutter.

| Quantity on year 2/day 236 | Original soybean cutter | Raised soybean cutter |
| --- | ---: | ---: |
| Soybean cutter (m) | 0.15200 | 0.25200 |
| Corn cutter read by PTGRA (m) | 0.30404 | 0.30404 |
| Forest silage export (kg/m²) | 0.329035819 | 0.329035819 |
| Export from soybean height (kg/m²) | 0.429177579 | 0.363312162 |

The first cut underreports removal by 0.100141760 kg/m², approximately 1,001 kg/ha. Raising the cutter should reduce removal by 0.065865417 kg/m². Standard yield output rounds the export to 0.329 kg/m² in both runs. The trace records the pre-rounding result. Across all 730 OFE/year/day rows, both runs produced 29.78466969 mm of runoff with zero maximum daily difference at WAT precision. The repair measurements follow below.

## Reproduce

From this Rust checkout with a sibling Forest clone, GNU Fortran and Python:

~~~sh
pkg=docs/work-packages/20261211_silage_cut_height
scratch=$(mktemp -d)
git -C ../wepp-forest archive 484e98574 src fpm-src | tar -x -C "$scratch"
patch -d "$scratch" -p1 < "$pkg/trace.diff"
PATH=/usr/bin:/bin:$PATH make -C "$scratch/src" -j4 wepp_hill
python3 "$pkg/reproduce.py" "$scratch/src/wepp_hill" "$scratch/replays"
~~~

The script prints both actual and expected exports, verifies that entering crop states match, and exits 1 on the defective revision. The trace only observes PTGRA. Each generated deck, its native log, and its ordinary outputs remain in the replay directory.

## Rust baseline

On the baseline, the vendored management parser recognizes the silage date. The Rust continuous driver rejects this management schedule before simulation. Running the release executable on the same cut deck exits 1 with `unsupported crop growth or management schedule`. There is no Rust yield measurement for this operation.

## Landed repair and verification

Forest corrected both PTGRA reads in `354b0c832`. The verified remote default merge is `1436c0cf68ebff883d257906ea3f68cba03235e9`. Its work-package contains the single-routine regression, the original inputs, and the paired full-history replay. [Forest work-package](https://github.com/wepp-in-the-woods/wepp-forest/blob/1436c0cf68ebff883d257906ea3f68cba03235e9/docs/work-packages/20261211_silage_cut_height/package.md)

The Rust implementation builds on `9e9a9fe` and enables annual silage in the continuous driver. The simulation uses the active plant's cutter, transfers the retained shoots to standing residue, transfers the roots on a successful cut, and labels the export as silage. The same-input regression checks the two production settings, the threshold between crop and phase heights, equality, shorter canopy, empty shoots, zero canopy and post-cut grain suppression.

| Soybean cutter (m) | Forest silage (kg/m²) | Rust silage (kg/m²) | Forest total runoff (mm) | Rust total runoff (mm) |
| ---: | ---: | ---: | ---: | ---: |
| 0.152 | 0.429177552 | 0.42917755 | 29.63682093 | 29.607276243 |
| 0.252 | 0.363312185 | 0.36331218 | 29.79117070 | 29.760252616 |

Both Rust runs report corn grain on OFE 1, year 1/day 288 (0.9004348 kg/m²) and soybean silage on year 2/day 236, with no later grain event. Across 730 matching OFE/year/day rows in each run, the largest absolute daily runoff difference between Rust and repaired Forest is 0.017414 mm, before the cut on year 2/day 1 (10.479376 versus 10.49679 mm). Native yield files print three decimals. The native harvest values above are from the production trace and runoff totals are sums of printed daily depths.

To repeat, run the reproduction above with Forest revision `1436c0cf6` and a fresh scratch directory. Then run the Rust checks on those same decks.

~~~sh
cargo test --workspace --locked
cargo build --release --locked
for case in cut raised; do
    deck="$scratch/replays/$case/runs/p2.run"
    target/release/wepp-forest-rs run "$deck" --output harvest
    target/release/wepp-forest-rs run "$deck" > "$scratch/$case-daily.csv"
done
python3 docs/work-packages/20261211_agricultural_management/replay.py "$scratch/ag" --check-harvest
python3 docs/work-packages/20261211_agricultural_management/check_contour.py "$scratch/ag"
~~~

**Maintenance.** Keep the paired cuts and the same-input mass and root checks with changes to annual crop management.
