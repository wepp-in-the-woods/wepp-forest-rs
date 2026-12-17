# Publication review for WEPP-Forest 1.0.0

**Draft 0.2 · December 17, 2026 UTC** · [Reader PDF](wepp_forest_rs_261215_release-notes-r0.2-draft.pdf) · [Draft manifest](publication-manifest.json)

The review copy has SHA-256 `8d87e64add243df14f3ed86b5801f9892ca840c859c977968f16781e3cd1e929`. This digest identifies a draft. Approval, issue, binary publication and deployment remain separate decisions.

## Identity and coverage

The comparison baseline is **261210 WQbeta6 revision 2**. The preceding published report has document revision 1.0. Rust build 261215 uses `122577e229dd88acdc4f02e86d008949a79e5936`, the [designated 1.0.0 comparison source](../../work-packages/20261216_midnight_acceptance/package.md). The [qualification record](../../work-packages/20261215_release_builds/package.md) retains its original build and separate Forest comparisons.

- [x] Reconciled 479 Rust commits, four manifests, the lock file and 28 [change groups](change-register.csv). The report distinguishes the experimental option, library paths, unshipped proposal, development comparisons and final executable results.
- [x] Joined the [complete ledger](planning/ledger.csv) to the [release mapping](planning/pre-draft/forest-crosswalk.csv). The appendix contains 275 historical records plus the open rainfall finding. Nine records link to 87 [individual operations](planning/pre-draft/components.csv).
- [x] Preserved the source of the previous unissued proof and its review at `3e9b646`. This draft supersedes the six-page preparation proof. It leaves all issued reports unchanged.

## Scientific and implementation basis

The release owner identified the completed validation program as the scientific review for this parity port on December 17. The text distinguishes the established WEPP research record from the checks of Rust and from the performance of particular site calibrations. See the [study index](planning/evidence.csv), [direct comparison](planning/pre-draft/README.md) and [review findings](planning/pre-draft/review.md). This records the evidence used. It makes no claim of a new external peer review.

The [deferred campaign](../../backlog/20261217-release-comparison.md) retains the input, withdrawal, postharvest and gauge findings. It starts after this report reaches `main`. No model changes are part of this draft.

## Source and asset review

| Material | Origin and scope | Disposition |
| --- | --- | --- |
| Narrative, diagrams and plots | Codex-assisted writing and original vector figures from project records and the cited sources. The [generator](figures.py) uses the retained tables. | Reviewed for labels, dates, versions, sample definitions and units. Confirm final attribution and reuse for issue. |
| Commands and calculations | The example uses public 1.0.0 controls and commands, tested on Linux. The mass and unit calculations explain the model. | No legacy code listings, patches or original private source files. |
| Forest descriptions | Independent summaries, historical file locations, dates and inspection cues. Rust references use the public 1.0.0 tree. | No private commit key attached. Routine names and locations are intentional. |
| Observations and references | Earlier Washington report, project study tables, USDA model history and USGS series. | The report cites the sources and distinguishes estimated values. Public distribution review remains open. |

## Document checks

- [x] Compiled with shell escape disabled and checked the log, extracted text, 27 numbered figures, navigation and metadata. PDF contains no embedded files. No accessibility certification is claimed.
- [x] Rendered all 97 pages and inspected the main figures and representative appendix pages. Checked the 59 bookmarks and 700 internal links, the study destinations and cited Rust paths at their pinned revisions.
- [x] Matched the Linux binary hash and ran the example from the 1.0.0 tree. The 19 Parquet tables and identical sediment budget confirm the example. The reported water discrepancy remains visible.
- [x] Checked the [draft inputs](draft-inputs.sha256), executable hashes and draft manifest. The approval fields and issued PDF digest remain empty.
- [ ] Record the owner’s decision on this specific revision and complete the public disclosure check before issuing any approved edition.

## Review status

| Role | Scope and status on December 17, 2026 |
| --- | --- |
| Scientific | Completed validation program accepted by the owner as the basis for the port. Its scope and adverse results appear in Sections 3–6 and 8. |
| Numerical and software | Codex and separate AI reviewers checked calculations, figures and implementation evidence. The [record](planning/pre-draft/review.md) identifies what each checked. |
| Source and asset disclosure | Codex completed the draft checks above. Final publication clearance remains open. |
| Release owner | Draft delivered for review. No approval of this PDF or publication is recorded. |
