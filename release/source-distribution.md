# Prepare and check a WEPP-Forest source release

Use the [release checklist](../docs/release-checklist.md) and
[distribution contract](../docs/requirements/release-framework.md) before
public distribution. The commands here prepare files and perform read-only
network checks. They do not create a GitHub Release, upload final assets or
deposit in Zenodo. The examples use the pre-Zenodo 1.3.1 rehearsal.
**Never publish the rehearsal files.**

## Rehearse locally

Use Bash on Linux, Python 3.12, Git, the release Rust toolchain, GitHub CLI
with Actions read access and a clean checkout including tags. Run from
the repository root. Allow several GiB outside the checkout. Keep the
retrieved candidate directory and original run ID together. Actions
artifacts can expire. Preserve these inputs when qualifying a release.

    umask 077
    work=$(mktemp -d)
    export RUSTUP_TOOLCHAIN=1.92.0
    tag=wepp_forest_rs_261220
    commit=47cd1fc784a06b3654b8e2696364c5c6b9d7cc2b
    run=50568867412
    notes=release/wepp_forest_rs_261220_release_notes.md
    python3 tools/release_fetch.py "$run" "$work/candidates"
    python3 tools/release_source.py --tag "$tag" --commit "$commit" --output "$work/source"
    (cd "$work/source" && sha256sum -c SHA256SUMS)
    curl -fLsS "https://github.com/wepp-in-the-woods/wepp-forest-rs/archive/$commit.zip" -o "$work/snapshot.zip"

The fetcher checks the successful native run, all three GitHub artifact
digests and the extracted file inventory. The packager exports the tag
at the independently recorded commit, vendors the locked crates, records
their license files and installs relative Cargo configuration in the export.
Review `offline-build/dependencies.json` and `offline-build/README.txt`
in the archive. Stop on unresolved license, build or distribution questions.
A changed lockfile can require a new notice review.

Run the next commands without publication credentials. On Linux with
unprivileged user and network namespaces available, the following runs
with no external network interface. On another host provision its native
toolchain first and use the corresponding isolated environment. Use each
host's own candidate directory. The verifier uses an empty Cargo home
and target directory, frozen builds and tests, and examples from the
extracted archive. Remove `--check-pair` if the shared notes are still
being written.

    target=x86_64-unknown-linux-gnu
    unshare -Urn python3 tools/release_verify.py "$work/source" \
      "$work/candidates/candidate-$target" --check-pair
    unshare -Urn python3 tools/release_distribution.py \
      --source "$work/source" --candidates "$work/candidates" --run "$run" \
      --notes "$notes" --date 2026-12-20 --rehearsal-zip "$work/snapshot.zip" \
      --output "$work/rehearsal"
    (cd "$work/rehearsal" && sha256sum -c SHA256SUMS)

The ZIP stands in for an archived repository snapshot. Compare every
tracked file against the tested revision. To check the snapshot itself,
extract the verified ZIP into an empty directory, add only the verified
`vendor/` and `.cargo/` from the source archive, repeat the frozen build
and compare the daily CSV with `candidate-$target/daily.csv`. A normal
GitHub ZIP does not include the generated vendor tree.

Inspect the three bundles with `-REHEARSAL` in their names. Both roles keep
their qualified binary digests. Sidecars indicate rehearsal status and
omit `source_doi`. The source notice labels the proposed URL. The index
refuses rehearsal records.

## Run the native matrix

For a reviewed, publicly shareable source tag, dispatch the
[existing workflow](../.github/workflows/build.yml) with the full tag
and a successful candidate run. On the rehearsal example run

    gh workflow run build.yml --ref main -f source_tag="$tag" -f candidate_run="$run" -f check_pair=true

Supplying either identifier selects the source workflow and requires
the other. With no inputs the ordinary native candidate workflow runs.
The source job uploads a temporary **source** artifact for one day.
Three hosted jobs rebuild that archive and compare all four daily datasets
against the original native evidence. With `check_pair=true` the jobs also
repackage and exercise each qualified pair locally. No binary bundles
are uploaded by this path. Check that all three logged source digests
agree with the exact source asset selected for release. Hosted jobs use
Cargo's frozen mode with fresh caches. For OS-level network isolation use
the separate offline procedure above.

