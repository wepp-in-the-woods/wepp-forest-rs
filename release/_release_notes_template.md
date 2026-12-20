# WEPP-Forest <version> release notes

Copy to `release/wepp_forest_rs_<YYMMDD>_release_notes.md` after building.
Remove prompts and parenthetical heading markers from the copy.
Use one summary for all native targets and both roles. Identify the UTC
build or release date, version, source branch, full commit, release tag if
issued, toolchain and posture (test-vendored, deployable or rollback-only).

## Executive summary (required)

In one to three sentences, identify the affected users, the practical
change and what they need to do.

## Highlights (required)

Link three to seven consequential changes to their evidence. Lead with
general model behavior, then optional extensions and operator changes.

## Scientific basis (optional)

For physics, accounting or schema changes, distinguish published methods,
model-specific assumptions and numerical safeguards. Link the detailed report.

## Architectural changes (optional)

For structural, interface or gate changes, explain the rationale, audit
path and consumer migration.

## Defect repairs (optional)

For each repaired class, describe discovery, mechanism, remedy, example
inputs, measured result and downstream effect. Link the owning work package.

## Validation (required)

Identify the executed commands, suites and counts, regression and closure
cohorts, and full hillslope and watershed replays. Give inputs, units, dates,
worst departures, totals and unresolved issues. Verify both executable roles,
runtime dependencies and sidecars. Distinguish static review, executed tests,
observations and operator decisions. Record skips with reasons.

## Output schema and downstream compatibility (optional)

For changes to inputs or outputs, cover fields, units, ordering, versions,
defaults, positional and named readers, WEPPpy support and regeneration.

## Legacy parity and rollback (required)

State the behavioral baseline, remaining differences, previous build or
fallback, exact source identity and which inputs, passes and outputs to keep.

## Known limitations and follow-up work (optional)

Include this whenever gaps remain. Explain consequences and link the evidence.

## Operational guidance (required)

Cover installation, target runtimes, pairing, configuration, evaluation,
monitoring and steps for safe rollback.

## Provenance and references (required)

List source revision, compiler, target-specific executable SHA-256 values,
sidecars, build and replay evidence, contracts, prior notes and any approved
report. Identify the absence of an earlier release or DOI explicitly.
For releases following the [public distribution checklist](../docs/release-checklist.md#public-binary-distribution),
link the vendored Corresponding Source download and verified Zenodo
version DOI near the top. Give the source archive SHA-256 separately
from the executable hashes. Keep pending identifiers out of final bundles.

Use one row per target with the target triple and hexadecimal digest in
backticks. Both role names share that executable digest.

| Platform | Target | SHA-256 |
| --- | --- | --- |
| Linux x86-64 | `x86_64-unknown-linux-gnu` | `<digest>` |

Follow the [release checklist](../docs/release-checklist.md#release-note-lint).
Update the top row of the [change log](../change-log.md).
