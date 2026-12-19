# Publication review for WEPP-Forest 1.2.1

## Owner decision

On December 19, 2026 UTC, the release owner approved the release notes for candidate 261219. The reviewed [draft 0.1](wepp_forest_rs_261219_release-notes-r0.1-draft.pdf) is preserved at commit `3dbfdaec1c8829f76b7d2931aa33df96569d725b`. [Revision 1.0](wepp_forest_rs_261219_release-notes-r1.0.pdf) is the first approved edition. The operator summary now links to that edition.

Approval covers the release notes. Binary publication, tagging, transfer to WEPPpy and deployment remain separate decisions. Independent human reviews are recorded separately from the owner's decision. This record stays outside the reader-facing report and any downstream handoff.

## Identity and Coverage

- Candidate 261219, WEPP-Forest 1.2.1 at `5caef8c1a6fa13eed8de04fd29de578a890eb79a`.
- All 39 commits from `f672459..5caef8c` are grouped in the [register](change-register.csv), including the nine merges.
- Published 1.2.0 and candidate Linux pairs. Both ran Grand Lake and Blackwood with regenerated passes. Section 6 identifies the separate process controls.
- Issued 1.1.1 revision 1.1 precedes the 1.2.0 five-minute estimate explained on pages 3–5.
- Reviewed draft 0.1. PDF SHA-256 is `1d3844bd2d5318d71b1025eb1d5408c7653d0d68138627e8bfc5525c6d4ab94a`.
- [x] Compared the title page, contents and body with WEPP-Forest 1.1.1 report revision 1.1. Confirmed the version and all three baselines.
- [x] Register reconciled with shipped changes. Every change accounted for.
- [x] Experimental/superseded code clearly distinguished from shipped code.

## Science and Implementation

Codex checked the separate effects of delivery timing and R3, the reach 910 sensitivity, the held-out plot selection and the distinction between physical water and pass reporting. The checks below describe author verification. The [qualification package](../../work-packages/20261218_release_121/package.md) records measured residuals, downstream scope and skips. The release pair is compared against 1.2.0. The native Forest comparison is limited to the stated routine tests.

- [x] Legacy and revised science/algorithms described in adequate detail.
- [x] Units, area bases, time origins, assumptions and limits are explicit.
- [x] Numerical and shared-state behavior checked against the implementation.
- [x] Cross-domain consumers and untested consequences identified.
- [x] Targeted and ordinary-event results, failures and limitations retained.
- [x] Acceptance standard and decision owner are stated without invented gates.

## Disclosure Review

The report uses original explanations, diagrams and aggregate results. The [USDA record metadata](https://api.figshare.com/v2/articles/24852309) identifies the simulator data as U.S. Public Domain. The report cites the dataset and the hydraulic reference. It includes no third-party figures or raw field records.

- [x] Listings have origin, authorship and shipped/illustrative status.
- [x] Our original code is distinguished from modified legacy expressions.
- [x] No unauthorized raw legacy code, mixed-origin diffs or source attachments.
- [x] All third-party figures/text/data have an identified publication basis.
- [x] PDF metadata, images, links and attachments contain no unapproved material.
- [x] No unsupported claim of NSERL permission, authorship or endorsement.

| Item or listing | Origin/author | Production relationship | Publication basis | Reviewer/date | Decision |
| --- | --- | --- | --- | --- | --- |
| Figures 1 and 5 | Codex drawings using Linux release replays | Computed storm means and annual outlet loads | Original summaries, no raw input decks | Codex, 2026-12-19 | Included in approved report |
| Figures 2–4 | Codex drawings using the documented stress law, grade study and analytical pulse | One model equation and two sensitivity tests | Original diagrams and aggregate results | Codex, 2026-12-19 | Included in approved report |
| Plot error table | Derived from the USDA simulator records through the documented wet-plot analysis | Diagnostic only | [USDA simulator observations](https://doi.org/10.15482/USDA.ADC/1358583), U.S. Public Domain | Codex, 2026-12-19 | Included in approved report |
| Shell commands in Appendix B | Codex example using the shipped CLI | Demonstrates invocation only | Original commands, no legacy source | Codex, 2026-12-19 | Included in approved report |

## Document and Artifact Checks

- [x] All prompts, placeholders and unsupported references resolved.
- [x] Clean two-pass build, no missing references or unresolved overflow.
- [x] Rendered pages, extracted text, figures, equations and navigation checked.
- [x] Approved TeX/assets frozen. Hashes and document revision recorded.
- [x] Public manifest reviewed separately from this internal record.
- [ ] WEPPpy handoff and public download checks remain outside this approval.

## Frozen Authoring Inputs

The [input inventory](inputs.sha256) covers the approved TeX files, five figures, numerical summaries and supporting scripts. The draft sources and their original inventory remain in `3dbfdae`. The [PDF digests](SHA256SUMS) identify both documents. The [public manifest](publication-manifest.json) identifies the approved edition and preserves the six tested executable digests.

A clean build reproduced the approved PDF byte for byte. Both editions have 19 pages, identical bookmarks and identical external links. The extracted text differs only in revision and approval wording. Above the status footer, rendered changes occur only on pages 1, 16 and 18. No files are embedded.

| Document | SHA-256 | Disposition |
| --- | --- | --- |
| [Draft 0.1](wepp_forest_rs_261219_release-notes-r0.1-draft.pdf) | `1d3844bd2d5318d71b1025eb1d5408c7653d0d68138627e8bfc5525c6d4ab94a` | Reviewed and preserved |
| [Revision 1.0](wepp_forest_rs_261219_release-notes-r1.0.pdf) | `a57068bb3eb02a3cf0b5eeec5c698e5aee765316311c59f661cf7d9829f639f8` | Approved release notes |

## Signoff

| Role | Reviewer | Date (UTC) | Scope and disposition |
| --- | --- | --- | --- |
| Scientific checks | OpenAI Codex | 2026-12-19 | Author checks of the process comparisons, field limitations and interpretation |
| Numerical and software checks | OpenAI Codex | 2026-12-19 | Release replays, mass balances, platform and reader checks |
| Source and asset checks | OpenAI Codex | 2026-12-19 | Text, citations, figures, metadata, manifest and attachments |
| Release owner | Roger Lew | 2026-12-19 | Approved draft 0.1 for issue as revision 1.0 |
| Independent human reviews | Open | — | No separate scientific, software or disclosure signoff recorded |
