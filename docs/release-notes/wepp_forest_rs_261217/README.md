# WEPP-Forest 1.1.1 scientific report

**[Approved revision 1.1 (PDF)](wepp_forest_rs_261217_release-notes-r1.1.pdf)** · 2026-12-17 UTC

This report revises the [approved revision 1.0](../wepp_forest_rs_261216/README.md) without replacing it. The [operator summary](../../../release/wepp_forest_rs_261217_release_notes.md) links the [1.1.1 release record](https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/tag/wepp_forest_rs_261217) and matching source. The PDF and manifest preserve the status at report approval. The owner authorized binary distribution separately on 2026-12-17 UTC.

- Page 12 explains the [Cedar hillslope 298 repair](../../work-packages/20261216_blackwood_cedar_110/cedar-298.md) and its independent sediment checks.
- Pages 13–15 cover [calibration headroom](../../work-packages/20261216_blackwood_cedar_110/package.md) with paired scores and two new hydrograph figures. The sensitivity settings remain experimental.

## Reproduce the approved report

Use the [build instructions](../README.md#check-the-report) with the environment below from the checkout root. The plots are tracked. To regenerate the two new figures from their monthly and event data, run the script below with pandas and Matplotlib.

```bash
export SOURCE_DATE_EPOCH=$(git show -s --format=%ct 995f11f)
export FORCE_SOURCE_DATE=1
python3 docs/work-packages/20261216_blackwood_cedar_110/report_plots.py
```

The [review record](publication-review.md) compares the [reviewed draft](wepp_forest_rs_261217_release-notes-r1.1-draft.pdf) and the approved PDF. The [manifest](publication-manifest.json) records approval and the issued PDF digest. See the [change register](change-register.csv), [source inventory](inputs.sha256) and [archive digests](archive-sha256.txt).
