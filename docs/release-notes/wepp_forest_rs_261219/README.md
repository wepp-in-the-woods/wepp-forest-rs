# WEPP-Forest 1.3.0 scientific report

[Read approved revision 1.2 (PDF)](wepp_forest_rs_261219_release-notes-r1.2.pdf) · [Operator notes](../../../release/wepp_forest_rs_261219_release_notes.md) · [Qualification](../../work-packages/20261219_release_130/package.md) · [Review](publication-review.md)

Revision 1.2 covers the hill 77 sediment correction on page 16 and optional pollutant delivery on page 17. The [earlier PDF](wepp_forest_rs_261219_release-notes-r1.1.pdf) and [frozen revision 1.1 records](https://github.com/wepp-in-the-woods/wepp-forest-rs/tree/e04d156c2353b7eb943e2d730803d5da6f7d95e7/docs/release-notes/wepp_forest_rs_261219) identify 1.2.2.

Revision 1.1 adds the performance study on page 15 and guidance on staging space and progress on pages 16–17. The [1.2.2 release](https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/tag/wepp_forest_rs_261219-1.2.2) keeps the same executable names as [1.2.1](https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/tag/wepp_forest_rs_261219). Check the sidecars and package version before use.

[Revision 1.0](wepp_forest_rs_261219_release-notes-r1.0.pdf) and its [frozen source, review and manifest](https://github.com/wepp-in-the-woods/wepp-forest-rs/tree/ed4c4779eb63c1e8ded61b7debd0d4f094f7741d/docs/release-notes/wepp_forest_rs_261219) document 1.2.1. Its numerical studies and figures retain their original baselines. The [batch trials](../../work-packages/20261218_hillslope_batch_performance/methods.md) and [release replay](../../work-packages/20261218_release_122/package.md) describe the separate performance comparison.

Start on page 2 for study implications. Pages 4–5 distinguish three ways of describing a peak. Pages 12–15 compare measured plot response and simulated watershed outcomes. For migration and rollback see pages 18–19.

## Evidence

The [change register](change-register.csv) covers all commits after 1.2.0 through the 1.3.0 build, including integration commits. The [manifest](publication-manifest.json), [archive checksums](archive-sha256.txt) and [role digests](binaries.sha256) identify the candidates. The role digest paths assume a flat directory per target. The archive adds the dated top-level directory.

- [Grand Lake](grand.csv) and [Blackwood](blackwood.csv) report the first largest absolute daily difference and the signed change (1.2.1 minus 1.2.0). Use period sums for volumes and dry mass, maxima for peak discharge and cumulative changes for bed and suspension. The comparisons use 12 significant digits.
- [First two hours](storm.csv) gives ten-minute mean discharge in m³/s by interval end in seconds after midnight. Columns ending in 120 and 121 identify the two builds. [Calendar years](annual.csv) gives simulated outlet volume, maximum discharge and dry sediment export for the complete Blackwood pair.
- [Figure source](figure.py) draws the two release comparisons and three process figures. The latter use the stated stress equation, [grade sensitivity](../../work-packages/20261218_channel_routing_minimum/package.md) and [analytical wave comparison](../../work-packages/20261218_short_storm_peaks/package.md). The field comparison uses the [wet-plot analysis](../../work-packages/20261218_short_storm_peaks/field-and-spacing.md).

## Repeat the public example

Use a clean 1.2.1 source tree. Supply absolute paths to the four extracted Linux role files in the variables below. Check the [earlier](../wepp_forest_rs_261218/publication-manifest.json) and [1.2.1](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/ed4c4779eb63c1e8ded61b7debd0d4f094f7741d/docs/release-notes/wepp_forest_rs_261219/publication-manifest.json) digests. Use Python with pandas, PyArrow, NumPy and Matplotlib. The script writes the comparison tables into this report directory. Work in a scratch copy to preserve the approved files.

```bash
set -eu
report=docs/release-notes/wepp_forest_rs_261219
work=$(mktemp -d)
cargo build --release --locked
rustc --edition=2024 docs/work-packages/20261218_hydrograph_routing/decode.rs \
    -L dependency=target/release/deps \
    --extern openwepp_input_contract="$(find target/release/deps -name 'libwepp_forest_input_contract-*.rlib' -print -quit)" \
    -o "$work/decode"
for version in old new; do
    hill=$HILL120
    full=$FULL120
    if [ "$version" = new ]; then hill=$HILL121; full=$FULL121; fi
    root=$work/$version
    mkdir -p "$root/examples" "$root/tests/fixtures"
    cp -r examples/run-files examples/delicate-game "$root/examples/"
    cp -r tests/fixtures/channel-runon "$root/tests/fixtures/"
    (
        cd "$root/examples/run-files"
        "$hill" hillslopes output p1.run.toml
        "$full" watershed pw0.run.toml output
        "$work/decode" output/H1.hbp > output/bins.csv
        if [ "$version" = new ]; then "$full" totalwatsed3 output; fi
    )
done
python3 "$report/compare.py" "$work"
```

The optional Blackwood study requires the [archived input manifest](../../work-packages/20261217_default_r3/package.md#reproduce-manually). Use the archived runs directory as `$ARCHIVE/runs`. Do not copy passes. Use a fresh destination for each pair. Keep this manual study outside automated checks.

```bash
(cd "$ARCHIVE" && sha256sum --quiet -c SHA256SUMS)
for version in old new; do
    root=$work/bw-$version
    mkdir "$root"
    cp -r "$ARCHIVE/runs" "$root/runs"
    if [ "$version" = old ]; then
        "$HILL120" hillslopes "$root/output" "$root"/runs/p[0-9]*.run.toml
        full=$FULL120
    else
        "$HILL121" hillslopes "$root/output" "$root"/runs/p[0-9]*.run.toml --threads 8
        full=$FULL121
    fi
    "$full" watershed "$root/runs/pw0.run.toml" "$root/reports" --threads 6
done
python3 "$report/compare.py" "$work" --blackwood
```

## Render

The committed CSV files suffice to draw all figures. Run `python3 figure.py` here and follow the [report build instructions](../README.md#check-the-report). To verify the frozen files without regenerating them, run `sha256sum -c inputs.sha256` and `sha256sum -c SHA256SUMS` here. Approval and distribution remain separate.
