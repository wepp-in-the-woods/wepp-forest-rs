# Terrain depth and soil water capacity in Cedar and Blackwood

28 December 2026 · D7b analytical experiment · [Interactive report](regolith.html) · [Summary CSV](summary.csv) · [Cedar flood study](../factorial/README.md) · [Work package](../../package.md)

**Keep the existing soil profiles.** The slope and curvature model gives a similar basin mean to the Cedar survey. Its strong local depth contrasts arise partly from the equation itself. Blackwood's apparent storage gain depends on continuing soil properties into material the survey identifies as restrictive. There is no independent depth validation here. This experiment changes no soil file and runs no weather, hydrology, erosion or calibration history.

## One terrain depth per OFE

The primary comparison uses the CESD equation because it distinguishes ridges from hollows. This choice preceded the capacity calculation. It has no demonstrated accuracy advantage here. Average the terrain depths within each overland flow element (OFE), then limit that mean to 1.8 m for comparison with Forest-RS D6. The survey column is the last retained SSURGO horizon bottom, which can be a limit of description. The D6 column is the actual modeled depth.

| Modeled hillslopes | Cedar Creek, OR | Blackwood Creek, CA |
|---|---:|---:|
| Hills / OFEs / survey map units | 864 / 1,904 / 9 | 601 / 2,335 / 28 |
| Area excluding channels, km² | 19.258 | 26.579 |
| Terrain cells / spacing | 192,583 / 10 m | 29,532 / 30 m |
| SSURGO mean, m | 1.589 | 0.749 |
| D6 mean, m | 1.589 | 0.735 |
| Raw CESD mean, m | 1.611 | 1.565 |
| Area-weighted OFE P10 / median / P90, m | 1.227 / 1.603 / 2.008 | 0.731 / 1.540 / 2.407 |
| Area with raw estimate shallower than survey | 46.9% | 14.5% |
| Area with raw estimate over 1.8 m | 26.6% | 34.2% |
| Assigned mean, m | 1.559 | 1.412 |
| Area extended below D6 | 53.1% | 84.3% |

| Modeled water limit, mm | Cedar D6 | Cedar assigned | Blackwood D6 | Blackwood assigned |
|---|---:|---:|---:|---:|
| Wilting point | 93.5 | 92.4 | 43.1 | 58.1 |
| Field capacity | 236.6 | 232.5 | 85.1 | 118.3 |
| Upper limit | 1,014.7 | 995.7 | 432.6 | 795.1 |
| Plant-available | 143.0 | 140.0 | 41.9 | 60.2 |
| Drainable | 778.1 | 763.2 | 347.6 | 676.8 |
| Total above wilting | 921.1 | 903.3 | 389.5 | 737.0 |

Shorter profiles remove 59.2 mm of Cedar drainable capacity. Extending others adds back 44.3 mm. The net change is −14.9 mm (−1.9%, −0.287 million m³). Blackwood loses 24.5 mm and gains 353.7 mm, net +329.2 mm (+94.7%, +8.749 million m³). Neither volume describes empty space on a storm date. That requires the entering liquid and ice stocks, plus information on whether and how rapidly water can reach that space.

## What sets the sign?

Change in drainable capacity relative to D6, in mm averaged over all modeled hillslopes. Each row changes one assignment assumption or equation from the first row.

| Assignment | Cedar | Blackwood |
|---|---:|---:|
| CESD mean per OFE, then limit to 1.8 m | −14.9 | +329.2 |
| Also prohibit extension on profiles with mapped restrictions | −14.9 | −11.1 |
| Full CESD mean, including beyond D6's limit | +12.8 | +404.0 |
| Shorten only, no extension anywhere | −59.2 | −24.5 |
| Limit each pixel to 1.8 m before taking the OFE mean | −282.1 | +153.6 |
| ESD slope only, mean then limit | +56.3 | +453.5 |
| Modified NASD, mean then limit | −732.2 | −302.3 |

