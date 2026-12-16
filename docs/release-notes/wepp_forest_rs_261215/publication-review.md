# Publication Review

This draft checklist is public in Git. Keep private details outside the repository.
Exclude this record from WEPPpy and the reader-facing PDF.

## Identity and Coverage

The 1.0.0 candidate uses `122577e229dd88acdc4f02e86d008949a79e5936`.
The preparation audit covers four commits and 26 changed paths since
`378acf8ecfe5e468da6366651fcb8b9f4cf3b942`. The register groups the
release tooling, package renames, notices, CLI version and supporting
documentation under RN-06. The numerical changes are RN-04 and RN-05.
RN-01 through RN-03 cover selected inherited capabilities. This first
report has no earlier issued Rust edition. Reconcile remaining historical
carryover before approval.

Linux GNU is the reference for the native example comparison. The selected
Fortran comparisons use `48e50aa5b3c6bd3d17d820ca565e981163bf1a7a`.
See the [qualification record](../../work-packages/20261215_release_builds/package.md).

Codex checked draft 0.1 on 2026-12-16 UTC. The local six-page PDF has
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

The following candidate input digests were checked against Git clean
filters using a temporary index. Repeat for the approved source freeze.
No external figure or bibliography file is required beyond these inputs.

| Path or artifact ID | SHA256 | Role | Disclosure disposition |
| --- | --- | --- | --- |
| `main.tex` | `57dc3a29a94a7f3ebf83f48cea6150fa6aea8ec30f5f3f1b9a754ccf48fcef50` | Draft input | Pending |
| `metadata.tex` | `be1b69cc30e2e88b10a177cb72498150b2aa0c6124c020c7ce3cb46d97604681` | Draft input | Pending |
| `references.tex` | `9284a5132f658d42b09300ba51be7b539621d5ddfc477328f3590d12da340202` | Draft input | Pending |
| `sections.tex` | `f1efdbc612a00d14625e87e2cd64761f59abe780c755b4324b836a225fccc290` | Draft input | Pending |
| `change-register.csv` | `a1eafb51ce1429b968000782617f6964a499b8c9a7a7153d2c61b2e8e070b136` | Draft input | Pending |
| `publication-manifest.json` | `3380639b8e312f0cbd87b6e003893d255758d71799a1401474e89b81de8a3b91` | Draft input | Pending |

## Signoff

| Role | Reviewer | Date | Scope and disposition |
| --- | --- | --- | --- |
| Scientific review | Pending | Pending | Not approved |
| Numerical/software review | Pending | Pending | Not approved |
| Source/asset disclosure review | Pending | Pending | Not approved |
| Release owner/publication decision | Pending | Pending | Not approved |

Binary release approval is not blanket permission to disclose restricted
source. Document publication approval is not authorization to deploy the model.
