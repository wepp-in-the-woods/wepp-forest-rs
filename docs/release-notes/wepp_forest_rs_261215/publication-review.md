# Publication review for WEPP-Forest 1.0.0

## Owner decision

On December 17, 2026 UTC, Roger Lew approved [draft 0.4](wepp_forest_rs_261215_release-notes-r0.4-draft.pdf) at [9e9d96c](https://github.com/wepp-in-the-woods/wepp-forest-rs/commit/9e9d96cb7435848c563ecf52ee18a2c40b6b8542) for issue as [report revision 1.0](wepp_forest_rs_261215_release-notes-r1.0.pdf) and authorized its merge into `main` by pull request. This is the first issued report for build 261215. The 1.0.0 executables retain candidate status. Binary distribution, downstream hosting and deployment remain separate decisions.

| Report | SHA-256 |
| --- | --- |
| Reviewed draft 0.4 | `bc7f5c0c2c49108836df75aa78dec7a33f38f6fe4c7d6033d5db21cb3ecdf0d1` |
| Approved revision 1.0 | `4c118d8f803db11ca9870286344f3ecc56982144e62131dbdcf38cee0df9e431` |

The [publication manifest](publication-manifest.json) records the approved PDF and the six executable identities.

## Identity and coverage

The comparison baseline is **261210 WQbeta6 revision 2**. The preceding published report has document revision 1.0. Rust build 261215 uses `122577e229dd88acdc4f02e86d008949a79e5936`, the [designated 1.0.0 comparison source](../../work-packages/20261216_midnight_acceptance/package.md). The [qualification record](../../work-packages/20261215_release_builds/package.md) retains its original build and separate Forest comparisons.

- [x] Reconciled 479 Rust commits, four manifests, the lock file and 28 [change groups](change-register.csv). The report distinguishes the experimental option, library paths, unshipped proposal, development comparisons and final executable results.
- [x] Joined the [complete ledger](planning/ledger.csv) to the [release mapping](planning/pre-draft/forest-crosswalk.csv). The appendix contains 275 historical records plus the open rainfall finding. Nine records link to 87 [individual operations](planning/pre-draft/components.csv).
- [x] Preserved the unissued proof at `3e9b646` and the earlier drafts at `677554f` and `9744ad2`. Issued reports remain unchanged.
- [x] Matched the [1.1.1 revision 1.1 layout](../wepp_forest_rs_261217/wepp_forest_rs_261217_release-notes-r1.1.pdf) and compared the rendered opening and body. Removed the landscape overview. The title page links to the parity comparison, hourly hydrology and revised sediment transport.

## Scientific and implementation basis

The release owner identified the completed validation program as the scientific review for this parity port on December 17. The text distinguishes the established WEPP research record from the checks of Rust and from the performance of particular site calibrations. See the [study index](planning/evidence.csv), [direct comparison](planning/pre-draft/README.md) and [review findings](planning/pre-draft/review.md). This records the evidence used. It makes no claim of a new external peer review.

Pages 4–5 use the [original archive comparison](../../work-packages/20261213_archive_parity/metrics.csv) and [Topanga](../../work-packages/20261214_topanga/package.md) for port parity. The archive chart counts each history once per quantity using the largest daily difference. The 0.01 and 0.1 bands describe numerical agreement. Page 6 traces the early peak calculation and repeats the [historical storms](planning/calibration/storms.csv) on both Linux programs. Pages 7–8 pair the [hourly flows and sediment sensitivity](../../work-packages/20261214_hourly_event/extreme.csv) with the [history comparison](../../work-packages/20261214_hourly_event/verified.csv). Pages 14–24 evaluate physical consistency, upgrade effects and observations separately. The McMinnville figure uses the final section’s [water](planning/pre-draft/data/water.csv) and [sediment](planning/pre-draft/data/element.csv) records.

Page 10 separates the original Rust development test from the [Fortran and Rust timing](planning/calibration/benchmark.md) with common regenerated passes. The runs wrote different reports. Pages 18–22 distinguish the matched basin runs from the [1.0.0 refit](planning/calibration/README.md). The refit selected by earlier daily KGE, reported the later dates and checked [measured peaks by date](planning/calibration/gauge_peaks.csv). It excluded the incomplete Cedar history and kept the original comparison visible.

The [deferred campaign](../../backlog/20261217-release-comparison.md) retains the input, withdrawal, postharvest and gauge findings. The follow-up also records the stopped Cedar trial. This report makes no model changes.

## Source and asset review

| Material | Origin and scope | Disposition |
| --- | --- | --- |
| Narrative, diagrams and plots | Codex-assisted writing and original vector figures from project records and the cited sources. The [generator](figures.py) uses the retained tables. | Checked source attribution, labels, dates, versions, sample definitions and units. The plots were generated for the report. |
| Commands and calculations | The example uses public 1.0.0 controls and commands, tested on Linux. The mass and unit calculations explain the model. | No legacy code listings, patches or original private source files. |
| Forest descriptions | Independent summaries, historical file locations, dates and inspection cues. Rust references use the public 1.0.0 tree. | No private commit key attached. Routine names and locations are intentional. |
| Observations and references | Earlier Washington report, project study tables, USDA model history and USGS series. | The report cites the sources, distinguishes estimated values and presents derived summaries and original plots. |

## Document checks

- [x] Compiled with shell escape disabled and checked the log, extracted text, 33 numbered figures, navigation and metadata. PDF contains no embedded files. No accessibility certification is claimed.
- [x] Rendered all 111 pages and inspected the main figures and representative appendix pages. Checked the 49 bookmarks and 612 internal links, the study destinations and cited Rust paths at their pinned revisions.
- [x] Matched the Linux binary hash and ran the example from the 1.0.0 tree. The 19 Parquet tables and identical sediment budget confirm the example. The reported water discrepancy remains visible.
- [x] Verified the draft against its source inventory at `9e9d96c`. A clean build from the [issued inputs](inputs.sha256) regenerated the figures, appendices and PDF byte for byte.
- [x] Compared the extracted text of every page against the approved draft. The only changes were the revision and approval wording. All bookmarks and links matched. The rendered bodies of the 109 pages outside the title and provenance pages matched pixel for pixel. The title, provenance statement and status footers reflect approval.
- [x] Rechecked the three [archive hashes](archive-sha256.txt) against the qualification record. Verified the extracted programs and sidecars for both roles on all targets, including TOML v1, HBP 2.1, compiler, source, candidate status and version. Repeating the cross-platform comparison on the downloaded evidence gave zero differences.
- [x] Recorded the owner decision, checked the report and public manifest for disclosure and verified the issued digest.

## Review status

| Role | Scope and status on December 17, 2026 |
| --- | --- |
| Scientific | Completed validation program accepted by the owner as the basis for the port. Its scope and adverse results appear in Sections 3–6 and 8. |
| Numerical and software | Codex and separate AI reviewers checked calculations, figures and implementation evidence. The [record](planning/pre-draft/review.md) identifies what each checked. |
| Source and asset disclosure | Codex checked the attribution, narrative, examples, generated plots, links, attachments and manifest for public release in this repository. |
| Release owner | Roger Lew approved report revision 1.0 from draft 0.4 and requested the protected-branch merge. |
