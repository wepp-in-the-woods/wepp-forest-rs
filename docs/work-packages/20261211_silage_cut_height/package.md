# Annual silage cut uses the wrong crop’s cutter height

**Confirmed Forest defect.** PTGRA uses the yearly phase index `nowcrp` to read `cuthgt` in its silage branch. INFILE stores cutter heights by plant scenario. For the active crop the index is `itype(nowcrp,iplane)`. The first cut in this reproducer occurs on OFE 1, calendar year 2, Julian day 236. Phase 1 is soybean (type 2). Both the comparison with canopy height and the removal calculation read the corn parameter (type 1).

## Controlled rotation replay

Forest `484e98574b4d7456888d3b807b34f6f05f8213ff`. Rust `83802d68bc8c75d76914e6d985d4c6ae25a83090`. Start with the archived two-year corn/soybean fall moldboard plow rotation. The archived rotation has grain harvests. Enable an annual silage cut in the soybean phase on day 236. Retain soil 7778, original climate and management history through the cut, PMET and groundwater files, empty UI/TC sidecars and hourly water balance. A second run raises only the soybean cutter by 0.10 m. Both replay from year 1/day 1.

The production trace records identical entering soybean canopy height (0.803597808 m) and shoot mass (0.529293001 kg/m²). Both cutters are below the canopy. The routine’s removal equation gives `shoot_mass * (canopy_height - crop_cut_height) / canopy_height`. Its mass remaining on the field plus exported dry matter must equal the entering shoot mass, with the retained proportion set by the harvested crop’s cutter.

| Quantity on year 2/day 236 | Original soybean cutter | Raised soybean cutter |
| --- | ---: | ---: |
| Soybean cutter (m) | 0.15200 | 0.25200 |
| Corn cutter read by PTGRA (m) | 0.30404 | 0.30404 |
| Forest silage export (kg/m²) | 0.329035819 | 0.329035819 |
| Export from soybean height (kg/m²) | 0.429177579 | 0.363312162 |

The first cut underreports removal by 0.100141760 kg/m², approximately 1,001 kg/ha. Raising the cutter should reduce removal by 0.065865417 kg/m². Standard yield output rounds the export to 0.329 kg/m² in both runs. The trace records the pre-rounding result. Across all 730 OFE/year/day rows, both runs produced 29.78466969 mm of runoff with zero maximum daily difference at WAT precision. Corrected runoff impact remains unmeasured.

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

## Rust disposition

The vendored management parser recognizes the silage date. The Rust continuous driver rejects this management schedule before simulation. Running the release executable on the same cut deck exits 1 with `unsupported crop growth or management schedule`. There is no Rust yield measurement for this operation.

**Next action.** The hunt stopped at Forest confirmation. On repair authorization, check both cutter-height lookups, the short-canopy fallback and the export/retained-mass balance. Rust silage execution would require a new management path.
