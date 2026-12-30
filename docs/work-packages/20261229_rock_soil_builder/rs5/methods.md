# RS5 methods and replay

30 December 2026 · [Findings](README.md) · [Interactive results](regional.html) · [Soil builder](../package.md)

This is an offline qualification. Use disposable output, a private PostgreSQL copy and the isolated development image. The source projects are read-only. The work package contains the results, including the model inputs' identities. Exact replay requires the local raster, survey and archived deck inventories. No background services, production configuration or public releases need to change.

## Boundaries and identities

| Boundary | Revision or digest |
| --- | --- |
| Forest checkout | e72458464f96b28fd5b7f123855ceb5231b60480 |
| Forest executable | 571a792966e8c44084a06863d1202400db46e3d6898acdacb75d6c37e146f90d, byte-identical to [R10 Forest 0d130a8b](../../20261229_rock_outcrop/r10/results.json) |
| WEPPpy | 5d231baef6e6e3173c6de50e0033a912ec2fbf59 |
| wepppyo3 | 1dfd34937f70ca5393ba573c2532604b01d0bb6f |
| Continental extension | 34b02781be9bc9ba48e2bb98860b3ff21d548f7ef8d465e47858754d9a91f583 |
| Survey service | 4691f8883ff477b4ed2fdf37a746d4d67796e887 |
| October SSURGO projection manifest | 06cca8cb0daaeb5e442ef71f5c4fbc4881fb3156ddf85f2d7e6ea30f824c3c2c |
| Frozen catalog | 99ee47214eb8e3ce83ed6d7132c43a532224247d4b8fe128a81f4a63c3d45c8d |
| CLIGEN fixture | b63800b2508e8d12de19f2d2cb5185458393a43f, paired controls only |

Use the [R7 survey projection](../../20261229_rock_outcrop/r7/README.md), [R9 fixtures](../../20261229_rock_outcrop/r9/README.md), [R10 runtime](../../20261229_rock_outcrop/r10/handoff.md), [R10b extension](../r10ab/README.md) and [GW8 full archive](../../20261228_groundwater/gw8/methods.md). The shell snippets assume the original workspace layout. Start at the Forest root, with [project Python](../../../python.md), Rasterio available in the R0 overlay and release Rust dependencies available locally. Retain Python assertions. Use the receipt hashes if moving the inputs.

```bash
set -eu
export F=$PWD PY=$PWD/.venv/bin/python
export R5=$F/docs/work-packages/20261229_rock_soil_builder/rs5
export U=$(mktemp -d /workdir/scratch/rs5.XXXXXXXX)
export A=/workdir/soil-data-access-r7 Wp=/workdir/wepppy-r7
export S=wepppy/soils/forest_rs
export DB=/workdir/soil-data-access/data/national/extracted/All_SSURGO_10_01_2026.gpkg
export H=/workdir/scratch/r6.B76AKaeQ R=/workdir/scratch/r7.iZ3nR0xP
export Z=/workdir/scratch/r9.Fy8HPmwN I=/workdir/scratch/forest-gw8.cUfVUdSA
export native=/workdir/scratch/r10-install.105c6e0/native
export CE=/wc1/runs/wa/warming-championship BL=/wc1/runs/gr/graceful-ratification
export archive=$I/formal/full exe=$F/target/release/wepp-forest-rs
cp /workdir/scratch/r10ab.175bd632/forest_soils.so "$U"
bash "$R5/compile.sh"
sha256sum "$exe" "$U/forest_soils.so" "$R/data/manifest.json"
PYTHONPATH=/workdir/scratch/cedar-r0.sXcnIQKv/lib "$PY" -B "$R5/footprints.py" "$CE" "$BL" "$U"
bash "$R5/offline.sh" /analysis/catalog.py /probe
test ! -e "$R/pg/postmaster.pid"
cp -a --reflink=auto "$R/pg" "$U/pg"
bash "$R5/serve.sh"
bash "$R5/offline.sh" /analysis/build.py /probe .
bash "$R5/offline.sh" /analysis/build.py /probe repeat
"$PY" -B "$R5/audit.py" "$U" "$exe" "$U"
"$PY" -B "$R5/geometry.py" "$U" "$archive" "$U"
```

[Footprints](footprints.py) joins the hillslope ID raster to the hillslope index, OFE grid and original soil raster by aligned pixel centers. It takes the archived effective management code from the NoDb JSON. The assignment field records that source as land cover. It does not reconstruct earlier manual choices or infer which Armored Bare codes came from screening. Cedar reproduces the independent [R0 footprint counts](../../20261229_rock_outcrop/r0/results/footprints.csv). [Geometry](geometry.py) reads the archived slope files and checks modeled areas against the GW8 pass inventory. Retain the two definitions of area separately.

