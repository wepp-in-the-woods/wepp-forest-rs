# Reproducing the 1.0.0 follow-up

[Results and decisions](package.md) · [Historical inputs and methods](../../release-notes/wepp_forest_rs_261215/planning/pre-draft/methods.md) · [Basin staging](../20261216_blackwood_cedar_110/replay.md)

## Versions and checks

Use Linux x86-64 with the locked Cargo dependencies. Compare the parent `224205b28455733a20e810ca1260449b3e9f5e8d` and corrected Rust `7a6beff9ce8493c362c76f8b3fc2ff6589422762` in separate worktrees. The historical Rust binary is `122577e229dd88acdc4f02e86d008949a79e5936`. Native references use Forest 261210 WQbeta6 revision 2 (`db053dbdf7e879cd65383f07b7a8d2dee46d3253` for the source comparison). Verify the Linux binaries against the [archived hashes](../../release-notes/wepp_forest_rs_261215/planning/pre-draft/basins.py).

From the corrected root the following checks gave 568 Rust passes, four ignored and 39 Python passes.

```sh
cargo fmt --all -- --check
cargo test --workspace --locked
cargo build --release --locked
WEPP_FOREST_TEST_BIN="$PWD/target/release/wepp-forest-rs" python3 -B -m unittest discover -s tools
```

For focused checks run `cargo test --locked --test run_files cropland_height`, `cargo test --locked --lib hourly_withdrawal` and `cargo test --locked --lib cedar_298`. Before the fixes the input test accepted −1 m, the soil test left −0.0001 m, and the two 1993 tests missed the rate zero and stopped at the five-class supply guard.

All large replays below are manual. Work on private input copies in scratch. The local comparison panel was `/workdir/wfr100-pre-roger/hill`. The [panel inventory](../../release-notes/wepp_forest_rs_261215/planning/pre-draft/data/panel.csv) and [staging script](../../release-notes/wepp_forest_rs_261215/planning/pre-draft/hills.py) identify the inputs. Use each nonzero matched row. Keep its soil version, flags, balance mode and sidecars. Remove inherited WEPP settings. For WQ rows use `WEPP_WQ_CONFIG` with the named configuration and a fresh `WEPP_WQ_BUDGET_FILE`.

Run `wepp-forest-rs run <name>.run.toml` from each copied Rust runs directory. Compare daily CSV bytes and then join changed rows by OFE, starting calendar year plus simulation year minus one, and Julian day. For each affected OFE report the signed change at maximum absolute difference and both full-period sums. The CSV summaries retain up to 12 significant digits. Rust exports dry kg/m as round-trip decimal. The beta column uses the native ELEMENT value with 0.001 kg/m precision on the same date, blank when absent. The 168 hourly and 19 daily cases are independent of the manual 240-control peak study.

## Height and water

Follow [crop_height.py](../../release-notes/wepp_forest_rs_261215/planning/pre-draft/crop_height.py) for the three edits of field eight on line 24 of Palouse barley `p2.man`. Use the current binaries separately from the historical assertions. Collect the actual daily row count and status. Check the valid control again with `--output harvest`. Parent and revised runoff differ by 0 mm on every valid day.

For reachability use the logging point in [withdrawal_check.py](../../release-notes/wepp_forest_rs_261215/planning/pre-draft/withdrawal_check.py) on a scratch export of the parent. Count negative hourly arguments just before the hillside `column.percolate(hour_input)` call. Compare daily output hashes with the revised executable. The two input and water changes alone preserved all 168 hashes.

For the direct comparison extract lines 531–567 of `src/watbal_hourly.for` from Forest `db053dbdf` into a fixed-form driver, close the negative-input branch and compile with `gfortran -ffixed-line-length-none -fcheck=all`. Use three REAL liquid stocks [0.0001, 0.001, 0] m, layer thicknesses [0.1, 0.1, 0.2] m, cumulative depths [0.1, 0.2, 0.4] m and 0.2 m tillage depth. Set XFIN to negative REAL demand in mm divided by 1000. Preserve the routine's double precision allocation. For 0.1, 0.2, 0.4 and 1.1 mm the exact printed stock pairs are in the [regression](../../../src/continuous/soil.rs). Both implementations reject 1.2 mm. The 1.1 mm test retains 5.09 × 10⁻⁸ mm because of single-precision input rounding. A separate exact-stock test checks zero remaining mass.

## Cedar segment and full histories

