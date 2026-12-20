# Release publication security review

**1.3.2 release reviewed** · [Package](package.md) · [Evidence tracker](tracker.md)

Record the reviewed commit, reviewer, date, findings, remediation and
residual risk before authorizing a live run. Keep credentials and private
approval records outside this repository.

| Boundary | Failure to exercise | Evidence to retain |
| --- | --- | --- |
| [Pre-Zenodo withdrawal](withdrawal.md) | Shared filenames target the wrong build or a retry removes retained files. | Match the full tag, release and asset IDs, filenames and checksums before removal. Verify recovery copies, interrupted operation handling, 18 inaccessible binary URLs and intact source and retained uploads. |
| Source staging | A private file, credential, absolute host path or unreviewed dependency enters the download. | Review the extracted inventory, configuration, notices and secret scan. |
| Archive extraction | An unexpected path or link writes outside staging or replaces a role. | Use a disposable test archive and confirm containment and rejection. |
| Candidate to publisher | Another run supplies a substituted binary or source tree. | Reject mixed run IDs, changed digests and mismatched peeled tags. Confirm build jobs cannot publish. |
| Publish credentials | A build script or executable gains access to publishing authority. | Inspect job permissions and logs. Exercise downloads and native programs outside the privileged upload step. |
| DOI and asset recovery | A retry duplicates a deposit, overwrites a release or exposes a binary without its source. | Rehearse delayed records, partial uploads and unavailable source. Verify retained downloads and recovery without republishing withdrawn archives. |

See the [live review](#132-release-review-on-december-20-2026) for the scoped release decision.

## Withdrawal review on December 20, 2026

Codex reviewed the inventory at `a433563` before executing the owner's
withdrawal decision. The six release IDs and tag commits, 18 attachment
IDs, filenames and hashes matched. Downloaded all 34 uploads to a private
directory outside Git and verified their SHA-256 digests. The 18 archive
hashes also matched their respective published checksum files. The six
release pages and all 18 source URLs responded anonymously.

The read-only rehearsal checked the original bodies and asset sets,
including the 16 uploads to keep. The operation targets only the recorded
numeric asset IDs and edits only release bodies. It stops on unexpected
state and logs completed IDs for recovery. All replacement bodies retain
every link unrelated to the retired downloads. No tag or release deletion,
publication, credential export or executable launch is needed.

Withdrawal complete. The [final readback](withdrawal.md#outcome) checked
all retained digests and original download URLs after caches cleared.
No restoration was needed. This review covers withdrawal only.

## Tooling review on December 20, 2026

Codex reviewed `5332264`, `f1e14aa` through `1a7cce1`. The hosted workflow
uses read-only permissions. Only the metadata step receives an explicit
read token. The source job uploads a one-day source artifact, which must
contain only material cleared for sharing. The reconstruction jobs never
upload the rebuilt or repackaged binaries. The release tools use GitHub
read calls for candidate retrieval and anonymous requests for release
verification. Publication remains a separate operator action.

The [rehearsal](rehearsal.md) stopped on missing dependencies and
embedded data. Automated tests reject escaping paths, links, substituted
role bytes, wrong candidate runs, wrong DOIs and conflicting published
checksums. Interrupted upload behavior was tested with local fixtures.
A preview now stops on a missing source asset, absent DOI link or
changed public tag. It rechecks both public downloads before listing
missing uploads. The recovery path preserves matching files. Keep
the receipt and candidate directory under trusted operator control.
An attacker able to rewrite both can substitute the local evidence.

**Disposition for rehearsal** — completed. Inspect the actual source
inventory, archive contents, secrets scan, approvals and access settings
again before any live 1.3.2 publication. No production approval is implied.

## 1.3.2 release review on December 20, 2026

Codex reviewed the owner's release request, candidate `68f562e` from
[PR 30](https://github.com/wepp-in-the-woods/wepp-forest-rs/pull/30) and
the [sediment changes](https://github.com/wepp-in-the-woods/wepp-forest-rs/pull/29).
The public repository permits subsequent release attachments and has an
active Zenodo hook for release events. Publication covers the source and
native pairs. Keep award decisions, institutional filings, deployment
and package registry publication separate.

The [project clearance](../../software-management.md#release-checklist-and-evidence)
covers the existing source and history. The model change adds reporting,
tests and study evidence. The lockfile changed only the project version.
The source inventory lists 118 crates with nonempty license texts. As
in rehearsal, flatbuffers 25.12.19 and r-efi 7.2.0 use their declared
Apache-2.0 option and the bundled Apache text. Preserve the component
notices and the existing NSF acknowledgment.

Gitleaks 8.30.1 with archive depth three found no matches in 683 commits.
All 78 flags in the extracted source were in verified registry inputs.
There were 48 Cargo checksum matches, 25 generated Linux or Windows
constants and five Parquet encryption test fixtures. The flagged files
matched their upstream checksums. No project credential was identified.
Keep raw scan reports and bulk evidence outside Git.

The [native workflow](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/50641056058)
ran with read-only privileges. The downloaded candidate receipts matched
GitHub digests, each executable matched its sidecar and the license and
attribution files matched the source. Scanning the extracted candidates
found no matches. The GitHub commit ZIP, local source and independently
prepared hosted source agreed on all 12,692 tracked files. The two
vendored archives matched byte for byte. The release draft contained
only the source archive with its verified digest.

The final qualification uses GitHub-hosted runners on a separate
release verification branch. The Linux staging step rechecks the public
source and DOI, and passes the final files to the three native jobs as a
one-day Actions artifact. The native jobs have read permissions and run
without publication credentials. Only the operator can attach the
checked bytes to the existing release. Repeat replay on anonymous GitHub
downloads before designating the release as latest.

**Release disposition.** [Native staging and public readback](tracker.md#native-bundle-checks)
matched the tested executables on all three hosts. The operator verified
the exact version DOI, tracked files and vendored source before uploading
the five outstanding files. The initial webhook error and brief API delay
required no replacement release, retag, duplicate deposit or overwritten
asset. The review covers this release. The institution's award and
reporting decisions and the downstream deployment remain separate.
