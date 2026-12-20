# Deliver native WEPP-Forest releases with rebuildable source and verified citations

This living plan belongs to the [release framework package](../../package.md).
Keep [the tracker](../../tracker.md) and this plan current together.

## Purpose and user outcome

A user holding an extracted binary pair can identify the exact build,
download its matching source, run both examples offline with a local
toolchain and cite the correct archived version. The release maintainer
can prove those properties from downloaded artifacts and safely resume
an interrupted release. The [specification](../../../../requirements/release-framework.md)
defines the acceptance contract.

## Progress

- [x] (2026-12-20 14:04Z) Reviewed release machinery and six GitHub tags. Drafted the specification, compliance matrix, inventory and implementation package.
- [x] (2026-12-20 14:06Z) Verified the six remote tag mappings, both release-note lint modes and 14 release-tool tests.
- [x] (2026-12-20 14:13Z) Confirmed the 261220 development pair and the owner's 1.3.2 DOI boundary.
- [x] (2026-12-20 14:18Z) Verified the six pre-Zenodo release IDs and 18 platform asset IDs, names and published digests. No remote changes.
- [x] (2026-12-20 14:24Z) Withdrew the 18 listed attachments. Verified public records, source links and hashes for 16 retained uploads.
- [x] (2026-12-20 14:28Z) Packaged the 1.3.1 source with 118 vendored registry crates.
- [x] (2026-12-20 14:36Z) Rebuilt and replayed the source archive on all three native hosts.
- [x] (2026-12-20 14:39Z) Staged three rehearsal pairs. Tested the DOI verifier and retry logic with fixtures and rejected rehearsal indexing.
- [x] (2026-12-20 14:41Z) Recorded withdrawal and tooling security checks and documented the release procedure.
- [x] (2026-12-20 14:42Z) Both repackaged roles passed on all three hosts.
- [x] (2026-12-20 14:46Z) Verified interrupted vendoring, delayed DOI recovery and preview safeguards. All 57 tool tests passed.
- [x] (2026-12-20 15:06Z) Qualified the 1.3.2 source locally with networking disabled. The pinned container matched the three-year CSV.
- [x] (2026-12-20 15:18Z) Qualified all three native targets and the vendored source. Published only the source asset.
- [x] (2026-12-20 15:23Z) Verified the two DOIs, exact project rights and both archive digests. Compared the Zenodo snapshot with Git.
- [x] (2026-12-20 15:31Z) Verified all six assets and native downloads, generated the first DOI entry, promoted 1.3.2 and prepared the WEPPpy handoff.

## Surprises & Discoveries

The 1.3.1 lockfile lists 118 registry packages. The release tree has no
vendor directory. Existing target notice generation examines only a
platform-filtered package list. Three releases share the same six-digit
stem. The release-note linter also requires an abstract summary to link
only to its report README. These facts determine how to inventory sources,
key records and present citations.

The original archive inherited the operator's UID and GID. Rootless
extraction failed to apply them. Normalized metadata produced identical
source digests in independent local and hosted builds. The rebuilt Linux
program matched all four reference datasets despite a different digest.

A failed webhook response coexisted with a successful archive. The DOI
badge identified the record before search did. The legacy license
label required direct confirmation in Zenodo's SPDX representation.

## Decision Log

On December 20, 2026 the maintainer chose dependency vendoring and
separate WEPPcloud follow-up. The design uses the enabled integration
and publishes source before binaries so the final bundles can contain
a verified version DOI without rebuilding or moving a tag. GitHub serves
the complete source. Zenodo preserves the tested repository revision.
The two archives require separate hashes.

