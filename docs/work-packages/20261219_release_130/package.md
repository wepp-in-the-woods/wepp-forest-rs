# WEPP-Forest 1.3.0 qualification

**Native checks complete · December 19, 2026 UTC.** See the [report review](../../release-notes/wepp_forest_rs_261219/publication-review.md) and [operator notes](../../../release/wepp_forest_rs_261219_release_notes.md). After approval verify the final archives on each native host and check the consuming worker separately. WEPPpy pollutant inputs and reporting remain deferred.

## Release identity

The build combines main at `09e1354` with the complete pollutant branch through `48717f9`. The superseded preparation for a fix alone did not produce a release. The [native workflow](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/50515603744) used `build/1.3.0` at `e4f806c7d790bd99fc71e43e85ade665824242ae`. Use tag `wepp_forest_rs_261219-1.3.0` and verify the [role digests](../../release-notes/wepp_forest_rs_261219/binaries.sha256). The [1.2.2 baseline](../20261218_release_122/package.md) remains separate.

## Checks

Run the following at the tested source. Use the downloaded Linux roles for the final two exercises. The replay needs PyArrow, GNU time and the Forest tile fixture.

```bash
cargo test --workspace --locked
cargo build --release --locked
WEPP_FOREST_TEST_BIN="$PWD/target/release/wepp-forest-rs" python3 -m unittest discover -s tools
gh run download 50515603744 --pattern 'candidate-*' --dir target/native
python3 tools/compare_candidates.py target/native
```

All three targets passed 595 Rust tests with four external cases ignored. The Linux tools job ran 43 tests with one skip. Local tools passed all 44 with the additional abstract test. Workspace packaging and the Cargo publication dry run passed. Each pair matched its archive metadata, licenses, dependencies and role checksums. Maximum differences were zero in the daily, water, events and budget comparisons. These checks reuse the [original storm and batch studies](../20261218_release_122/package.md) for historical context only.

1. Follow the [hill 77 procedure](../20261213_hillslope_support/p77.md) with a clean copy of the 179 original hillslope controls and the downloaded Linux hill role. The 1980–2020 batch published 2,680,704 daily rows with zero failures. Recursive file comparison with the corrected development replay found no differences. H77 matched the recorded SHA-256. A complete earlier history is unavailable after the stop.
2. In a scratch copy of [the replay](../20261219_pollutants/replay.py) alongside the original, replace `pair = package(root)` with the two absolute extracted paths as a list of Python Path objects, watershed first. Supply `--baseline` with the 1.2.2 watershed executable and `--forest` with the Forest checkout. The unconfigured example matched 1.2.2 byte for byte. Panels of 1, 2, 50 and 100 gave pass sizes of 34,866, 34,923, 38,051 and 41,301 bytes against 34,820 without a panel. Schema, delivery, two-year carryover, groundwater threshold and tile checks passed. These sizes depend on the example. The model allocates by panel size.
3. Use the [HBP reader evidence](../20261219_hbp23/package.md) for interval layout, old-format checks and supported consumers. Existing WEPPpy controls continue to select ordinary passes.
