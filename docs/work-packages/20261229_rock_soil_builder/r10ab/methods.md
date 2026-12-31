# R10b · Reproduce the offline build

[Results](README.md) · [Contract](contract.md) · [R7 projection](../../20261229_rock_outcrop/r7/README.md#reproduce-the-checks)

Use the October 1, 2026 national SSURGO GeoPackage and R7 partitions. The source hash is in [R6 metadata](../../20261229_rock_outcrop/r6/metadata.json). The exact partition manifest SHA-256 is `06cca8cb0daaeb5e442ef71f5c4fbc4881fb3156ddf85f2d7e6ea30f824c3c2c`. Preserve its bytes. Run in ordinary Python mode with assertions enabled. Use the same isolated Linux development image and read-only dependencies as [R10](../../20261229_rock_outcrop/r10/README.md#reproduce-the-checks). Do not replace the installed native library.

## Preparation

From the Forest-RS checkout set `native` to the wepppyo3 source checkout, `data` to the R7 directory containing manifest.json, `gpkg` to the survey file and `baseline` to the qualified RS4 decisions with their checksums. The geometry interpreter uses Shapely 2.0.4 and pyproj. Use an empty scratch directory.

```sh
a=$PWD/docs/work-packages/20261229_rock_soil_builder/r10ab
work=$(mktemp -d)
mkdir "$work/geo"
cargo build --release --locked --lib
rustc --edition=2021 -L dependency=target/release/deps \
  --extern wepp_forest_rs=target/release/libwepp_forest_rs.rlib \
  "$a/read.rs" -o "$work/read"
(cd "$native" && cargo test --locked -p forest_soils &&
 cargo clippy --locked -p forest_soils --all-targets -- -D warnings &&
 cargo build --release --locked -p forest_soils --features extension-module)
cp "$native/target/release/libforest_soils.so" "$work/forest_soils.so"
PYTHONPATH="$work" .venv/bin/python -B "$a/legacy.py" "$data" "$baseline"
"$geo_python" -B "$a/spatial.py" "$gpkg" "$work/geo"
```

[Spatial support](spatial.py) joins every map unit to its survey and polygon count. The denominator uses the 48 contiguous state and DC survey prefixes. National includes all release areas. Survey assignments can cross borders. Reported muacres are inventory values, with blanks excluded from sums and retained in counts. Neither these totals nor the sample tiles represent an administrative land mask. The test cannot measure how much land outside the survey is missing.

For each prefix take the smallest numeric key with geometry and the first vertex of its first polygon. Intersect the original multipolygons with a 300 m square there in CONUS Albers (EPSG 5070). Remove earlier intersections before adding later ones in object ID order. The extra northern tile spans the survey edge. Its uncovered area and any clipping residual outside the existing relative area tolerance go to the unmapped proxy. Two constructed footprints check partial and complete gaps. The remaining nine cases include the original R10 mixture and eight single keys. These deliberately selected examples test boundaries, not prevalence.

## Stage and compare

Inside the isolated WEPPpy runtime, mount the scratch directory at /probe, R7 data read-only at /survey, and this directory read-only at /analysis. Start in the WEPPpy repository. Use Python 3.12 and the existing dependency mounts. The development image can use disposable Redis. The reverse build ran without cache services. Import-time Redis and notification warnings did not affect the local file comparisons.

```sh
export PYTHONPATH=/probe:/workdir/wepppy:/workdir/wepppyo3/release/linux/py312:/workdir/peridot:/workdir/weppcloud-wbt
python /analysis/qualify.py /survey /probe/read /probe/normal --spatial /probe/geo/footprints.json
python /analysis/qualify.py /survey /probe/read /probe/reverse --reverse --spatial /probe/geo/footprints.json
```

[Qualification](qualify.py) loads each catalog once before forking Linux workers. Each unit occupies a separate 1 m² accounting footprint. Groups of at most 16 share a parser call. There is no imposed hydrologic sequence. Use Disturbed OSS evergreen forest 42, land-cover authority, saturation 0.75 and frost enabled for every check. Only the footprint and survey evidence vary. For single-key checks the partition digest identifies the synthetic footprint source. The spatial samples use the footprint file digest.

The WEPPpy coverage adapter stages the original tables, decisions, base, effective specialization and soils.parquet. [The reader](read.rs) calls Forest's release soil_input::read on each effective YAML, checks OFE count and requires empty layers exactly on full exposure. The harness reopens Parquet and matches its base, evidence and effective soil hashes to the files. It retains summary partitions and the mixed examples. Temporary national model files are removed after each successful batch. The checks hash the YAML and evidence bytes and decoded Parquet rows. Different native binary bytes change provenance even for identical science.

Back on the host, compare both runs and produce the inventory. Reversing both donor load order and processing order must preserve all 324 partition summaries and every build digest, including the spatial cases. [Legacy comparison](legacy.py) independently selects the original constructor and compares its 64-key batches to every original RS4 result digest.

```sh
"$geo_python" -B "$a/summarize.py" "$work/geo" "$work/normal" "$work/reverse" "$work/results"
PYTHONPATH="$work" .venv/bin/python -B "$a/audit.py" "$data" "$work/normal" > "$work/signals.json"
cmp "$work/signals.json" "$a/signals.json"
diff -u "$a/inventory.csv" "$work/results/inventory.csv"
diff -u "$a/boundaries.csv" "$work/results/boundaries.csv"
diff -u "$a/results.json" "$work/results/results.json"
```

Use the R10 manual fixture mounts and disposable Redis to repeat the installed controls from WEPPpy. Keep the extension pinned to the R10 release for these tests.

```sh
wctl run-pytest --profile python -- tests/soils/test_forest_coverage.py tests/soils/test_forest_rs.py tests/nodb/test_forest_inputs.py tests/microservices/test_disturbed_oss.py -xq
```

To reconstruct the [61829 evidence bundle](61829.json), run the following from the host. The published JSON expands the three documents for readability and carries their original file hashes in the Parquet row.

```sh
.venv/bin/python -B "$a/example.py" "$work/normal/spatial" > "$work/61829.json"
cmp "$work/61829.json" "$a/61829.json"
```

On 30 December the native suite passed 13 tests and Clippy with warnings denied. The continental module SHA-256 was `34b02781be9bc9ba48e2bb98860b3ff21d548f7ef8d465e47858754d9a91f583`. Keep that separate from the installed release digest in [legacy.py](legacy.py). The initial WEPPpy run recorded changes during testing. A repeat with a fixed checkout passed all 20 tests with six warnings and a valid runtime receipt (`af5fa28b3f724a2e8b68c658cbc63419`). Both runs reproduced the R9 and R10 project audit files. The coverage experiment exercised this change across the entire inventory. No full watershed histories or production release checks were requested.
