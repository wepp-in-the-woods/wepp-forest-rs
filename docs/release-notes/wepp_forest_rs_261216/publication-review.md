# Publication Review

This record accompanies the 1.1.0 report. Exclude it from the reader
PDF and any WEPPpy handoff.

## Owner decision

On 2026-12-17 UTC Roger Lew approved the scientific report and authorized
merging the release record in [PR 5](https://github.com/wepp-in-the-woods/wepp-forest-rs/pull/5).
The decision covers [revision 0.1-draft](https://github.com/wepp-in-the-woods/wepp-forest-rs/tree/d0d105a49eb867b6039a844be7ba0ba3695b842c/docs/release-notes/wepp_forest_rs_261216)
and its [issued revision 1.0](wepp_forest_rs_261216_release-notes-r1.0.pdf). Binaries remain unpublished.
No tag, deployment or WEPPpy handoff was authorized.

The approved PDF SHA-256 is
`d7d23cf9f390edd50efb554cf8ae4f02e30842ed6acaa8658bd15e55dd3cf145`.
The 13 pages retain the reviewed data, methods and figures. The text
comparison found only document revision and approval wording changes,
including the authoring disclosure, running footer and provenance.
All 11 bookmarks and external links match the reviewed copy.

## Identity and Coverage

- Candidate `wepp_forest_rs_261216` at main
  `0df6466e5848979e24fa58e0e1147c876fa3ca7b`, built 2026-12-17 UTC.
- The [register](change-register.csv) covers 56 unique revisions in
  `122577e..0df6466`. The source and behavioral baseline is
  `122577e229dd88acdc4f02e86d008949a79e5936`. The immediate comparison
  is merged rollover `36c3c575b8b848a145ccd7053966f1e44487f023`.
- The [1.0.0 draft](../wepp_forest_rs_261215/README.md) covers inherited
  methods. No previous public edition was identified. This register
  accounts for the 1.1.0 increment. Historical port coverage remains
  a separate question before a first public edition.
- Document 0.1-draft. The inspected proof SHA-256 is
  `377ab319c17e06edf329f0b8d3e47b86c03252aaf7d3be3e60f908202f94f37c`. This is an internal comparison hash.
  The [manifest](publication-manifest.json) records the approved PDF separately.
- [x] Compared register IDs with the source range and report.
- [x] Distinguished merged defaults, the spatial option, the superseded
  peak behavior and the offline sensitivity runs.

## Science and Implementation

- [x] Recorded interval units, shared endpoints, field area, physical
  stocks and competing transport assumptions.
- [x] Separated the historical comparison from the final candidate and
  matched inputs from regenerated passes. Retained negative results.
- [x] Reviewed the numerical controls and the reader consequences
  against the implementation and [experiments](../../work-packages/20261216_science_110/package.md).
- [ ] Scientific reviewer to evaluate causal grid selection, crest funding
  and whether the scope of the field inference is adequate.
- [ ] Software reviewer to assess transfer ownership, timing, schema
  compatibility and the remaining native differences.
- [x] The release owner selected the mixed default and approved the report.
  The separate distribution decision remains open.

The [main build](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/49951855609)
passed all five jobs. Each target reported 541 passing tests and
four external checks ignored. Both roles were exercised on their
native runners. Downloading all three artifacts and rerunning
`python3 tools/compare_candidates.py` gave zero daily and total
differences on the example records. The Linux pair reproduced the
1,095-row daily file and the two complete Grand Lake routed series.

The separate fixture run used the [acceptance fixtures](../../work-packages/20261216_midnight_acceptance/package.md#external-fixtures).
Regenerate daily and pass files for daily, hourly, rotation and multi
using the downloaded Linux hillslope role. The four daily files matched
the prior fixtures. Run with the three fixture environment variables
set as in the linked package.

```sh
cargo test --release --locked --no-fail-fast --test tile_inlet --test tile_pass --test ag_sediment -- --ignored --nocapture
```

Two passed. The agricultural date mismatch and tile equality failure
reproduced. The first hourly tile difference is 2014/166, 0 versus
5.780636 m³. The worst is 2017/194, 0 versus 232.902283 m³.
See the operator summary for period totals. No assertion was relaxed.

## Disclosure Review

| Item | Origin and use | Basis for review | Decision |
| --- | --- | --- | --- |
| Methods and configuration | Original Codex-assisted prose and illustrative TOML | Public project contracts and implementations. No native source excerpts or mixed-origin diffs | Included in approved report |
| Figures 1–2 | Prior project simulations and graphics at 8ba7ba7 | Public comparison tables and plotting code | Independent review pending |
| Figures 3–5 | Original network and P2 simulation plots | Derived model output with source revisions and scripts. No archived input decks attached | Independent review pending |
| Figure 6 | Original analysis of USDA-ARS Kimberly data and published parameter scenarios | [USDA dataset record](https://catalog.data.gov/dataset/usda-ars-kimberly-id-furrow-infiltration-and-erosion-data-1998-to-2016) and cited papers. Derived summaries only | Disclosure review pending |

No institutional endorsement, field calibration, source clearance or
permission to deploy is claimed. The template contact and attribution
remain subject to confirmation before publication.

## Document and Artifact Checks

- [x] Two passes of pdfLaTeX with shell escape disabled. Review used
  Poppler text extraction, metadata, URL and attachment lists, rendered
  pages and the MuPDF outline. The document has 11 top-level bookmarks,
  no attachments and no unresolved references or overflow.
- [x] Inspected the draft and final metadata and figures. No private filenames or
  local project paths appear in the reader document.
- [x] Matched the [manifest](publication-manifest.json) with all six
  executable hashes, adjacent JSON role names, source, version, compiler,
  target, TOML v1 capabilities and candidate status. Each downloaded
  archive matched its own SHA256SUMS and the [archive inventory](archive-sha256.txt).
- [ ] Complete independent source and disclosure review, including
  attribution, presentation and accessibility.
- [x] Verified the approved inputs through the Git clean filters and
  compared the approved revision against the inspected proof. A separate
  authorization is required for a WEPPpy handoff.

## Frozen Authoring Inputs

The [approved input inventory](inputs.sha256) records all four TeX inputs and
six original figures. Verify with `sha256sum --check inputs.sha256`
in this directory. The [build instructions](README.md#reproduce-the-approved-report)
set the source timestamp. Preserve these inputs and the issued PDF with the manifest.

## Signoff

| Role | Reviewer | Date | Scope and disposition |
| --- | --- | --- | --- |
| Scientific review | Unassigned | — | Pending |
| Numerical and software review | Unassigned | — | Pending |
| Source and asset disclosure | Unassigned | — | Pending |
| Release owner | Roger Lew | 2026-12-17 UTC | Approved report 1.0 and release record only |

The owner decision does not imply additional independent signoffs.
The technical checks above were performed with OpenAI Codex. Binary
publication and deployment remain separate decisions.
