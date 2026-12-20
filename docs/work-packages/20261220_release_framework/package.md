# Publish WEPP-Forest with vendored source and a version DOI

**1.3.2 released · December 20, 2026** · [Specification and compliance matrix](../../requirements/release-framework.md) · [Tracker](tracker.md) · [Implementation plan](prompts/active/implementation.md)

See the [1.3.1 rehearsal](rehearsal.md) and [operator runbook](../../../release/source-distribution.md).
See [1.3.2 qualification](tracker.md#132-qualification) for the publication evidence.

## Outcome

A scientist can open the notice shipped with either executable, download
the complete matching source without credentials, rebuild offline with
the documented tools and cite the archived version. A maintainer can
repeat the release, recover from an interrupted upload and demonstrate
what was checked to the University of Idaho and NASA.

## Scope and ownership

The release maintainer owns the path from the existing [native qualification](../../../release/README.md#native-build-and-comparison)
through vendoring, source archive testing, GitHub publication, Zenodo
verification, bundle finalization, anonymous checks and preservation.
Reuse the enabled GitHub integration. Generate the [version index](../../../release/DOIS.md)
beginning with [1.3.2](../../requirements/release-framework.md#first-doi-release).
Versions through 1.3.1 predate enablement and require no DOI backfill.

The release owner authorizes public changes. The PI and university retain
decisions about rights, funding scope, catalog reporting and disclosures.
Record the status of each decision separately. Keep private evidence out
of this public repository. The owner authorized 1.3.2 publication after PR 29. Downstream deployment remains separate.

## Pre-Zenodo withdrawal

The maintainer chose to [withdraw the 18 binary attachments](withdrawal.md)
from the six pre-Zenodo GitHub releases. Keep the releases public and
preserve access to matching source. This one-time operation is independent
of publishing 1.3.2 and replacing the WEPPpy development pair.

## Acceptance

- Rehearse with 1.3.1 locally and retain the measured cost and negative
  tests. Repeat qualification with the actual 1.3.2 source archive on
  all three native targets. Keep the rehearsal outside publication.
- Show a delayed DOI can be resumed safely and a mismatched record cannot
  be promoted. Recheck extracted final bundles against the original native
  results. Preserve the approved scientific record.
- Once 1.3.2 publication is authorized, prove anonymous source access, DOI
  resolution, matching archive contents and successful native runs from
  downloaded artifacts. Exercise recovery. Keep live verification open
  until an actual release supplies that evidence.
- Verify all 18 former binary URLs are unavailable and the six release
  pages, tags, source downloads and 16 retained attachments are intact.
  Record the withdrawal notices and corrected download links. Exclude
  pre-Zenodo builds from DOI generation.
  Record the disposition of security, license or award issues separately.

## Follow-up in WEPPpy

The [WEPPpy repository](https://github.com/rogerlew/wepppy/tree/master/wepp_runner/bin)
separately exposes the 261220 pair. Removing GitHub release attachments
leaves those copies and their source access obligations in scope for
WEPPpy review. For the separate effort in `/workdir/wepppy`, use the
[1.3.2 record](../../../release/records/wepp_forest_rs_261221.json),
[downloads and checksums](https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/tag/wepp_forest_rs_261221)
and [sidecar fields](../../requirements/release-framework.md#binary-bundle-and-identity).
The x86-64 GNU Linux archive contains `wepp_forest_rs_261221` and
`wepp_forest_rs_261221_hill`. Their SHA-256 must both match
`a91be388edbbba1c7a13573a3975da9a6392a6e904f6d6b1e66bbe74e98a6149`.
Check both JSON files for `10.5281/zenodo.25455425` and keep the shared
`wepp_forest_rs_261221_SOURCE.txt`, notes, license and attribution files.
Replace the sole development pair, `wepp_forest_rs_261220` and its
`_hill` companion, together with their metadata. Verify that both new
sidecars identify the same 1.3.2 version DOI and retain the previous revision for
rollback. That effort also owns preserving source directions in
downloads, recording run provenance, exposing source and citation in
WEPPcloud and reports, reviewing §13 for the deployed integration and
testing deployment and rollback. This package changes no downstream
runtime, worker, model parameter, production service or data schema.
