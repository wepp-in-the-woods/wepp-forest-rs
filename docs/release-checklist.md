# WEPP-Forest release checklist

1. Resolve the default branch and record any candidate branch, source SHA,
   dated role names, Cargo version and toolchain. Review the
   [distribution checklist](software-management.md) and scope of approval.
2. Run the [native release workflow](../release/README.md#native-build-and-comparison).
   Use [release test governance](release-test-governance.md) to select
   additional evidence for the changes and claims in this release.
   Link the relevant work packages and explain any evidence reused.
   Inspect the extracted pairs, sidecars, checksums, run-file contract and
   comparison evidence. Record skipped checks and unresolved differences.
   Run the [Cargo dry run](../release/README.md#cargo-package-checks).
3. Update the [change log](../change-log.md) and copy the
   [summary template](../release/_release_notes_template.md) for the dated pair.
   Link the summary from the ledger. Include downstream effects and rollback.
   For citation metadata, use the [optional release group](python.md#select-the-groups-a-task-needs)
   to run `uv run --locked --group release cffconvert --validate`.
4. For notable releases follow the [report workflow](release-notes/README.md).
   Reconcile shipped changes and complete scientific, software and disclosure
   reviews. Run the checks below. Compare the rendered title, contents and
   a representative body page against [1.1.1 revision 1.1](release-notes/wepp_forest_rs_261217/wepp_forest_rs_261217_release-notes-r1.1.pdf).
   Confirm the version, status and baselines apply to this release.
5. Record the owner's decision and approved revision. Preserve prior editions.
   Follow the [bundle procedure](../release/README.md#preparing-a-release)
   and [PDF handoff](release-notes/README.md#handoff-to-wepppy) only for
   the respective authorized actions. Report the exact tested commit,
   commands, results and remaining limitations.

## Public binary distribution

Apply the [release framework](requirements/release-framework.md#first-doi-release)
starting with 1.3.2. Keep earlier versions outside the DOI workflow.
Use the [source distribution runbook](../release/source-distribution.md) and
follow the [implementation tracker](work-packages/20261220_release_framework/tracker.md)
for tooling readiness. Keep the existing build and report checks above.

1. Review the [compliance matrix](requirements/release-framework.md#compliance-matrix).
   Check the full tag and tested commit, vendor the locked dependencies,
   review notices and rebuild from the finished source archive offline.
2. For an authorized release, follow the [publication sequence](requirements/release-framework.md#publication-and-recovery).
   Verify the source download and Zenodo version record before releasing
   binaries. Preserve both source archive hashes.
3. Check the final sidecars, shared source notice, citation, notes,
   executable hashes and extracted native examples. Confirm anonymous
   downloads and update the [version index](../release/DOIS.md).
   Record remaining institutional obligations separately.

## Release-note lint

Use Python 3.11 or later with `markdown-doc`, Pandoc and `uk2us` on PATH.
Run from the checkout root. Use American English in prose and plot labels.

```sh
python3 tools/lint_release_notes.py
python3 tools/lint_release_notes.py --canonical wepp_forest_rs_261215
```

The first command checks dated summaries and their associated reports.
The second requires a full report for the named release. The undated
0.1.0 working draft is an archival reference. The linter reads headings
from the templates, checks their order and checks rendered prose, including
captions. It also checks the change-log link, register coverage and report
identity, checks paired role hashes against the summary and rejects draft
approval fields. For drafts it also checks the shared `main.tex` and the
displayed package version. For approved reports it verifies the issued PDF hash.
Compare the manifest against the downloaded builds separately. Code, math and reference titles keep their original spelling.
Review findings manually. Passing lint cannot establish scientific validity,
source clearance or permission to publish.

For a scientific report with a LaTeX abstract in `sections.tex`, use the
[abstract summary format](release-notes/README.md#abstract-summaries)
in step 3. Keep the build record and operator guidance in the report README.
