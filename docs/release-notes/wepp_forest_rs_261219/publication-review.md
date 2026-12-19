# Publication review for WEPP-Forest 1.3.0

## Owner decision

The release owner delegated report approval to OpenAI Codex on December 19, 2026 UTC. The [review draft](wepp_forest_rs_261219_release-notes-r1.2-draft.pdf) covers the [operator notes](../../../release/wepp_forest_rs_261219_release_notes.md) and the 1.3.0 pair. Approval awaits the complete release replay and document checks.

## Scientific and software review

The [previous review](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/e04d156c2353b7eb943e2d730803d5da6f7d95e7/docs/release-notes/wepp_forest_rs_261219/publication-review.md) identifies the original studies and batch trials. RN-12 compares normalized supply and corrected load with an independent exit calculation. The native control prescribes that exit. RN-13 uses the public example coefficients. Checked water and sediment conversions, unrounded dissolved and particulate sums, bed origin and the distinction between dry sediment and pollutant mass. No field calibration is claimed.

The [qualification](../../work-packages/20261219_release_130/package.md) records platform agreement, replays and skips. The register includes earlier branch history, integration, release tooling and the superseded preparation. The [manifest](publication-manifest.json) identifies the exact build and six role digests.

## Disclosure and document checks

Checked the numerical source, licensing files, metadata, links and aggregate results. The report contains no private project files. Gitleaks reported no matches in the 617 commits reachable from the tested source or the three native candidate artifacts. Compared the title, contents and body against revision 1.1 of 1.1.1 and inspected the rendered draft. The canonical layout remains unchanged. This decision covers the report only. The owner requested binary publication and Forest deployment separately.