The maintainer confirmed on December 20 that Zenodo enablement followed
1.3.1. Start DOI publication with 1.3.2 and omit retrospective deposits.
WEPPpy use was confined to development. GitHub archive availability is
a separate source access consideration. See the [baseline](../../tracker.md#baseline).

On December 20 the maintainer selected attachment removal to retire
development downloads without losing release pages, tags or scientific
evidence. Keep the WEPPpy copies and the 1.3.2 publication separate.

On December 20 the maintainer authorized tooling and offline rehearsal
and reserved 1.3.2 publication. Separate the network-bound artifact
fetcher, local verifier, finalizer and readback tool so the build never
needs publication credentials. Keep the hosted reconstruction opt-in.

After the merge of PR 29 on December 20, the owner authorized the 1.3.2
release. Use the next free identifier 261221 because the 1.3.1 roles already
use 261220. Require the new daily report in the native check. Retain the
21-table check when replaying 1.3.1.

## Outcomes & Retrospective

Milestone 0 complete. The six published releases retain all source and
scientific links. After initial cache hits, all 18 original binary URLs
returned HTTP 404. See the [withdrawal evidence](../../withdrawal.md#outcome).
[Rehearsal results](../../rehearsal.md) cover the offline build,
candidate retrieval, examples, local staging, failure checks and limits.
The [1.3.2 evidence](../../tracker.md#132-qualification) covers live DOI verification, native downloads and the separate WEPPpy handoff.

## Context and orientation

Work in a task checkout of `wepp-in-the-woods/wepp-forest-rs` based on
the current remote default. Paths below are relative to its root.
Read `AGENTS.md`, `docs/release-checklist.md`, `release/README.md`,
`docs/release-test-governance.md` and `docs/software-management.md`.
The read-only `.github/workflows/build.yml` builds one Rust program per
platform, tests it and stages it twice with separate role names.
`tools/release_candidate.py` writes candidate archives and comparison
evidence. `tools/release_sidecars.py` writes JSON next to each program.
A release tag names a specific Git revision. A DOI is the persistent
identifier of an archived object. The concept DOI covers all versions
and cannot identify an exact release.

## Plan of work

### 0. Withdraw the development binary attachments

Follow the [withdrawal inventory and procedure](../../withdrawal.md)
for the six named GitHub releases. Compare the current IDs, filenames
and digests to the inventory, retain verified recovery copies by full
tag and complete the withdrawal section of the security review. During
authorized execution remove only those 18 assets. Preserve release pages,
tags, source downloads and all other uploads. Replace stale download
directions with the withdrawal notice and correct active documentation.
Record per-release anonymous readback and any recovery actions in the
tracker. Never restore intentionally withdrawn assets as a side effect
of a later release retry. Local source rehearsals use Git tags and remain
independent of this operation.

### 1. Package complete source without touching the checkout

Use `tools/release_source.py` and `tools/test_release_framework.py`.
Accept a full source tag, independently recorded commit and unused output
directory. Start with a local dry run of the existing 1.3.1 tag. Check the
peeled commit and Cargo version. Export tracked files to temporary storage,
preserving executable modes. Reject unresolved external inputs or missing
workspace, embedded or test files. Capture `cargo vendor --locked vendor`
output and install relative Cargo source configuration safely. Inspect
the locked dependency set across platforms, including build dependencies,
against the actual vendor tree and manually resolve missing license texts.
Retain the package inventory, instructions, prerequisites, source archive
and checksum. Exclude the output directory from its own inputs.

Run the rehearsal under Concrete steps. Test a wrong tag, lockfile drift,
conflicting Cargo configuration, missing license and failure midway through
vendoring. A failed run leaves no publishable archive or source changes.
Record archive size, elapsed time and remaining native requirements.

### 2. Prove offline reconstruction and native parity

Use the release-only verification entry point in `tools/release_verify.py`.
Reuse the target matrix in `.github/workflows/build.yml` with read-only
permissions. Provision Rust 1.92.0 for the rehearsal and use the release's
recorded toolchain thereafter. On Linux x86-64 GNU, Windows x86-64 MSVC
and Apple Silicon use the same checked archive in a clean extraction.
Disable network access during reconstruction, isolate Cargo home, use
an empty target directory and exclude parent configuration. Document
the host isolation method and retain any platform limitation as open.
Run the frozen commands below and exercise examples **from the extraction**.
Pass the extracted root explicitly to the `exercise` helper.
Ensure that no checkout fixture can conceal an omission from the archive.

Compare the 1,095 hillslope records, 365 connected daily records, sediment
and water evidence and 21 Parquet outputs with the qualified run. Reuse
`tools/compare_candidates.py` for cross-target comparison. Removing a used
crate or embedded input must cause an offline failure. Record timings
separately from normal CI. Keep the long manual studies out of this job.

### 3. Verify the DOI and finalize the pairs

Implement `tools/release_distribution.py` with local rehearsal and
read-only verification as the defaults. Use GitHub release metadata,
the tested run and the Zenodo version record as independent inputs.
Stage recorded fixture responses in tests. Reject a concept DOI, wrong
project, tag, revision, license, authors, missing files, conflicting
versions and download corruption. Match the normalized snapshot contents
to the tagged tree and replay with vendored inputs. Keep both digests.
A missing record must pause finalization with the tag and retry action.

Extend `tools/release_sidecars.py` to share metadata validation across
candidate and final packaging. Retain candidate bytes unchanged. From
verified staging copies produce both final JSON files, one shared
`_SOURCE.txt`, notes, citation, notices, per-platform archives and
`SHA256SUMS`. Keep six-digit role names, including Windows `.exe.json`.
Check both roles against the original executable digest and capabilities,
compare the five added fields across all targets and exercise the extracted
pair on its host. Check the abstract-summary exception and verify links
from outside the checkout. Reject mixed runs, duplicate tags, stale
hashes, missing notices and changed programs in focused tests.

### 4. Rehearse and control publication

Keep package preparation and verification unprivileged. Add an explicit
operator procedure to `release/README.md` using the existing GitHub CLI
and the enabled Zenodo integration. Separate read-only inspection from
each approved public write. Check permission scope and current immutability
settings before creating a release. Never run downloaded code in a process
holding publication credentials. Cover archive path handling, artifact
substitution, secret exposure and rollback in the [security review](../../security-review.md)
before live use. Rehearse with local fixtures and no live writes.

Exercise the sequence with an interrupted upload and delayed DOI. For
1.3.2 repeat the source build and native checks at the newly qualified
commit. Derive the actual tag and filenames from the release inputs.
Keep 261220 and its rehearsal artifacts out of the publication path. Publish
the tested source tag and vendored archive first only when authorized.
Verify the Zenodo record and source accessibility before exposing binaries.
Only upload missing approved assets if existing bytes agree. Confirm
the source link appears beside all three downloads. Record anonymous
readback and recovery results. Do not alter immutable settings, publish
to crates.io, submit agency reports or deploy services.

### 5. Preserve 1.3.2 and prepare the WEPPpy handoff

Start `release/records/` with the verified 1.3.2 record keyed by full tag.
Generate the DOI entries in `release/DOIS.md` from verified records and
check for stale output. Preserve the earlier commit reference table.
Test that no version through 1.3.1 is queued for deposit or marked
as missing a DOI. Keep the three 261219 tags distinct.

Hand off the verified 1.3.2 release record and artifacts for the separate
`/workdir/wepppy` package. Its first task is to replace the only vendored
development pair, `wepp_forest_rs_261220` and its hillslope companion,
together with their metadata. Supply examples for verifying the new
pair's matching DOI and hashes and recovering the old pair from its
recorded revision. Leave WEPPcloud integration in that repository.

## Concrete steps

Run the following from the Rust repository root. The historical tag is a read-only fixture.
Use an unused scratch directory outside the checkout.

    work=$(mktemp -d)
    tag=wepp_forest_rs_261220
    commit=47cd1fc784a06b3654b8e2696364c5c6b9d7cc2b
    git rev-parse "$tag^{}"
    python3 tools/release_source.py --tag "$tag" --commit "$commit" --output "$work/source"
    (cd "$work/source" && sha256sum -c SHA256SUMS)
    mkdir "$work/extracted"
    tar -xzf "$work/source/${tag}_source.tar.gz" -C "$work/extracted" --strip-components=1

In a network-disabled Bash session on the native host with the toolchain
already installed, run from the extraction. Preserve the toolchain path
before changing Cargo home. On Windows use native paths for Cargo.

    cd "$work/extracted"
    export RUSTUP_TOOLCHAIN=1.92.0
    TARGET=$(rustc -vV | tr -d '\r' | sed -n 's/^host: //p')
    export CARGO_HOME="$work/empty-home" CARGO_TARGET_DIR="$work/empty-target"
    cargo build --release --frozen --target "$TARGET"
    cargo test --workspace --frozen --no-fail-fast --target "$TARGET"
    "$CARGO_TARGET_DIR/$TARGET/release/wepp-forest-rs" run examples/delicate-game/p1.run.toml > "$work/daily.csv"
    wc -l "$work/daily.csv"

Expect 1,096 lines including the header. Run the connected example as
in milestone 2. In a fresh shell from the checkout, use the following
for each applicable milestone. The [operator commands](../../../../../release/source-distribution.md)
cover candidate retrieval, native replay, staging, upload preview and
anonymous readback. Retain checksums as in the [evidence](../../rehearsal.md).

    python3 -m unittest discover -s tools -p 'test_release*.py'
    python3 tools/lint_release_notes.py
    python3 tools/lint_release_notes.py --canonical wepp_forest_rs_261215
    uv run --locked --group release cffconvert --validate

## Validation and acceptance

Run the existing native workflow and Cargo package dry run. Download all
three artifacts from one successful run and run
`python3 tools/compare_candidates.py "target/results-$RUN_ID"` after
`gh run download "$RUN_ID" --pattern 'candidate-*' --dir "target/results-$RUN_ID"`.
Require zero differences. Validate downloaded release assets against the
record, including source extraction and native example results. Simulated
publication proves local behavior only. Keep the live milestone open until
an authorized release passes its public readback.

## Idempotence and recovery

Use fresh staging directories. Resume by full tag and recorded hashes.
Never move a tag, silently overwrite a published file or duplicate a
deposit. Stop on conflicting state. Restore missing source access from a
retained copy and suspend affected binary distribution until verified.
Keep prior verified DOI releases available and issue corrections under a
new version. Record the affected URLs, checks and recovery time.

## Artifacts and notes

Keep a sanitized evidence summary and security review beside the tracker.
Preserve hashes, build logs, inventory, archive contents comparison,
native results, timings, public URLs and recovery evidence with the release.
Keep credentials, private institutional records and bulk archives out of Git.

## Interfaces and dependencies

Use Cargo, the existing native hosts, Python standard library, Git, the
existing GitHub CLI and the enabled Zenodo integration. Preserve
`wepp-binary-release-metadata-v1`. Add `source_tag`, `source_doi`,
`source_url`, `source_sha256` and `license` only to verified public pairs.
The record links those fields to the full source commit, tested version,
native run, target digests, Zenodo snapshot digest and verification dates.

Created December 20, 2026 to turn the source distribution decision into
independently verifiable milestones before any publication.

Revised December 20, 2026 after the maintainer confirmed the enablement
date relative to 1.3.1 and the development-only WEPPpy history.

Revised December 20, 2026 to scope the one-time GitHub withdrawal to the
verified attachment IDs and preserve the six releases and source access.

Revised December 20, 2026 to capture the implemented tools, offline and
native evidence, and the boundary before authorized public release.