**Cedar.** CESD places 53.85% of pixels below 0.5 m. After averaging, just 0.09% of modeled area lies in OFEs with a mean under 0.5 m. Deep cells offset shallow ones. Limiting the deep cells first removes much of that compensation. The difference follows from the nonlinear limit applied to a nearly two-group distribution. It does not establish that half the hillslope is shallow. Test the predicted shallow patches against independent depth transects and their connection to channels, especially where ridges and hollows share an OFE. Match those locations to antecedent wetness and early storm response before invoking this mechanism for October 1994.

**Blackwood.** The survey flags 739 lithic, 1,278 paralithic and 14 densic OFEs, covering 88.83% of modeled area. Extensions on those profiles supply 340.25 mm of the gross gain. The restriction sensitivity prevents extending a flagged profile beyond its existing bottom, while allowing it to shorten. A flag alone cannot fix the precise contact or its permeability. Verify the thickness and drainable porosity of weathered rock before assigning any additional storage. Cedar has no such flags in these source headers. Its separate bed conductivity map supplies no contact depths.

## Equations and scope

[Baum, Bedinger and Tello (2021), REGOLITH, USGS software release](https://doi.org/10.5066/P9U2RDWJ) implements several estimates of mantle thickness for slope stability. We used the [source and example decks at 0a3e2a4f](https://github.com/rogerlew/usgs-regolith/tree/0a3e2a4f4fe06115c167cd59ba8332817777bc1e) (executable banner 1.0.5) with a scratch grid-reader correction described below. The North Charlotte Creek, Oregon coefficients are examples transferred to both basins. No local tuning or smoothing. The scenarios are sensitivities, without probability weights or confidence intervals.

- **CESD and ESD.** From the CESD deck, depth in m is `a exp(−0.01 θ)` for slope θ in degrees. In CESD, a is 0.5 for divergent or zero plan curvature and 3.5 for convergent terrain. ESD holds a at 2 to isolate the curvature term. In `derose.f95`, slopes below 0.1° yield 0.1 m and slopes over 55° yield zero. The routine reuses the minimum depth number as an angle threshold. We preserve that behavior. The CESD sign switch alone gives a sevenfold contrast at identical slope.
- **Modified NASD.** Use the NASD example, area exponent 1, modified mode and no humped production. With elevation gradient g, secant s, upslope cell count A and factor F = 1 − |g|²/tan²(55°), evaluate T = |div(A g / F)|. Depth in m is `0.5 s ln(T / (4 s))`. Negative results become 0.1 m, positive values are capped at 5 m, and skipped cells with negligible T or nonpositive F retain zero. Include the zeros. Exactly 0.1 m accounts for 96.46% of Cedar and 98.21% of Blackwood pixels. Cell count depends on resolution. Reject this parameter transfer as a basis for depth assignment. We excluded the distinct original-mode NSD after a synthetic depth-reference discrepancy in the upstream notebook. These results depend only on the three independently checked equations.
- **Channel cap.** The example limits thickness to 0.5 m for channel alluvium when upstream area exceeds 2 km² and slope exceeds 5.5°. It is a geomorphic assumption. The largest OFE contributing areas here are 43,900 and 85,500 m², so no analyzed pixel qualifies.
- **Terrain.** Use the project DEM with six cells of padding around the positive OFE mask. Central first differences give slope. The plan curvature sign is the sign of `2 zx zy zxy − zxx zy² − zyy zx²` from centered derivatives, with zero on flats. No interpolation between grids. Same shape, spacing and pixel-center assignment are required. Cedar's TOPAZ origin differs by less than half a meter. Use TOPAZ upslope counts directly and subtract the focal cell from Blackwood Whitebox accumulation. Map subcatchment IDs to WEPP hillslopes, then combine with the one-based local OFE ID. All 4,239 keys match. The [terrain table](results/terrain.csv) stores cell counts, raw means and means after limiting each pixel. Use the first archived WAT area per OFE for basin weighting and volumes. Individual raster footprints can differ from modeled plane areas. Pixel percentages count raster cells directly.
- **Storage.** Read the D7b Map and Blackwood profiles with distributed `Column::new` at Forest-RS `ae3db413` in a scratch-only test. Match source keys to unmasked horizon rows in the original soil headers. All model depths equal min(survey bottom, 1,800 mm), including 176 Blackwood profiles with deeper survey descriptions. The [17 distinct profiles](results/profiles.csv) carry thickness in mm and volumetric limits. Sum thickness × fraction for each retained slice, allowing partial cells. Continue only the last modeled cell's fractions below the profile. D6's existing rock adjustment enters wilting point and field capacity. Use its trapped-air-adjusted upper fraction directly. No second rock multiplier. Plant-available water is field capacity minus wilting point. Drainable water is upper limit minus field capacity. The sum is the D6 capacity above wilting. These static calculations preserve existing properties without reinitializing soil, estimating rooting depth or asserting hydraulic access. Multiply mm by area in m² and divide by 1,000 for m³.

### Why the scratch build matters

The caller in `regolith_main.f95` declares `chek_celsiz` as an integer but `ssizgrd.f95` writes an eight-byte real. On GNU Fortran 16.1.0 the threshold read as 2,000,000 changed before normalization to 2.5625 at Cedar and 2.96875 at Blackwood. The stock CESD build returned pixel means of 0.772 and 0.747 m. [Match the caller type](precision.sh) in the scratch archive only. The resulting pixel means are 1.610 and 1.556 m. Exactly 66,720 and 10,046 mapped cells changed. The original overwrite is compiler-dependent. No upstream source was edited in place.

[Terrain checks](terrain.py) evaluate both empirical equations and modified NASD independently in NumPy. Across 666,345 mapped cell calculations the maximum absolute difference was below 0.051 mm, consistent with ASCII precision. The correct threshold is checked in every run. [Capacity checks](report.py) compare layer integration with interpolation of cumulative storage at every profile boundary for each assignment. The two approaches agree. Map cell counts match each OFE. The report embeds all results, includes keyboard selection by hill and OFE, and exports detailed and summary CSVs.

## Replay

From the Forest-RS root with the [project Python environment](../../../../python.md), regenerate the report and all 30 summaries from the committed tables and run-length encoded maps. Each map starts with height and width, followed by one-based OFE row number within the basin and repeat count. Zero marks excluded cells.

```sh
d=docs/work-packages/20261227_subsurface_hydrology/d7b/regolith
r=$(mktemp -d)
.venv/bin/python -B "$d/report.py" "$r"
cmp "$d/summary.csv" "$r/summary.csv"
cmp "$d/regolith.html" "$r/regolith.html"
uv run --offline --no-project --with playwright python -B "$d/browser.py" "$r" "file://$r/regolith.html"
```

For the complete local extraction use the [D7b archives](../methods.md), the two project directories and the pinned USGS clone. A fresh scratch directory receives all builds and terrain outputs.

```sh
r=$(mktemp -d)
c=/wc1/runs/wa/warming-championship
b=/wc1/runs/gr/graceful-ratification
w=/workdir/scratch/forest-d7b-83519a07
mkdir "$r/inputs"
ln -s "$c" "$r/inputs/cedar"
ln -s "$b" "$r/inputs/blackwood"
(cd "$r/inputs" && sha256sum -c "$OLDPWD/$d/inputs.sha256")
bash "$d/build.sh" "$r" /workdir/usgs-regolith "$w"
uv run --offline --locked --isolated --group geo --group analysis python -B "$d/terrain.py" "$r" "$c" "$b"
uv run --offline --locked --isolated --group geo --group analysis python -B "$d/extract.py" "$r" "$c" "$b" "$r/results"
diff -qr "$d/results" "$r/results"
```

The extractor hashes each prepared soil followed by its source files in hill and OFE order, including repeated sources, then hashes the concatenated binary SHA-256 digests. Cedar gives `5c63c15af525d37fb2cd8580d324b3a4f382d22dfbaf0cde28c15aab89e21c9a` and Blackwood gives `5924110d2809b705983ae17a778aadb71b72cfa8a1600403dc3e2b375bf13efd`.
