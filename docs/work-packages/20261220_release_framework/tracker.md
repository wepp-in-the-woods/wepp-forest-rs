# Release framework tracker

**1.3.2 released · December 20, 2026** · [Package](package.md) · [Plan](prompts/active/implementation.md) · [Specification](../../requirements/release-framework.md)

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
| Source preparation | Verified | 118 crates, matching local and hosted digest and isolated Linux build. Missing crate and embedded input checks in rehearsal. |
| Native verification | 1.3.2 rebuilt on three hosts | Rebuilt and repackaged roles matched the four datasets on Linux, Windows and macOS. |
| Zenodo and finalization | Verified | [Two verified archives](#doi-and-source-readback), six sidecars and three notices |
| Distribution and recovery | Verified | [Security review](security-review.md), retry fixtures and [native readback](#native-bundle-checks). |
| Preservation and handoff | Ready for WEPPpy | [Release record](../../../release/records/wepp_forest_rs_261221.json), generated index, recovery copy and [replacement instructions](package.md#follow-up-in-wepppy) |
| Institutional decisions | External | PI and university record scope, rights, acknowledgment and reporting status separately |

For each stage append the tested commit, command, date, result, limitations
and durable evidence link here. Update the plan at the same time. Keep
large artifacts outside Git. See [rehearsal evidence](rehearsal.md) and the
[operator runbook](../../../release/source-distribution.md). See the [1.3.2 qualification](#132-qualification) for the live evidence.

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

## 1.3.2 qualification

The owner authorized release after PR 29. The tested candidate
`68f562e33b2a3d85806628cc7fb056eae4a0d7b7` is based on `d3fe611`.
The next free code was 261221. The actual build date was December 20 UTC.
See the [security review](security-review.md#132-release-review-on-december-20-2026).

[Native qualification](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/50641056058)
passed for Linux, Windows and Apple Silicon. Each host passed 612 Rust
tests and ignored four that require external histories. Two of 57 Python
tests skipped on the hosted Linux runner. Locally 57 passed in 4.61 s
using the downloaded Linux CLI. Cargo formatting, packaging and the publish
dry run succeeded. All four numerical datasets matched. The daily channel
report brings the connected example to 22 tables. The [release notes](../../../release/wepp_forest_rs_261221_release_notes.md)
describe the tracing controls and stock checks.

The [runbook](../../../release/source-distribution.md) applies with
`tag=wepp_forest_rs_261221`, the candidate commit above, `run=50641056058`,
the shared 261221 notes and `release_date=2026-12-20`. The archive contains
118 locked crates. It took 29.60 s to prepare and occupies 239,256,741 bytes.
The local and [hosted source](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/50641816957)
SHA-256 was `a0e541849a156c8de065d3634d30d095c199cd8469128b7a1f8ab4d93ab3ec93`.
Using Rust 1.92.0 under `unshare -Urn` with empty Cargo home and target
directories, the frozen release build took 78.05 s. Workspace tests
took 88.81 s and reproduced the native pass and skip counts.

The [optional container](../../../release/README.md#optional-reproducibility-container)
produced the same 1,095-row CSV as the native candidate and local rebuild.
The Linux amd64 image ID was
`sha256:2d25c66e57108deb27eb14c5999c3714f0e4f98e145dc08db578390435b8af99`.
The CSV SHA-256 was
`d57fe05a03b22a57d215db68b65cb03c760ecb63b74c915aa7fee76c712409a6`.
The image ran without networking on a read-only filesystem. No image was published.

For the [one-channel example](../../run-files/v1/README.md), keep the
generated pass and reroute into empty directories with tracing enabled
at 0, 100 and 20,000 kg. Compare every shared Parquet file byte for byte
with the default, check threshold metadata, divide delivery by each
denominator and reconcile the daily bed with the sediment budget. Repeat
with −1 kg and confirm rejection before output creation. The local rebuild
and the downloaded Linux candidate passed all four cases.

For baseline comparison, use the retained 1.3.1 qualification artifacts
from run 50568867412. Compare `daily.csv`, `events.csv`, `water.csv` and
`budget.csv` by target. All 12 matched byte for byte. Replay both Linux
pairs with their respective extracted inputs. All 21 previous Parquet
files, the manifest and the reporting receipt matched. The default run
added only `sediment.channel.daily.parquet`.

### DOI and source readback

All three native rebuilds from the same archive reproduced the four
candidate datasets. Hosted jobs used fresh Cargo directories and frozen
commands. Linux also passed the separate OS-isolated check using the
downloaded source and `--check-pair`. That replay covered both roles
rebuilt from source and both repackaged original executables.

The [GitHub release](https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/tag/wepp_forest_rs_261221)
initially offered only source at 15:18:04 UTC on December 20. The publication event
returned HTTP 500. A single redelivery after the retry interval returned
409 with an existing receipt. Public search initially showed no record.
The [repository badge](https://zenodo.org/badge/1489614119.svg) identified
[version 1.3.2](https://doi.org/10.5281/zenodo.25455425). Zenodo's creation
time preceded the redelivery. The [concept DOI](https://doi.org/10.5281/zenodo.25455424)
also resolved. There was one release, one tag and one version record.

Zenodo identified Roger Lew, University of Idaho, the software type,
release date and full tag. Its legacy API used `apgl-v3`. Both the
InvenioRDM record and [DataCite registration](https://api.datacite.org/dois/10.5281/zenodo.25455425)
reported SPDX `AGPL-3.0-only`. The operator tool now checks the
InvenioRDM identifier, DOI and sole SPDX right before accepting that
legacy label. The updated local suite passed 58 tests with the native
Linux candidate, including rejection of a different DOI or license.

The anonymous vendored source matched the staged digest. Zenodo's ZIP
passed the repository checksum and all 12,692 tracked files matched Git
blobs at `68f562e`. ZIP SHA-256
`361d4dbbd2b3332d0114f5a606a25307cd6abf81a932976f7f3cf9a70ccd45ab`.

With only the vetted `vendor/` and `.cargo/` added to that ZIP, a fresh
frozen Linux release build in a network namespace took 71.33 s. Its CSV
matched the qualified candidate byte for byte.

### Native bundle checks

The [final staging run](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/50643236540)
used the source artifact from 50641816957, candidates from 50641056058
and Zenodo record 25455425. The release-specific
[read-only workflow](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/bc79040c276f7764ede1844d748f1344838791d8/.github/workflows/build.yml)
runs on a verification branch. It keeps the ordinary build workflow on
main unchanged. Each hosted platform extracted the staged archive,
checked both executables against their original digests and capabilities
and matched all four datasets. The operator verified the staging artifact
digest and all five checksum entries. Local inspection confirmed the
six JSON sidecars, three notices, complete license sets, executable
modes, byte-identical notes and valid CFF citations.

The upload preview rechecked the two archive downloads, version DOI,
public tag and release links. It listed exactly five missing assets.
The operator left the source untouched and attached the matched pairs,
shared notes and checksums. Initial anonymous API readback still showed
the earlier asset set. Both release ID and full tag showed six assets
within ten seconds. No uploads were repeated.

The [anonymous native download run](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/50643782765)
retrieved each archive directly from GitHub Releases on its target host.
Each passed digest, extraction, role, capability and replay checks.
The three hosts reported zero differences for the 1,095 hillslope days
and 365 connected days across all four datasets. The
[verification branch](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/421b3b8759ebf96b9720e0cbcfcc8352990ee350/.github/workflows/build.yml)
uses the staging digests for this comparison.

At 15:31 UTC `release_record.py --record` verified public access, tag,
source, Zenodo and all release download digests without credentials.
The [generated record](../../../release/records/wepp_forest_rs_261221.json)
matched the staging record apart from verification time.
`release_record.py --check-index` passed. The owner-authorized operator
then marked 1.3.2 latest and confirmed release ID 490130084 with six
assets. Retain the independent source, Zenodo ZIP, final files, native
receipts, logs and readback checks in the private release evidence
directory `1.3.2.bmLSj5Fd`. The [WEPPpy handoff](package.md#follow-up-in-wepppy)
is a separate task.
