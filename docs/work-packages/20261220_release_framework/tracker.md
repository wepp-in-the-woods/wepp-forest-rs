# Release framework tracker

**Rehearsed · December 20, 2026** · [Package](package.md) · [Plan](prompts/active/implementation.md) · [Specification](../../requirements/release-framework.md)

## Baseline

The maintainer confirmed that [versions through 1.3.1](../../../release/DOIS.md#builds-before-zenodo-enablement)
predate Zenodo enablement. No retrospective DOI work is planned.
WEPPpy use was limited to the development box. On December 20, 2026
the only Rust executables in `wepp_runner/bin/` were the 261220 pair.
Both matched their sidecar SHA-256 values, version 1.3.1 and the commit
below. A retained 261219 notes file is not an installed executable.

The six GitHub release records each listed three platform archives and
reported `immutable=false`. Anonymous byte-range requests for each 1.3.1
archive returned HTTP 206 and the expected archive signature. This checks
availability only. It establishes neither third-party use nor a WEPPcloud
deployment. The release owner should review existing source access
independently of the DOI workflow. Recheck publication settings for 1.3.2.

From the repository root, inspect the rehearsal revision with

    tag=wepp_forest_rs_261220
    git rev-parse "$tag^{}"
    git show "$tag:Cargo.lock" | grep -c '^source = "registry+'
    git ls-tree -d --name-only "$tag"
    git show "$tag:Cargo.toml" | grep -m1 '^version ='

The expected results are `47cd1fc784a06b3654b8e2696364c5c6b9d7cc2b`, 118 registry
entries, no top-level vendor tree and version 1.3.1. The count describes
the lockfile. The set linked into an executable varies by target.
The [release notes](../../../release/wepp_forest_rs_261220_release_notes.md)
record the qualified hashes. Inspect the GitHub release with
`gh api "repos/wepp-in-the-woods/wepp-forest-rs/releases/tags/$tag"`.

## Pre-Zenodo withdrawal

**Completed · 18 of 18 removed.** On December 20, 2026 the
[withdrawal inventory](withdrawal.md#exact-scope) matched the six public
release IDs and 18 platform asset IDs, names and GitHub digests. The six
downloaded `SHA256SUMS` files agreed with those digests. The 16 other
uploads were retained. See the [verified withdrawal](withdrawal.md#outcome)
for anonymous readback and recovery evidence. Both 261220 executables also returned HTTP 200 for anonymous
HEAD requests against WEPPpy master. Track those copies separately.

## Work and evidence

| Stage | Status | Exit evidence |
| --- | --- | --- |
| Specification and documentation | Implemented | [Controls and owners](../../requirements/release-framework.md#compliance-matrix), checklist, guide and version inventory |
| [Withdraw development binaries](withdrawal.md) | Verified | Verified recovery copies, 18 removals, six published pages with notices, retained files and source checks, corrected links |
| Source preparation | 1.3.1 rehearsed | 118 crates, matching local and hosted digest, isolated Linux build, missing crate and embedded input checks |
| Native verification | 1.3.1 rebuilt on three hosts | Rebuilt and repackaged roles matched the four datasets on Linux, Windows and macOS. Repeat for 1.3.2. |
| Zenodo and finalization | Fixtures only for Zenodo | GitHub snapshot proxy, separate hashes, six sidecars, three notices and negative tests |
| Distribution and recovery | Rehearsed locally | Read-only rehearsal, [security review](security-review.md), interrupted publication fixtures. Live readback pending. |
| Preservation and handoff | Open | First verified 1.3.2 record, generated index, recovery copy and replacement instructions for the 261220 pair in WEPPpy |
| Institutional decisions | External | PI and university record scope, rights, acknowledgment and reporting status separately |

For each stage append the tested commit, command, date, result, limitations
and durable evidence link here. Update the plan at the same time. Keep
large artifacts outside Git. See [rehearsal evidence](rehearsal.md) and the
[operator runbook](../../../release/source-distribution.md). The next
release needs its own authorized 1.3.2 qualification and publication.

## Documentation checks on December 20, 2026

From the task checkout based on `bdee4d2`, both release-note lint modes
passed and all 14 release-tool tests passed. The six indexed commits
matched `git ls-remote origin 'refs/tags/wepp_forest_rs*'`. The template
links through the checklist so it also works in a standalone report
fixture. Repeat with

    python3 -B -m unittest discover -s tools -p 'test_release*.py'
    python3 tools/lint_release_notes.py
    python3 tools/lint_release_notes.py --canonical wepp_forest_rs_261215
    git diff --cached --check

Run `markdown-doc lint --path <file>` from this checkout for each changed
Markdown file. The WEPPpy wrapper resolves paths in the other repository.
