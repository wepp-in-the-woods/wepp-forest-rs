# WEPP-Forest 1.2.2 qualification

**December 19, 2026 UTC.** Native qualification complete. See the [report review](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/e04d156c2353b7eb943e2d730803d5da6f7d95e7/docs/release-notes/wepp_forest_rs_261219/publication-review.md), [operator notes](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/e04d156c2353b7eb943e2d730803d5da6f7d95e7/release/wepp_forest_rs_261219_release_notes.md) and [release downloads](https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/tag/wepp_forest_rs_261219-1.2.2). Check storage, worker count and recovery in the intended launcher before deployment.

## Identity and native checks

Remote HEAD resolved to `main` at `8421183b509bdb74d1dbb4e8153399933501d98c`. The tested source on `build/1.2.2` is `a6e5f514ef63502ba711d154a00c0fca5aede3aa`. The [1.2.1 tag and assets](https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/tag/wepp_forest_rs_261219) remain at `5caef8c1a6fa13eed8de04fd29de578a890eb79a`. The reissue keeps 261219 in both role names and sidecars. Use Git tag `wepp_forest_rs_261219-1.2.2` for 1.2.2. Only the executable package changed version.

[Native builds 50457721015](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/50457721015) used Rust 1.92.0. Each platform passed 588 tests and ignored four external histories. Both roles reported the expected version and capabilities. Linux verified glibc through 2.35. The Linux Python run completed 47 tests with one tooling skip. Formatting, packaging and publication dry run succeeded for the workspace.

```bash
cargo fmt --all -- --check
cargo test --workspace --locked --no-fail-fast --target "$TARGET"
cargo build --release --locked --target "$TARGET"
cargo package --workspace --locked
cargo publish --workspace --locked --dry-run
gh run download 50457721015 --pattern 'candidate-*' --dir target/native
python3 tools/compare_candidates.py target/native
```

The [archive digests](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/e04d156c2353b7eb943e2d730803d5da6f7d95e7/docs/release-notes/wepp_forest_rs_261219/archive-sha256.txt) cover the original candidates. Extraction verified all six [executable digests](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/e04d156c2353b7eb943e2d730803d5da6f7d95e7/docs/release-notes/wepp_forest_rs_261219/binaries.sha256), role metadata, feature declarations, notices and license material including bincode and unty. All compared fields agreed across targets for 1,095 hillslope records and 365 daily watershed water, sediment budget and event records. The first-day water residual was +0.000187397 m³. The largest absolute daily sediment residual was below 10⁻¹¹ kg.

Local checks included `cargo test --workspace --locked`, `cargo build --release --locked` and `cffconvert --validate`. Run `WEPP_FOREST_TEST_BIN="$PWD/target/release/wepp-forest-rs" python3 -m unittest discover -s tools` at the Git checkout root. Five subhourly tests invoke `git archive` and failed when first run inside a nested source export without its own Git history. All 47 passed from the checkout.

## Linux release replay

Verified the original 1.2.1 downloads against SHA256SUMS. For each version, use a fresh copy of the source examples and fixtures. Set HILL and FULL to the corresponding absolute paths of the extracted executables. These commands ran the complete Grand Lake year through standalone reporting.

```bash
cd examples/run-files
"$HILL" hillslopes output p1.run.toml
"$FULL" watershed pw0.run.toml output
"$FULL" totalwatsed3 output
(cd output && find . -type f | LC_ALL=C sort | xargs sha256sum) > inventory
sha256sum inventory
```

The 28 files matched byte for byte. The inventory digest was `03115be6361d0d3939272cc89d7fdc7df19bbe4bfdcf720281a0a2bac00681c7`. The two executables also emitted identical `capabilities --json`.
The [GitHub source export](https://github.com/wepp-in-the-woods/wepp-forest-rs/archive/a6e5f514ef63502ba711d154a00c0fca5aede3aa.tar.gz) downloaded on December 19 UTC had SHA-256 `3369f9bfa398b10043e8245881d44d7b9c6f18ec7327e7fef7e48de85beea084`. The extracted sources matched the local Git export. Rebuilding with `cargo build --release --locked` reproduced all 28 outputs.

The [timing study](../20261218_hillslope_batch_performance/package.md) used `ed4c477` and `8ca81f8`. The latter and the 1.2.2 build have identical `src/` trees. For an independent output check, run the downloaded Linux hillslope executable on the private copies from the [study procedure](../20261218_hillslope_batch_performance/methods.md). Start each history at day one. Keep the prepared inputs and parent and revised output inventories in the same scratch root. Use a new trial name for each repetition.

```bash
bench=docs/work-packages/20261218_hillslope_batch_performance/bench.py
taskset -c 0-15 python3 -B "$bench" "$w" release122-full full "$HILL" 16 159
taskset -c 0-15 python3 -B "$bench" "$w" release122-long long "$HILL" 16 17
for deck in full long; do
    cmp "$w/release122-$deck/outputs.json" "$w/parent-${deck}16/outputs.json"
    cmp "$w/release122-$deck/outputs.json" "$w/c-${deck}16/outputs.json"
    sha256sum "$w/release122-$deck/outputs.json"
done
```

| Hills × years | Files | SHA-256 of output inventory |
| --- | ---: | --- |
| 159 × 100 | 169 | `e737d085012ab318a37347c90857016638bbc95e351f6c96d889923d3c20c3d9` |
| 17 × 1,000 | 27 | `c8892cec102972a241027a012375341a5409f7c9c841e4f7d966d4c87ad355a1` |

Both inventories matched the parent and revised runs exactly. The release checks took 95.93 and 161.44 seconds, respectively. The timing ratios in the report belong to the earlier paired study. The separate 1.2.0 versus 1.2.1 watershed comparisons retain their original inputs, binaries and conclusions.

## Distribution scope

The release request covers the GitHub reissue and delegates report approval. The [distribution plan](../../software-management.md) still records separate award, preservation and reporting work. No DOI is claimed. Registry upload, WEPPpy handoff and deployment remain separate.
