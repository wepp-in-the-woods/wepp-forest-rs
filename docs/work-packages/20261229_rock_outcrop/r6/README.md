# R6 · One contract for survey, soil and climate

**29 December 2026 · Reference revision 1 · Ready for R7 implementation**

[Campaign](../package.md) · [Survey and soil rules](soil.md) · [Climate and selection](climate.md) · [Integration manifest](manifest.json) · [Expected decisions](cases.json)

A Forest project must be able to explain which part of a hillslope has soil, which water can enter it, and which weather each calculation received. The data service supplies the survey observations. The native producer decides how to use them. WEPPpy records those decisions and stages the files. Forest resolves management and moves the water.

**Keep the preset unavailable for now.** The pinned CLIGEN and Forest code exchange both climate products. The previous GW8 pair advertises soil YAML v1 only. The current reader rejects the [fractional example](boundary.soil.yaml) and still exports the Cedar v1 control to 7778. The service, native API 2, direct v2 soil path, Builder integration and installed release agreement remain to be built. No default, calibration, installed executable or shared service changed.

## What the checkpoint establishes

| Evidence | Result | Limit |
| --- | --- | --- |
| [Survey response](survey.json) from the [national inventory](../../20261229_rock_soil_builder/rs0/README.md) | 15 map units, 69 components, 155 horizons, 24 restrictions, 1,195 rows across nine tables and one missing key. Independent replay from the same source reproduced both JSON bodies byte for byte. | This is the reference projection. RS2 must compare the actual HTTP response and import. |
| [Donor evidence](../../20261229_rock_soil_builder/rs1/README.md) | Preserve the mapped recipient. Restrict last-resort borrowing to identifiable mineral area and retain a review flag. Even a successful Aschoff repair leaves 30% rubble in 61829. | A national substitute cannot clear unresolved material. RS4 must report coverage and exceptions. |
| [Receiving boundaries](soil.md#forest-reader) | Carry D0 and fixed canopy from [R5](../r5/README.md). Preserve lateral receipt wherever soil exists. Route rejected water once. | R8 must run the fractional and zero-area cases, including frost, restart and erosion. |
| [Climate handoff](weather.json) | Six generated artifacts passed Forest decoding. Across 2,193 paired dates every common column except run ID and generation profile agreed. Each hourly product contains 17,544 temperatures. All six file hashes repeated. | Synthetic reference forcing exercises the interfaces. Real source preparation, terrain sampling and project publication remain open. |
| [Compatibility cases](cases.json) | Six intended combinations and 16 explicit exclusions. Both Forest sidecars advertise the interval recharge 3.0 profile. | The matrix simulates future soil support. Current sidecars cannot enable this preset. |

## Owners and next steps

Use the [manifest](manifest.json) as a reference set. Each owner records its own implementation revision, build and test receipt against these fixtures. Keep the two WEPPpy bases separate until reconciled. Source identities for WEPPpy use Git revisions. The generator sidecar is a test example built around a local debug binary. The GW8 sidecars describe candidates from another Forest revision. Neither constitutes a release authorization.

| Owner | Implementation and acceptance |
| --- | --- |
| [soil-data-access plan](https://github.com/rogerlew/soil-data-access/blob/900a13abced8ad1193a88aca4694f848286a2b94/docs/implementation-plan.md) | R7 / RS2. Adopt the service fixtures in the owning repo before coding. Verify isolated import, v1 compatibility, donor index, bounded requests and national parity. |
| [wepppyo3 Forest soils](https://github.com/wepp-in-the-woods/wepppyo3/tree/9a3b669cb6fda8afb36c900f1d3eba4262f4236c/forest_soils) | R7 / RS3 then [RS4](../../20261229_rock_soil_builder/package.md#sequence-and-review-gates). Share an API 2 result between direct-file and HTTP acquisition. Build every key, report exceptions and review the effects before project integration. |
| [WEPPpy soil package](https://github.com/rogerlew/wepppy/blob/74df7e3d8f42340ac149d0cae5ccb1b2ca3736b6/docs/work-packages/20261226_forest_rs_soils/package.md) | R7–R10 / RS5. Acquire, weight and cache evidence, preserve specialization and NoDb contracts. Verify the decision log, exports and effective inputs. |
| [CLIGEN-RS observed hourly specification](https://github.com/rogerlew/cligen-rs/blob/b63800b2508e8d12de19f2d2cb5185458393a43f/docs/specifications/SPEC-OBSERVED-HOURLY-PARQUET.md) and [WEPPpy CLIGEN plan](https://github.com/rogerlew/wepppy/blob/8ef9d509036927523a30d0d23fdbe23dd554459d/docs/work-packages/20261223_cligen_rs_integration/package.md) | In parallel, qualify a generator release and sidecar. WEPPpy owns ERA5-Land preparation and Climate NoDb. Prove all source, time and spatial combinations through R9–R10. |
| [Forest-RS](../package.md#phase-2--implementation) | R8. Implement v2, test v1 compatibility and [compact in-memory HBP reading](../r4d/README.md). Retain the existing on-disk contract, default annual reads and legacy admissions. R10 needs both soil and climate evidence. |

## Offline replay

From the Forest root, use the [project environment](../../../python.md). The first check needs only Python and this checkout. Run without Python optimization. The full replay needs the pinned input files, local Cargo dependencies and sibling CLIGEN checkout at the revision in the manifest. Use an empty scratch directory.

```sh
set -eu
r=docs/work-packages/20261229_rock_outcrop/r6
p=$PWD/.venv/bin/python
out=$(mktemp -d)
"$p" -B "$r/check.py"

# Use the RS0 verified read-only source. Check the full checksum on a new copy.
db=/workdir/soil-data-access/data/national/extracted/All_SSURGO_10_01_2026.gpkg
"$p" -B "$r/survey.py" "$db" "$out/survey"
cmp "$r/survey.json" "$out/survey/survey.json"
cmp "$r/metadata.json" "$out/survey/metadata.json"

c=/workdir/cligen-rs-observed-hourly
(cd "$c" && cargo build --offline --locked -p cligen --bin cligen --target-dir "$out/producer" -j4)
cargo build --release --locked --offline
rustc --edition=2021 -L dependency=target/release/deps \
  --extern wepp_forest_rs=target/release/libwepp_forest_rs.rlib \
  "$r/reader.rs" -o "$out/read"
"$p" -B "$r/weather.py" "$c" "$out/producer/debug/cligen" "$out/read" "$out/products"
cmp "$r/weather.json" "$out/products/weather.json"
cargo test --offline --locked --lib humidity
target/release/wepp-forest-rs export-soil docs/run-files/v1/cedar.soil.yaml > "$out/control.sol"
sha256sum "$out/control.sol"
if target/release/wepp-forest-rs export-soil "$r/boundary.soil.yaml" > "$out/lossy.sol"; then exit 1; fi
test ! -s "$out/lossy.sol"
```

Compare the v1 export against `control_7778_sha256`. The three focused humidity tests include the actual receiving-day winter routing in both hydrology paths. The [Rust harness](reader.rs) reads every generated product and uses the production phase source for the two analytical witnesses. [weather.py](weather.py) computes the independent reference. Binary hashes identify the exact measured builds, including build paths. Rebuilding elsewhere may change those hashes. Requalify any replacement before publishing. Keep synthetic and deployed inventories separate.
