# Publication review for candidate 261217

**Draft 1.1 awaits owner review.** The owner requested a review PR and unpublished binaries. Approval for the earlier [revision 1.0](../wepp_forest_rs_261216/README.md) applies only to that edition.

## Identity and coverage

Candidate [995f11f](https://github.com/wepp-in-the-woods/wepp-forest-rs/commit/995f11f9765b94e21a9133ca19d907532b3684c9) comes from build/1.1.1. Revision 1.1 retains RN-01 through RN-07 and the original six plots from the approved 1.1.0 report. The [register](change-register.csv) covers the range from 122577e. Since 0df6466 the changes cover the release record and merge, 5082e46 for calibration and 995f11f for the correction and package version. RN-08 is the only new numerical behavior. RN-09 compares experimental inputs. No change in field parameters, interface or role contract ships with the study.

## Science and implementation

Codex checked the [Cedar evidence](../../work-packages/20261216_blackwood_cedar_110/cedar-298.md), parent failure, class supply and analytical result on 17 December 2026 UTC. The 1.1.1 Linux pair completed the 24-year Cedar trial and matched the local replay. The two original Rust versions differ in winter routing. The headroom study separates reference runs from parameter changes and retains seasonal, event and sediment limitations. These are computational checks by the implementing assistant. Independent human scientific and software review remains open.

## Disclosure review

Codex checked the new text, inputs, plots and references for disclosure. The additions contain independently written explanations and original plots using the archived simulation data and the USGS daily means for stations 10336660 and 14139700. The prior configuration example remains illustrative. The draft contains no raw legacy listing, source attachment or new private field record. The owner retains responsibility for disclosure approval. No publication, registry upload, deployment or downstream handoff has been made.

## Document and artifact checks

The 17-page [draft](wepp_forest_rs_261217_release-notes-r1.1-draft.pdf) has SHA-256 `adb7436291229a834a7d653f2afe46ffd0f8cd05248a32704819280d7babbc34`. This is a review digest, separate from the unset issued PDF hash. The [source inventory](inputs.sha256) includes all four TeX inputs and eight plots. The proof was checked for pagination, labels, figure placement and extracted text. There are no embedded attachments.

The [qualification run](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/49965079262) passed all five jobs. All three downloaded archives matched the [checksums](archive-sha256.txt). Inspection covered each extracted executable and its sidecar, including role, target, compiler, source, version, candidate status and run-file contract. Both roles on each target matched the [manifest](publication-manifest.json). The independent comparison of all three archived evidence sets gave zero differences. Package checks and the publication dry run passed. The four external-fixture tests were skipped for this patch.

## Decision

Pending. Preserve both the approved 1.0 report and the reviewed draft before issuing any new edition. No merge, approval or public distribution is authorized by this record.
