# WEPP-Forest 1.1.1 scientific report

**[Revision 1.1 for review (PDF)](wepp_forest_rs_261217_release-notes-r1.1-draft.pdf)** · 2026-12-17 UTC

This draft revises the [approved revision 1.0](../wepp_forest_rs_261216/README.md) without replacing it. The [operator summary](../../../release/wepp_forest_rs_261217_release_notes.md) identifies candidate 261217. Report approval and binary publication remain pending.

- Page 12 explains the [Cedar hillslope 298 repair](../../work-packages/20261216_blackwood_cedar_110/cedar-298.md) and its independent sediment checks.
- Pages 13–15 cover [calibration headroom](../../work-packages/20261216_blackwood_cedar_110/package.md) with paired scores and two new hydrograph figures. The sensitivity settings remain experimental.

## Reproduce the draft

Use the [build instructions](../README.md#check-the-report) with the environment below from the checkout root. The plots are tracked. To regenerate the two new figures from their monthly and event data, run the script below with pandas and Matplotlib.

```bash
export SOURCE_DATE_EPOCH=$(git show -s --format=%ct 995f11f)
export FORCE_SOURCE_DATE=1
python3 docs/work-packages/20261216_blackwood_cedar_110/report_plots.py
```

The [review record](publication-review.md) gives the draft digest. The [manifest](publication-manifest.json) leaves approval and the issued PDF digest unset. See the [change register](change-register.csv), [source inventory](inputs.sha256) and [archive digests](archive-sha256.txt).
