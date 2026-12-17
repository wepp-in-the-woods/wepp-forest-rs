# WEPP-Forest 1.1.0 scientific report

**[Approved report, revision 1.0 (PDF)](wepp_forest_rs_261216_release-notes-r1.0.pdf)** · 2026-12-17 UTC

The report covers candidate 261216. Start with the
[operator summary](../../../release/wepp_forest_rs_261216_release_notes.md)
and [native build](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/49951855609).
The document covers the [changes since 1.0.0](change-register.csv)
through main at `0df6466`. The binaries remain unpublished.

## Review the results

- [Winter phase](../../work-packages/20261216_midnight_review/winter.png)
  and [Grand Lake](../../work-packages/20261216_midnight_review/channel.png)
  show the historical comparison with 1.0.0. Page 7 adds the final replay.
- [Network peaks](../../work-packages/20261216_science_110/network.png)
  show the effect of using physical channel storage after a discharge cap.
  The [ten-minute comparison](../../work-packages/20261216_science_110/outlet.png)
  shows the actual volumes on one affected date.
- [P2 irrigation](../../work-packages/20261216_science_110/irrigation.png)
  and [Kimberly measurements](../../work-packages/20261216_science_110/field.png)
  explain the choice of mixed transport and the limits of the field evidence.

## Reproduce the approved report

From the checkout root, run the two-pass [build instructions](../README.md#check-the-report)
with the following environment to reproduce the source timestamp.

```bash
report=docs/release-notes/wepp_forest_rs_261216
export SOURCE_DATE_EPOCH=$(git show -s --format=%ct 0df6466)
export FORCE_SOURCE_DATE=1
```

Local output is `build/main.pdf`. The [review record](publication-review.md)
records the approved revision and the digest of the reviewed draft. Compare
[archive checksums](archive-sha256.txt) with the downloaded candidates
and [executable digests](publication-manifest.json) with both roles.
The [input inventory](inputs.sha256) covers the report sources and figures.
The approved report is included here. No handoff to WEPPpy has been made.
