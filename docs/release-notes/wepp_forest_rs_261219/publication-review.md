# Publication review for WEPP-Forest 1.3.0

## Owner decision

The release owner delegated report approval to OpenAI Codex on December 19, 2026 UTC. The [review draft](wepp_forest_rs_261219_release-notes-r1.2-draft.pdf) covers the [operator notes](../../../release/wepp_forest_rs_261219_release_notes.md) and the 1.3.0 pair. After reviewing the complete replay and document checks, OpenAI Codex approved this draft for issue as [revision 1.2](wepp_forest_rs_261219_release-notes-r1.2.pdf) under that delegation. The [draft sources](https://github.com/wepp-in-the-woods/wepp-forest-rs/tree/1c8eb064f15e9b71da79c21a58b7c5681c608ba6/docs/release-notes/wepp_forest_rs_261219) retain the reviewed inputs. The owner separately requested the GitHub reissue. This approval applies to the report and operator notes only.

## Scientific and software review

The [previous review](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/e04d156c2353b7eb943e2d730803d5da6f7d95e7/docs/release-notes/wepp_forest_rs_261219/publication-review.md) identifies the original studies and batch trials. RN-12 compares normalized supply and corrected load with an independent exit calculation. The native control prescribes that exit. RN-13 uses the public example coefficients. Checked water and sediment conversions, unrounded dissolved and particulate sums, bed origin and the distinction between dry sediment and pollutant mass. No field calibration is claimed.

The [qualification](../../work-packages/20261219_release_130/package.md) records platform agreement, replays and skips. The register includes earlier branch history, integration, release tooling and the superseded preparation. The [manifest](publication-manifest.json) identifies the exact build and six role digests.

## Disclosure and document checks

Checked the numerical source, licensing files, metadata, links and aggregate results. The report contains no private project files. Gitleaks reported no matches in the 617 commits reachable from the tested source or the three native candidate artifacts. Compared the title, contents and body against revision 1.1 of 1.1.1 and inspected the rendered draft. The canonical layout remains unchanged. This decision covers the report only. The owner requested binary publication and Forest deployment separately.

The final report has SHA-256 `164c9971245da5eb290116ebe744686f2c7d6fa98785a704b7f7741749710b8a`. Both draft and issued PDFs have 22 US Letter pages, the same eleven bookmarks, the same external links and no attachments. The extracted text differs only in status and revision. Two clean builds reproduced the issued bytes. All source inputs passed the Git clean-filter byte check. Release-note lint passed for the full collection and the canonical 261219 report.

## Signoff

| Role | Reviewer | Date (UTC) | Scope and disposition |
| --- | --- | --- | --- |
| Scientific review | OpenAI Codex | 2026-12-19 | Author checks of baseline separation, simulation claims, units and interpretation |
| Numerical and software review | OpenAI Codex | 2026-12-19 | Verified the implementation, supply calculation, platform evidence and pollutant accounting |
| Disclosure review | OpenAI Codex | 2026-12-19 | Checked the change register, sources, assets, metadata and public links |
| Release note approval | OpenAI Codex under owner delegation | 2026-12-19 | Approved draft 1.2-draft for issue as revision 1.2 |
| Independent human review | Open | — | No independent signoff recorded |