Use the [refit staging](../../release-notes/wepp_forest_rs_261215/planning/calibration/README.md#stopped-cedar-trial) and `cedar/rock1250_kcb1`, locally under `/workdir/bc100-draft04/runs`. Input digest `ec8a34caad59c33c7a7f2a8c1e68fcaec766b95c9237b22b069817f0ff17cee4`. Keep the hourly 7778 frost-enabled deck, −2 °C rain threshold, 100 and 250 kg/m³ snow densities, and the 1980–2003 period. From its runs directory use each executable with `write-pass p298.run.toml 298 --forest-sources` and `run p298.run.toml --trace 14 341`. The current pass before and after the repair has SHA-256 `85bdab2913342858012fe290383175a62f162c11c1ad769edcc3b966c98620b7`. Across three OFEs all 8,766 days match, including the sediment totals.

Capture the first failing `DirectWave1ContinuityInputs` and the region arguments at `allocate_classes` in a scratch export of 1.0.0. The production tests restore these inputs. To isolate the effect in the original history, replace only the `wave1_depend` function in that export with its corrected implementation, then rebuild in release mode. The incomplete original run has no comparable full-period total.

The [native driver](cedar.f90) uses the same dimensionless coefficients. Compute the load from capacity minus rate times position divided by phi. Compare to inlet load plus interrill input times distance. Shear remains below critical. A positive excess violates conservation. With `forest` set to a native Forest repository, run from the Rust root. The reference is the remote default branch head checked during this work.

```bash
set -euo pipefail
ref=75d31795e07b82c3b991dbe50c8bbc3a792fe76f
out=$(mktemp -d)
git -C "$forest" show "$ref:src/depend.for" > "$out/depend.for"
git -C "$forest" show "$ref:src/depeqs.for" | sed -n '82,158p' > "$out/rate.for"
gfortran -ffixed-line-length-none -fcheck=all -o "$out/cedar" \
    docs/work-packages/20261217_defects_100/cedar.f90 "$out/depend.for" "$out/rate.for"
"$out/cedar"
"$out/cedar" depend
```

## Nitrogen and gauge samples

Start the Wilke, Indian Head, Pullman stock and Pullman SoilN histories from their first day. Use `--output harvest` with the ledger and `WEPP_WQ_LAYER_FILE`. The [field definitions](../../release-notes/wepp_forest_rs_261215/planning/pre-draft/fields.py) give the dates, the five-date Pullman medians and fractional layer overlap. The four current ledgers matched before and after the deposition fix. The historical field columns come from [fields.csv](../../release-notes/wepp_forest_rs_261215/planning/pre-draft/data/fields.csv). In [nitrogen.csv](nitrogen.csv), pools are closing stocks and fluxes accumulate after August 15 through the indicated date, in kg N/ha. The beta nitrate series uses all ten printed layers.

For the `top` sensitivity run in a scratch copy, change only the terminated crop branch in `src/continuous/wq/reaction.rs` for species index zero on harvest. Add all remaining plant N to `s.soil[0].fresh`, record the same returned flux, clear plant N and skip the usual root and shoot assignment. Leave dry matter, phosphorus, fertilizer and kinetics unchanged. The control returns 27.2414% of plant N to roots. This experiment isolates N placement. It does not reproduce the complete beta chemistry.

For [gauges.csv](gauges.csv) use the archived `old-ref` and `new-ref` outputs in `/workdir/bc110-0df6466/{black,cedar}` and reroute the latter passes with the height and withdrawal fixes. The subsequent hillslope deposition change has no role when reading these saved passes. Use `watershed runs/pw0.run.toml <new-output> --threads 10` with `--forest-sources` only at Cedar. Preserve the [original basin settings and pass layouts](../20261216_blackwood_cedar_110/replay.md#matched-inputs-and-observations). This isolates routing and date selection.

Match daily dates and outlet IDs. Compare [Blackwood](../20261214_blackwood_hydrology/observed.csv) January 1986–September 29, 1992 and [Cedar](../20261214_cedar_calibration/frost/daily.csv) January 1995–September 29, 2003. Multiply observed daily mean m³/s by 86,400. Bias is 100 times the simulated to observed volume ratio minus 100. Use the original KGE with correlation and ratios of standard deviations and means. Remove estimated dates from both sides together. Keep raw volumes. The [Blackwood](../20261214_blackwood_hydrology/package.md) model and gauge cover 26.696 and 29.01 km². [Cedar](../20261214_cedar_calibration/package.md) covers 19.328 and 20.539 km² respectively.