[Catalog](catalog.py) verifies the entire partition manifest before deriving the project subset. It repeats derivation one key at a time in reverse order. [Survey checks](survey_check.py) compare a single cold 49-key acquisition and a warm reverse-order request against independent read-only GeoPackage queries for every column and against the single-key projections. Shared rows such as legends must agree before deduplication. The HTTP cache uses the R7 client with a distinct catalog digest. This checks the rows, without promoting the older client's policy name as the new deployment contract.

[Build](build.py) uses the existing coverage adapter, Disturbed mapping, lookup and the archived saturation and frost settings. [Audit](audit.py) verifies every index row, file hash, source record, footprint, management identity and fraction, invokes the real Forest reader and checks explicit 7778 export rejection. Verify the recorded [regional hashes](results/region.json). Timings cover generation from the ready key subset through Parquet close. They exclude the national catalog freeze, verification, ZIP and model runs. Resident memory is the cumulative process high-water mark including imports. The first and repeat folders must match byte for byte. The ZIP contents must round-trip, independent of ZIP timestamps.

## Paired project test

Use the isolated WEPPpy worktree and existing test network. [Paired setup](paired.sh) mounts the candidate extension and a [generated test overlay](paired.py) into the development container. It creates disposable Redis and removes its credentials on exit. The test uses the R10 authenticated handler fixtures and substitute test identities. The harness updates the two candidate pins and connects the frozen survey resolver to the offline coverage builder inside the test process. It preserves the real admission checks, Forest and CLIGEN roles, NoDb, publication, report, fork and archive code. It replaces R10's expected 61829 refusal with successful builds and an invalid-count refusal. No application files are rewritten.

```bash
bash "$R5/paired.sh"
for ext in man slp; do
  cp "$archive/Rule/hills/p434.$ext" "$U/BL434.$ext"
  cp "$archive/Map/hills/p793.$ext" "$U/CE793.$ext"
done
mkdir "$U/cold"
(cd "$U/finaltmp" && cp -a --parents wt-*/test_recipe0/r10-copy-0 "$U/cold")
bash "$R5/cold.sh" run
bash "$R5/cold.sh" check
"$PY" -B "$R5/controls.py" "$U" "$U"
```

[Cold restart](restart.py) opens the restored daily gridMET fork in a separate process with an empty private Redis. It verifies the previous report and regenerates it from the survey with the actual continental catalog. It then stages Cedar 793 and Blackwood 434 in turn as hill 1, keeping their real slope, management and raster mixtures. Weather, network geometry and the 2019–2020 dates remain those of the small R10 fixture. A second process verifies the last mixed generation. These are interoperability checks. The full scientific runs use the archived histories below.

[Control audit](controls.py) rehashes every recorded output, staged file, pass and soil, compares actual reports with Parquet totals and checks the prior climate, soil, HBP, gauge and complete model output digests. Generation IDs, timing and archive names can vary. The [25 checked records](results/controls.csv) include six original cases, three cached ERA5-Land replacements, seven daily and seven hourly material or edit cases, and two mixed hills.

## Scientific experiment

[Selection and staging](trials.py) reads the archived terrain, survey mixtures and source profiles before inspecting trial outcomes. Compute hill depth as the pixel-area mean of selected mineral depths capped at Forest's 1,800 mm limit. Rock occupies a separate fraction. Select all-forest or all-shrub hills with positive exposure and compare depths ≤400 mm against ≥800 mm. Match single OFEs with single OFEs and multiple with multiple. Greedily take up to four disjoint pairs per cover in increasing order of

```text
distance² = (Δ slope / 0.10)² + (Δ elevation / 100 m)²
          + log₂(length ratio)² + 2 − 2 cos(Δ aspect)
```

These are descriptive matching scales. They give equal cost to a ten percentage point slope difference, a 100 m elevation difference, a doubling of length and a 60° aspect difference. There was no eligible deep shrub match. Weather varies across sites. Attribution uses within-hill changes only.

After observing sparse delivery in the matched group, add the first six Blackwood hills of depth ≤400 mm and length <200 m by descending sum of archived H.ebe Sed.Del. This is an enrichment screen on unit-width delivery, not an estimate of basin contribution. [Timing](timing.py) reproduces the ranking. Also retain Blackwood 330 and 547 for mixed Armored Bare assignments and Cedar 149 and 793 for downstream transitions. [Sites and pairs](results/sites.csv) preserve depth, rock fraction, area, slope, length, aspect, elevation and distance.

