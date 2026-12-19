# Publication Review

This draft checklist is public in Git. Keep private details outside the repository.
Exclude this record from WEPPpy and the reader-facing PDF.

Codex prepared this record on December 19, 2026 UTC. Checks marked complete describe authoring checks only. All independent decisions below remain open.

## Identity and Coverage

- Candidate 261219, WEPP-Forest 1.2.1 at `5caef8c1a6fa13eed8de04fd29de578a890eb79a`.
- All 39 commits from `f672459..5caef8c` are grouped in the [register](change-register.csv), including the nine merges.
- Published 1.2.0 and candidate Linux pairs. Both ran Grand Lake and Blackwood with regenerated passes. Section 6 identifies the separate process controls.
- Issued 1.1.1 revision 1.1 precedes the 1.2.0 five-minute estimate explained on pages 3–5.
- Draft 0.1 for review. PDF SHA-256 is `1d3844bd2d5318d71b1025eb1d5408c7653d0d68138627e8bfc5525c6d4ab94a`.
- [x] Compared the title page, contents and body with WEPP-Forest 1.1.1 report revision 1.1. Confirmed the version and all three baselines.
- [x] Register reconciled with shipped changes. Every change accounted for.
- [x] Experimental/superseded code clearly distinguished from shipped code.

## Science and Implementation

Review the separate effects of delivery timing and R3, the reach 910 sensitivity, the held-out plot selection and the distinction between physical water and pass reporting. The [qualification package](../../work-packages/20261218_release_121/package.md) records measured residuals, downstream scope and skips. The release pair is compared against 1.2.0. The native Forest comparison is limited to the stated routine tests.

- [ ] Legacy and revised science/algorithms described in adequate detail.
- [ ] Units, area bases, time origins, assumptions and limits are explicit.
- [ ] Numerical and shared-state behavior checked against the implementation.
- [ ] Cross-domain consumers and untested consequences identified.
- [ ] Targeted and ordinary-event results, failures and limitations retained.
- [ ] Acceptance standard and decision owner are stated without invented gates.

## Disclosure Review

Detailed legacy-code descriptions and original team-authored stubs are allowed
and encouraged. Review must not replace them with vague descriptions solely
because legacy source publication has not been authorized.

- [x] Listings have origin, authorship and shipped/illustrative status.
- [x] Our original code is distinguished from modified legacy expressions.
- [x] No unauthorized raw legacy code, mixed-origin diffs or source attachments.
- [ ] All third-party figures/text/data have an identified publication basis.
- [x] PDF metadata, images, links and attachments contain no unapproved material.
- [x] No unsupported claim of NSERL permission, authorship or endorsement.

| Item or listing | Origin/author | Production relationship | Publication basis | Reviewer/date | Decision |
| --- | --- | --- | --- | --- | --- |
| Figures 1 and 5 | Codex drawings using Linux release replays | Computed storm means and annual outlet loads | Original summaries, no raw input decks | Pending | Draft |
| Figures 2–4 | Codex drawings using the documented stress law, grade study and analytical pulse | One model equation and two sensitivity tests | Original diagrams and aggregate results | Pending | Draft |
| Plot error table | Derived from the USDA simulator records through the documented wet-plot analysis | Diagnostic only | Cite DOI 10.15482/USDA.ADC/1358583 and check reuse basis before issue | Pending | Draft |
| Shell commands in Appendix B | Codex example using the shipped CLI | Demonstrates invocation only | Original commands, no legacy source | Pending | Draft |

## Document and Artifact Checks

- [x] All prompts, placeholders and unsupported references resolved.
- [x] Clean two-pass build, no missing references or unresolved overflow.
- [x] Rendered pages, extracted text, figures, equations and navigation checked.
- [ ] Approved TeX/assets frozen. Hashes and document revision recorded.
- [ ] Public manifest reviewed separately from this internal record.
- [ ] WEPPpy copy hash equals approved PDF. Public download/link verified.

## Frozen Authoring Inputs

The [input inventory](inputs.sha256) records the draft sources, numerical summaries and drawings. The PDF rebuilt byte for byte from the four TeX files and five figure PDFs in an empty build directory. The manifest deliberately retains null approval fields. Recheck final assets after review.

| Path or artifact ID | SHA256 | Role | Disclosure disposition |
| --- | --- | --- | --- |
| [Draft PDF](SHA256SUMS) | `1d3844bd2d5318d71b1025eb1d5408c7653d0d68138627e8bfc5525c6d4ab94a` | Review copy | Not approved |

## Signoff

| Role | Reviewer | Date | Scope and disposition |
| --- | --- | --- | --- |
| Scientific review | Pending | Pending | Not approved |
| Numerical/software review | Pending | Pending | Not approved |
| Source/asset disclosure review | Pending | Pending | Not approved |
| Release owner/publication decision | Pending | Pending | Not approved |

Binary release approval is not blanket permission to disclose restricted
source. Document publication approval is not authorization to deploy the model.
