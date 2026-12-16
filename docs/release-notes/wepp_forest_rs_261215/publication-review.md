# Publication Review

This draft checklist is public in Git. Keep private details outside the repository.
Exclude this record from WEPPpy and the reader-facing PDF.

## Identity and Coverage

The 1.0.0 candidate uses `122577e229dd88acdc4f02e86d008949a79e5936`.
The preparation audit covers four commits and 26 changed paths since
`378acf8ecfe5e468da6366651fcb8b9f4cf3b942`. The register groups the
release tooling, package renames, notices, CLI version and supporting
documentation under RN-06. The numerical changes are RN-04 and RN-05.
RN-01 through RN-03 and RN-07 cover selected inherited capabilities. This first
report has no earlier issued Rust edition. Reconcile remaining historical
carryover before approval.

Linux GNU is the reference for the native example comparison. The selected
Fortran comparisons use `48e50aa5b3c6bd3d17d820ca565e981163bf1a7a`.
See the [qualification record](../../work-packages/20261215_release_builds/package.md).

Codex checked draft 0.2 on 2026-12-16 UTC. The seven-page proof has
SHA-256 `63f3e55f944301983859ce6eece38e5f3fb6d9038ec42951d0d2d41e68d1fe16`.
The introduction draws on openWEPP `ce22bcd` and Forest ledger entry 119.
The 6.98 mm winter total comes from the archived Forest barley comparison.
The Rust test checks the daily source classification separately.

Codex checked draft 0.1 on 2026-12-16 UTC. The six-page proof had
SHA-256 `0bf9373d66bd137c99bc8c05d65c8ef7711c5aeb8fb1c9a64b9f73ce152bf4ca`.
Its hash identifies this proof only. Approvals remain open.

- [ ] Register reconciled with shipped changes. Every change accounted for.
- [ ] Experimental/superseded code clearly distinguished from shipped code.

## Science and Implementation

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

- [ ] Listings have origin, authorship and shipped/illustrative status.
- [ ] Our original code is distinguished from modified legacy expressions.
- [ ] No unauthorized raw legacy code, mixed-origin diffs or source attachments.
- [ ] All third-party figures/text/data have an identified publication basis.
- [ ] PDF metadata, images, links and attachments contain no unapproved material.
- [ ] No unsupported claim of NSERL permission, authorship or endorsement.

| Item or listing | Origin/author | Production relationship | Publication basis | Reviewer/date | Decision |
| --- | --- | --- | --- | --- | --- |
| Budget table | Grand Lake, native run 49728527931 | Model output | Public example | Pending | Draft |
| Equations | Project accounting and peak definitions | Explanation | No source listing | Pending | Draft |

## Document and Artifact Checks

- [ ] All prompts, placeholders and unsupported references resolved.
- [x] Clean two-pass build, no missing references or unresolved overflow.
- [x] Rendered pages, extracted text, figures, equations and navigation checked.
- [ ] Approved TeX/assets frozen. Hashes and document revision recorded.
- [ ] Public manifest reviewed separately from this internal record.
- [ ] WEPPpy copy hash equals approved PDF. Public download/link verified.

## Frozen Authoring Inputs

The following draft 0.2 input digests were checked against Git clean
filters using a temporary index. Repeat for the approved source freeze.
No external figure or bibliography file is required beyond these inputs.

| Path or artifact ID | SHA256 | Role | Disclosure disposition |
| --- | --- | --- | --- |
| `main.tex` | `57dc3a29a94a7f3ebf83f48cea6150fa6aea8ec30f5f3f1b9a754ccf48fcef50` | Draft input | Pending |
| `metadata.tex` | `d36728c8f806863f19c8ac2492e512cfc7e24bd9fc1d41875e82e664673894dd` | Draft input | Pending |
| `references.tex` | `c6a03c312b3007007acc447140c19a8664eb7892442e78d15dc94f310e6c6108` | Draft input | Pending |
| `sections.tex` | `bb461c9e43849c3f18d529096a1ce4705657c94eb2686cd47fa2edeefa8e49c7` | Draft input | Pending |
| `change-register.csv` | `3401373d27f1c3542323be7ef8bcee33fabacdfdc86cb2c73d1296b618403c13` | Draft input | Pending |
| `publication-manifest.json` | `8070b88a6b28c32e3d49985c739d04432f47ca0b416ed9a2c18fa3fc90b43450` | Draft input | Pending |

## Signoff

| Role | Reviewer | Date | Scope and disposition |
| --- | --- | --- | --- |
| Scientific review | Pending | Pending | Not approved |
| Numerical/software review | Pending | Pending | Not approved |
| Source/asset disclosure review | Pending | Pending | Not approved |
| Release owner/publication decision | Pending | Pending | Not approved |

Binary release approval is not blanket permission to disclose restricted
source. Document publication approval is not authorization to deploy the model.
