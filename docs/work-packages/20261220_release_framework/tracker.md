# Release framework tracker

**Scaffolded · December 20, 2026** · [Package](package.md) · [Plan](prompts/active/implementation.md) · [Specification](../../requirements/release-framework.md)

## Baseline

The maintainer reports Zenodo enabled. The [six public releases](../../../release/DOIS.md)
have distinct full tags and no DOI link in their release descriptions at
inventory time. Their GitHub release records reported `immutable=false`.
Recheck the current publication policy before a new release. No historical
DOI or vendored source delivery has been verified by this work.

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
record the qualified hashes. Check each public release with
`gh api "repos/wepp-in-the-woods/wepp-forest-rs/releases/tags/$tag"`.

## Work and evidence

| Stage | Status | Exit evidence |
| --- | --- | --- |
| Specification and documentation | Drafted | [Controls and owners](../../requirements/release-framework.md#compliance-matrix), checklist, guide and version inventory |
| Source preparation | Next | 1.3.1 inventory, archive checksum, size, timings, license review and offline failure cases |
| Native verification | Open | Clean builds, tests and daily comparisons from the same archive on three targets |
| Zenodo and finalization | Open | Verified snapshot, separate hashes, six sidecars, three notices, checked citations and negative tests |
| Distribution and recovery | Open | Read-only rehearsal, [security review](security-review.md), interrupted publication recovery and authorized public readback |
| Preservation and historical coverage | Open | Release records, generated index, recovery copy, backfill disposition by full tag |
| Institutional decisions | External | PI and university record scope, rights, acknowledgment and reporting status separately |

For each stage append the tested commit, command, date, result, limitations
and durable evidence link here. Update the plan at the same time. Keep
large artifacts outside Git. The first action is a local source packaging
rehearsal with no publication credentials.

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
