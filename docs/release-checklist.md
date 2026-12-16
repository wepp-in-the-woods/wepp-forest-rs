# WEPP-Forest release checklist

1. Resolve the default branch and record any candidate branch, source SHA,
   dated role names, Cargo version and toolchain. Review the
   [distribution checklist](software-management.md) and scope of approval.
2. Follow the [release guide](../release/README.md) for native builds and
   package checks. Inspect the extracted pairs, sidecars, checksums, run-file
   contract and comparison evidence. Record skipped checks and unresolved
   differences. Run a Cargo publication dry run for publishable packages.
3. Update the [change log](../change-log.md) and copy the
   [summary template](../release/_release_notes_template.md) for the dated pair.
   Link the summary from the ledger. Include downstream effects and rollback.
4. For notable releases follow the [report workflow](release-notes/README.md).
   Reconcile shipped changes and complete scientific, software and disclosure
   reviews. Run the checks below and inspect the PDF.
5. Record the owner's decision and approved revision. Preserve prior editions.
   Follow the [bundle procedure](../release/README.md#preparing-a-release)
   and [PDF handoff](release-notes/README.md#handoff-to-wepppy) only for
   the respective authorized actions. Report the exact tested commit,
   commands, results and remaining limitations.

## Release-note lint

Use Python 3.11 or later with `markdown-doc`, Pandoc and `uk2us` on PATH.
Run from the checkout root. Use American English in prose and plot labels.

Test the workflow independently of any candidate with
`python3 -m unittest discover -s tools -p test_release_notes.py`.
Once the first dated summary exists, set `tag` to the report directory
name as in [Start a report](release-notes/README.md#start-a-report).

```sh
python3 tools/lint_release_notes.py
python3 tools/lint_release_notes.py --canonical "$tag"
```

The first command checks all dated summaries and their associated reports.
The second requires a full report for the named release. The undated
0.1.0 working draft is an archival reference. The linter reads headings
from the templates, checks their order and checks rendered prose, including
captions. It also checks the change-log link, register coverage and report
identity, checks paired role hashes against the summary and rejects draft
approval fields. For approved reports it verifies the issued PDF hash.
Compare the manifest against the downloaded builds separately. Code, math and reference titles keep their original spelling.
Review findings manually. Passing lint cannot establish scientific validity,
source clearance or permission to publish.
