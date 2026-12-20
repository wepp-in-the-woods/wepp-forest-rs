# Publish WEPP-Forest with vendored source and a version DOI

**Planned · December 20, 2026** · [Specification and compliance matrix](../../requirements/release-framework.md) · [Tracker](tracker.md) · [Implementation plan](prompts/active/implementation.md)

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
and plan historical coverage from the six existing public tags.

The release owner authorizes public changes. The PI and university retain
decisions about rights, funding scope, catalog reporting and disclosures.
Record the status of each decision separately. Keep private evidence out
of this public repository. This package authorizes planning only.

## Acceptance

- Rehearse with 1.3.1 locally and retain the measured cost and negative
  tests. Verify the same vendored archive on all three native targets.
- Show a delayed DOI can be resumed safely and a mismatched record cannot
  be promoted. Recheck extracted final bundles against the original native
  results. Preserve the approved scientific record.
- For an authorized public release, prove anonymous source access, DOI
  resolution, matching archive contents and successful native runs from
  downloaded artifacts. Exercise recovery. Keep live verification open
  until an actual release supplies that evidence.
- Reconcile historical tags, document gaps and retain previous links and
  immutable artifacts. Record the reviewer disposition of any security,
  license or award issues with the appropriate owner.

## Follow-up in WEPPpy

Open a separate integration effort in `/workdir/wepppy` after the first
verified upstream release. Hand off its record, public assets, field
definitions, checksum examples and compatibility cases for legacy pairs.
That effort owns vendoring into WEPPpy, preserving source directions in
downloads, recording run provenance, exposing source and citation in
WEPPcloud and reports, reviewing §13 for the deployed integration and
testing deployment and rollback. This package changes no downstream
runtime, worker, model parameter, production service or data schema.
