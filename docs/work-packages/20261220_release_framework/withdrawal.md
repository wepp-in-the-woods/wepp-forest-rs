# Withdraw pre-Zenodo binary attachments

**Completed · December 20, 2026** · [Package](package.md) · [Tracker](tracker.md) · [Security review](security-review.md)

Retire the development binaries from GitHub Releases while keeping the
six release pages available for citations and source access. This is a
one-time operation in `wepp-in-the-woods/wepp-forest-rs`. Exclude 1.3.2
and all later releases. Do not delete, unpublish or recreate any release,
change a tag, rewrite history or trigger a retrospective Zenodo deposit.

## Exact scope

The December 20, 2026 inventory identifies the GitHub release ID and
the three uploaded asset IDs removed from each release.
Use the full tag and ID together. The three 261219 builds share filenames.

| Version | Full tag | Release ID | Linux | Windows | macOS |
| --- | --- | --- | --- | --- | --- |
| 1.1.1 | `wepp_forest_rs_261217` | 485822144 | 893913797 | 893913792 | 893913793 |
| 1.2.0 | `wepp_forest_rs_261218` | 486929744 | 897515887 | 897515891 | 897515894 |
| 1.2.1 | `wepp_forest_rs_261219` | 488718762 | 904123468 | 904123458 | 904123466 |
| 1.2.2 | `wepp_forest_rs_261219-1.2.2` | 488867978 | 904871074 | 904871080 | 904871086 |
| 1.3.0 | `wepp_forest_rs_261219-1.3.0` | 489289143 | 906941414 | 906941415 | 906941416 |
| 1.3.1 | `wepp_forest_rs_261220` | 489635673 | 908669851 | 908669856 | 908669854 |

For each row, the filename prefix is `wepp_forest_rs_<YYMMDD>`.
The respective suffixes are `-x86_64-unknown-linux-gnu.tar.gz`,
`-x86_64-pc-windows-msvc.zip` and `-aarch64-apple-darwin.tar.gz`.
Never select assets by extension or a wildcard. Keep all 16 other uploads
(six checksum files, six Markdown summaries and four scientific PDFs)
and both GitHub-generated source downloads per tag. Preserve the original
checksums as historical evidence, including entries for withdrawn files.

## Execution and evidence

1. **Inventory before any write.** The release operator reads each tag
   with `gh api "repos/wepp-in-the-woods/wepp-forest-rs/releases/tags/$tag"`.
   Compare the release ID, tag, [commit](../../../release/DOIS.md#builds-before-zenodo-enablement),
   asset IDs, exact names and digests with the table and each release's
   `SHA256SUMS`. Confirm matching source remains accessible. Stop on
   conflicting inventory or release protection. Save the original body,
   asset URLs and metadata. Retain a private recovery copy of the archives
   by full tag and verify the downloaded bytes against the checksums.
2. **Withdraw by asset ID.** During authorized execution, remove only
   the listed attachments, one release at a time. Recheck identity before
   each deletion. Log tag, ID, checksum, UTC time and outcome. Update the
   release body to remove obsolete platform download links and install
   directions. Keep the source, notes, checksum and scientific links.
   Use the notice below after verifying removal. Correct current README
   download labels and active documentation links while leaving issued
   summaries and reports unchanged.
3. **Verify anonymously.** Re-read all six published pages and tags.
   Confirm all 18 IDs are absent and all former download URLs fail to
   return archive bytes. Record final HTTP statuses after redirects.
   Treat authentication failures, throttling and transient errors as
   inconclusive. Verify retained uploads against their original hashes,
   and test each source link and generated source archive. Check that
   the six commits, release IDs and release status are unchanged.
4. **Resume safely.** After interruption, reconcile each ID against the
   saved inventory and removal log. Skip confirmed removals. Stop on
   replacement assets or unexplained differences. Report partial results.
   If a retained file was removed accidentally, stop, notify the owner,
   restore verified bytes under the original name with authorization and
   check all links. A replacement upload can have a different asset ID.

Use this notice after verifying withdrawal.

> This development build predates Zenodo archiving. We withdrew the
> precompiled binaries from this GitHub release. The source, release
> notes and historical checksums remain available.

Record the before and after inventory, link checks, exceptions and
evidence location in the [tracker](tracker.md). Keep matching source
available for existing recipients. The separate [WEPPpy handoff](package.md#follow-up-in-wepppy)
covers the publicly accessible 261220 copies in that repository. This
operation changes only GitHub Releases in the Rust repository and its
current documentation.

## Outcome

On December 20, 2026 from 14:22:00 to 14:22:47 UTC, the release operator
removed the 18 listed attachments and posted the notice on each release.
The six release IDs, publication dates, tags and commits were unchanged.
No release was created, deleted or unpublished.

Anonymous checks initially returned cached bytes. A repeat check at
14:24 UTC without query parameters verified the notice on all six
canonical pages and HTTP 404 for all three original binary URLs per row.
Each matching commit archive and both generated tag archives per release
responded with HTTP 200. The 16 remaining uploads downloaded with the
original SHA-256 values. No tag, report, checksum or WEPPpy file changed.

The operator retained the original releases, all 34 uploads, before and
after metadata, timestamped asset log and anonymous checks in the private
recovery directory `pre-zenodo-20261220.tLAx7eN1` outside this repository.
Use each retained release's SHA256SUMS to verify the archived bytes.
