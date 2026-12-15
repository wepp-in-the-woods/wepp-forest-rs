# Versioned TOML run files

**Implemented and verified on Linux, 15 December 2026.** The current WEPP-Forest Rust executable reads TOML v1. Use the [hillslope](../../run-files/v1/hillslope.md) and [watershed](../../run-files/v1/watershed.md) specifications and the [connected example](../../run-files/v1/README.md). No release was published.

## Decisions and scope

The intake design follows `docs/contracts/openwepp-{hillslope,watershed}-runfile-contract.md` and the runner at openWEPP `ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2`. Forest has separate schema names, explicit water balance, native physical input files and HBP routing. The [reader](../../../src/runfile.rs) checks role, units, IDs, parameters, report names and unknown keys. Pass references may appear in any order. A batch uses the run-file IDs and optional passes. Explicit ID and stdout commands remain available for comparisons.

The [offline converter](../../../tools/convert_run.py) stages old continuous controls for comparison tools. Positional parsing is absent from the model. The [Blackwood calibration harness](../20261215_channel_sediment_storage/calibration/README.md) now records trial coefficients and report names in TOML. Historical instrumented experiments remain tied to the source revisions in their reports. The numerical routines, 99.1 channel inputs, HBP event layouts and interchange schemas are unchanged. Pass headers use the canonical `H<ID>.hbp` label in place of a historical prompt string. A different label changes header bytes.

Both `[inputs.channel_sediment]` coefficients default to one. Neither reporting nor the presence of an old file selects a process. The optional CSVs are staged with Parquet or written beside text output. A request for interval-only settings on a daily route fails clearly.

## Acceptance evidence

Compared the release build at parent `1cd46bb549d5e50b71865ca8a0aadc9ae3f47d0f` (SHA-256 `5cca5fd00b83803810ab11993c3467d2d7965b90cb7357f614796d881f43ea88`) with the TOML development build (`33121cb13558be1495f8ab34ebe07b8705b5df2c393fb60d5be6da75ee64b608`). The baseline is the same Rust model prior to the input change. The acceptance criterion is identical physical results with equal forcing and options.

- **Connected storm.** Replayed 365 days from day one. Matched the HBP with equal header labels, 19 Parquet tables, manifest, three standard text outputs and all three CSVs byte for byte. The ledgers contain 365 budgets, 3,650 storage rows and 52,560 intervals. Day 1 and full-year totals in kg are 16,324.685988 hillslope input, 2.869078 fresh detachment, 18.391479 released, 9,903.052353 deposited and 6,442.894192 exported. The largest daily sediment budget residual is 0 kg at reported precision. Both builds report day 1 volume 4,353.637 m³, peak 0.93346936 m³/s and **water residual −279.3505859375 m³**. The residual merits separate MC4 investigation. File parity does not establish water closure.
- **Blackwood.** Used the archived forest-assignment project at `/workdir/forevent.KSbzKoLP/wscompare/outcrop/armoring/black` with its unscaled climate, unit exchange defaults, 586 existing passes, 306 channels and eight workers. The replay covers 1 January 1980 through 31 December 1992. The independent P1 rerun matched all 4,749 daily CSV records, including full-period surface runoff 204.4115927 mm and lateral flow 3,146.89861755 mm at printed precision. The two full pass-boundary streams have SHA-256 `6e1434a6e989f98fd05a80d5ee9268ae6cb04030c1da5ef904207d53f2dcc7b2`. All 14 watershed Parquet tables including outlet timing and the manifest matched byte for byte. This compares routing with shared passes. It does not repeat the calibration sweep.
- **Archive and tools.** Verified all 1,674 original hillslope input manifests. Rendered and parsed TOML for 1,674 hillslope and 13 watershed controls, including seven with older master-pass prompts. This checks conversion syntax only. Also routed the three-hill M4 sediment fixture and four-hill daily scale fixture. Combined furrow P2 matched all 365 daily CSV rows across the two executables.
- **Packaging.** Staged two executable copies and test-only sidecars with [the generator](../../../tools/release_sidecars.py). Ran the storm using the two roles. The WEPPpy `read_binary_capabilities` reader at `e5da0e331c2f545ba8f883e4d42e3e86827478f3` accepted the pair and returned the expected existing Boolean features. The [packaging test](../../../tools/test_run_files.py) checks the hashes, roles, schema names and integer version. These tests do not exercise a WEPPpy TOML launcher.
- **Regression suite.** 455 Rust tests passed with three existing external-fixture checks ignored. All 13 Python tool tests passed. [Focused tests](../../../tests/run_files.rs) cover omitted and independent reports, identical routing with stale sidecars, duplicate IDs, unrecognized schemas, invalid keys, coefficient bounds, no-clobber publication and rejection of daily interval requests.

| Blackwood outlet, element 892 | Parent | TOML v1 | Largest absolute daily change |
| --- | ---: | ---: | ---: |
| Combined discharge volume, full period (m³) | 304,801,322.869202 | 304,801,322.869202 | 0 |
| Maximum daily peak (m³/s) | 55.230258942 | 55.230258942 | 0 |
| Sediment export, full period (kg) | 2,648,491.428209 | 2,648,491.428209 | 0 |

The totals sum the double-precision `ebe_pw0.parquet` columns by day. The [comparison script](compare.sh) hashes the sorted inputs and interchange files with relative paths. The 598-line input manifest hash was `37f48fe878e2e0ff8478e7cfddf28cd0fb4098b7eda6d0d1b5245aebae8372d1`. The output manifest hash was `2e425ef0e7f453ff372060f3625cdbe25a840d262be220f9de1c098105e5ce96`.

## Reproduce

Run from the checkout root. Set `BLACKWOOD` to the project above or omit the final argument for the self-contained storm check. Use a scratch volume with room for both Cargo builds and the transposed pass histories.

```sh
cargo test --workspace --locked
cargo build --release --locked
python3 -m unittest discover -s tools -p 'test_*.py'
python3 tools/stage_hillslope.py
work=$(mktemp -d)
mkdir "$work/parent"
git archive 1cd46bb5 Cargo.toml Cargo.lock src third_party examples | tar -xC "$work/parent"
(cd "$work/parent" && cargo build --release --locked)
bash docs/work-packages/20261215_toml_run_files/compare.sh \
  "$work/parent/target/release/wepp-forest-rs" "$work/check" "$BLACKWOOD"
```

## Next action

Integrate the [release dispatch rules](../../run-files/v1/README.md#release-metadata-and-wepppy) into WEPPpy. Validate the new soil-path lookup, role-specific argument lists and old-release behavior together. Test the packaged pair on each release target. This package leaves the Fortran executables, previous sidecars and production launcher untouched.