```bash
"$PY" -B "$R5/trials.py" "$U" "$archive" "$exe" 24
"$PY" -B "$R5/analysis.py" "$U" "$archive" "$U"
"$PY" -B "$R5/ratio.py" "$U" "$archive" "$exe"
"$PY" -B "$R5/analysis.py" "$U/ratio25" "$archive" "$U/ratio25"
"$PY" -B "$R5/timing.py" "$U" "$archive" "$U"
```

Allow substantial time on long wet slopes. Each command uses one worker per hill, with up to 24 hills running simultaneously. The original matched and transition jobs used 24 slots. The additional six-site and [ratio 25](ratio.py) groups used 18 each. The latter uses the YAML preparation settings for upper and lower ratios, after verifying all horizons in those six archived Blackwood decks had ratio 25 and their new profiles had ratio 10.

The three variants share all files except the soil document. No new rainfall adjustment, groundwater fit or management edits enter the histories. Rerun every day from January 1980, with no warm-up removal. The archived GW8 Rule and Map references use their own historical soil documents. Verify each archived HBP digest against its inventory.

- **All mineral** sets exposed area to zero, holding the new profiles and specialization fixed.
- **Hydraulics only** uses actual exposure and divides the two specialized erodibilities by mineral fraction before Forest multiplies by that fraction. This diagnostic cancels the direct area factor on the fresh source. Changes in hydrology, runon, frost, transport capacity and associated erosion adjustments can remain. No fully exposed OFE enters this contrast.
- **Candidate** is the unchanged regional output. Comparing it with the hydraulic diagnostic tests the direct fresh-source reduction and its consequences for transport and deposition on exactly the same hydraulic history.

[Analysis](analysis.py) checks the final adjusted Ki and Kr on every H.element row against the intended ratio. Only use hydraulics-only contrasts that pass this check. If one fails, keep the failed values under the arm name `rejected` in the CSVs and record the discrepancy separately. It compares water, soil and peak Parquet bytes on accepted contrasts. On the rejected contrasts only the Ki adjustment column in H.soil differs. Check all remaining soil columns, the full water and peak files and every HBP water interval. [HBP decoding](flux.rs) checks daily lateral, tile and recharge volumes, event presence, surface volume, hourly peak, all 24 hourly values and all 144 ten-minute water volumes exactly. The stored HBP peak is the largest hourly mean. Convert m³ to mm with modeled plane area. Export is the sum of the hourly sediment masses. Convert kg to t/ha by multiplying by ten and dividing by m². Deposition counts settling within a hill. Gross minus deposition minus export is a diagnostic of retained stock and finite precision. Runon sums internal receiving volumes, which can count a parcel at more than one boundary. Never add runon to basin delivery.

**Why reject two diagnostic arms?** Initial Ki and Kr enter the [consolidation formulas](../../../../third_party/openwepp/erosion/erosion_adjustments.rs) before Forest applies the area factor. Changing Ki can change the consolidation ratio and the final adjustment, particularly near the adjustment floor. On Blackwood 330, OFE 2, 1 January 1980, the mineral fraction was 0.09. Adjusted Ki in the candidate was 0.00114725 in H.element reporting units. Scaling the diagnostic's 0.012 by 0.09 gives 0.00108000. On 547 the corresponding value was 0.00125935 versus 0.00108000. These are limitations of the input substitution. Neither comparison establishes a defect in the production adjustment. Retain the untouched candidate and all-mineral comparisons. The [diagnostic failures](results/rejected.csv) give the first disagreement and maximum difference.

Compare [daily observed discharge](../../20261228_groundwater/gw8/results/daily.csv) and [suspended load](../../20261228_groundwater/gw8/results/loads.csv) only on the 3,925 common dates in 1982–1992. Retain the 322 discharge estimates and ties at the 95th percentile. For each quantity compute the fraction of each series on the same observed high days. Sampled hills contribute summed surface volume or exported mass before channel routing. There is no lag optimization or substitution for missing sites.

[Report generator](report.py) reads the checked tables under results. To regenerate after comparing the CSVs and hashes, run it with the project Python. [Browser checks](browser.cjs) take standalone and Pages URLs. Use Playwright with Chromium. The [viewer instructions](../../20261223_pages_viewer/package.md) describe the site build. No blocking test or release gate was added.