## Finalize a future public release

Start again with the actual 1.3.2 or later version, approved tag, tested
commit, candidate run, notes and release date. Resolve the default branch,
record any approved candidate branch and check the remote tag against the
tested commit. Review [publication and recovery](../docs/requirements/release-framework.md#publication-and-recovery).
Keep scientific report approval, publication authority and award reporting
separate. Use a trusted release operator for public writes.

1. Before creating a release, check for existing records and verify that
   post-publication uploads are permitted. On an immutable repository stop.
   On the approved GitHub release, attach only the verified
   `<tag>_source.tar.gz` initially. Include its direct download URL and
   build instructions. Mark binary qualification pending and keep this
   source release off the latest binary recommendation.
2. Wait for the enabled integration. Inspect the published **version**
   record. Record its numeric Zenodo ID in `record_id`. Verify the author,
   date, grant attribution, license, project and version. Check archive
   contents, rebuild the snapshot with the verified vendor tree and replay
   the sample. The verifier currently expects Roger Lew as sole creator,
   AGPL-3.0-only, one software ZIP and the exact GitHub tree or release URL.
   If the legacy API reports `apgl-v3`, the verifier requests the same
   record in InvenioRDM format and requires its sole SPDX right to match
   AGPL-3.0-only. Review any other metadata change explicitly.

   If the publication webhook fails, check [Zenodo's GitHub integration](https://help.zenodo.org/docs/vcs/archive-software/vcs-upload/#debug-a-failed-release),
   the [repository DOI badge](https://zenodo.org/badge/1489614119.svg)
   and the public record. Search indexing can lag a successful deposit.
   A duplicate receipt means stop sending events. Verify the returned
   record against the exact tag and commit before using its DOI.
3. Link the exact source URL and version DOI in the operator summary
   or the report README for abstract summaries. Preserve the approved
   report. Use a reviewed, committed notes revision available on GitHub.
   Set `release_date` to the actual ISO date. Stage into a new directory
   with the [release Python group](../docs/python.md#select-the-groups-a-task-needs).

       uv run --locked --group release python tools/release_distribution.py \
         --candidates "$work/candidates" --run "$run" --source "$work/source" \
         --notes "$notes" --date "$release_date" --zenodo-id "$record_id" \
         --output "$work/final"
       (cd "$work/final" && sha256sum -c SHA256SUMS)

4. On each native host point `inputs` at the matching extracted source
   root. Transfer the exact staged files and the candidate evidence
   securely. Run the following without publication credentials.

       python3 tools/release_bundle_check.py "$work/candidates/candidate-$target" \
         "$inputs" --staged "$work/final"

5. Review `record.json` locally. Keep that file for the index. Put the
   direct source download and version DOI beside the platform downloads
   in the release body. Inspect the upload plan before any additional
   attachments.

       python3 tools/release_record.py --preview "$work/final"

   Preview rechecks the public tag, source, DOI, snapshot and release links.
   If an anonymous API limit blocks verification, wait for its reset and retry.
   Upload only the approved missing filenames with GitHub Releases or
   `gh release upload "$tag" "$work/final/$name"`. Never use overwrite.
   On interruption, rerun preview against the **same** staging directory.
   Stop on a digest conflict. If Zenodo is delayed, retain the candidates
   and resume against the same release. Never retag or make another deposit.
6. Recheck anonymous access and the native downloads. Record the public
   evidence and verify the generated index.

       python3 tools/release_record.py --record "$work/final"
       python3 tools/release_record.py --check-index

   Review and commit the generated `release/records/<tag>.json` and
   `release/DOIS.md` together. Link the verified concept DOI in the README.
   Preserve the package, qualification results and release evidence
   outside temporary CI storage. Follow the [WEPPpy handoff](../docs/work-packages/20261220_release_framework/package.md#follow-up-in-wepppy)
   separately. On failure suspend promotion, preserve existing sources
   and use the previous verified release. Never republish the withdrawn
   pre-Zenodo binaries during recovery.
