# Publication review for WEPP-Forest 1.2.2

## Owner decision

The release owner delegated the release note decision to OpenAI Codex on December 19, 2026 UTC. The [review draft](wepp_forest_rs_261219_release-notes-r1.1-draft.pdf) has SHA-256 `44af907be44d0099d67da65cf559de92f0ea8d31b25645f931b61e3bc0c7ae38`. After reviewing the complete replay and document checks, OpenAI Codex approved this draft for issue as [revision 1.1](wepp_forest_rs_261219_release-notes-r1.1.pdf) under that delegation. The [draft sources](https://github.com/wepp-in-the-woods/wepp-forest-rs/tree/407880f88ba06e85c7211a02a05ae076e9237fe6/docs/release-notes/wepp_forest_rs_261219) retain the reviewed inputs. The owner separately requested the GitHub reissue. This approval applies to the report and operator notes only.

## Identity and coverage

This edition adds the batch performance change to the 261219 report. The [1.2.1 source, manifest and decision](https://github.com/wepp-in-the-woods/wepp-forest-rs/tree/ed4c4779eb63c1e8ded61b7debd0d4f094f7741d/docs/release-notes/wepp_forest_rs_261219) and [revision 1.0 PDF](wepp_forest_rs_261219_release-notes-r1.0.pdf) remain available. The [register](change-register.csv) covers all 47 commits in `f672459..a6e5f51`, including the eight after the 1.2.1 build. All six 1.2.2 role hashes in the [manifest](publication-manifest.json) came from the extracted native builds.

## Science and implementation

- The plots, period totals, physical assumptions and original field comparison retain the [1.2.1 review](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/ed4c4779eb63c1e8ded61b7debd0d4f094f7741d/docs/release-notes/wepp_forest_rs_261219/publication-review.md). The report separates those comparisons from the 1.2.2 file checks. Output identity tests reproducibility. Independent field evaluation remains open.
- RN-11 describes the full-buffer path, numeric order, final flush and temporary storage. The buffer count rounds up the single-element observation budget. The observed disk peaks are samples. The [measurements](../../work-packages/20261218_hillslope_batch_performance/measurements.csv) support the two speedup ratios and account for higher memory use on the longer history.
- The [qualification record](../../work-packages/20261218_release_122/package.md) identifies versions, commands, external test skips and the exact comparison criteria. Each benchmark inventory must match the original paths and hashes. Version and executable checks distinguish the reissue from 1.2.1 despite the shared filenames.

## Disclosure review

The new numerical table uses aggregate elapsed times, disk samples and file counts from the public performance study. The storage equation derives from the shipped buffer bound. No new field records, private decks, raw logs, external graphics or legacy code excerpts accompany this revision. The five figures and source tables are unchanged. The existing disclosure record applies to those assets. The manifest uses public links and executable hashes.

Gitleaks 8.30.1 reported no matches for the 598 commits reachable from the source, the clean export or the downloaded native artifacts with archive depth three. The distribution review covered the new dependency notices and the changed files. These checks do not determine rights or institutional approval. WEPPpy handoff, deployment and any DOI registration remain separate.

## Document and artifact checks

The draft uses the unchanged canonical layout. Compared the title, contents and body with 1.1.1 revision 1.1. Inspected the pages, equations, units, table headings, extracted commands, links and bookmarks. Verified the package version and the source, behavior and previous report baselines. The [input list](inputs.sha256) covers the TeX, figures, scripts, change register and numerical summaries. The [PDF list](SHA256SUMS) includes the earlier editions.

The final report has SHA-256 `63f86c340988f4feb377ef627500a9526e7ffb74d645434205c91aeb5d04eefb`. Both draft and issued PDFs have 20 US Letter pages, the same eleven bookmarks, the same external links and no attachments. The extracted text differs only in status and revision. Two clean builds reproduced the issued bytes. All source inputs passed the Git clean-filter byte check. Release-note lint passed for the full collection and the canonical 261219 report.

## Signoff

| Role | Reviewer | Date (UTC) | Scope and disposition |
| --- | --- | --- | --- |
| Scientific review | OpenAI Codex | 2026-12-19 | Author checks of baseline separation, simulation claims, units and interpretation |
| Numerical and software review | OpenAI Codex | 2026-12-19 | Verified the implementation, comparison inventories, platform evidence and storage arithmetic |
| Disclosure review | OpenAI Codex | 2026-12-19 | Checked the change register, sources, assets, metadata and public links |
| Release note approval | OpenAI Codex under owner delegation | 2026-12-19 | Approved draft 1.1-draft for issue as revision 1.1 |
| Independent human review | Open | — | No independent signoff recorded |
