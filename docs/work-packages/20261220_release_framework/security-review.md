# Release publication security review

**Pending implementation** · [Package](package.md) · [Evidence tracker](tracker.md)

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

**Disposition pending.** Link findings and retest results here before
recording the release owner's separate publication decision.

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
