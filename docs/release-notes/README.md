# Scientific and engineering release notes

[WEPP-Forest 1.3.2, approved operator notes revision 1.1](../../release/wepp_forest_rs_261221_release_notes.md) explains daily channel sediment, tracing hillslope sources and the measured cost of attribution.

[WEPP-Forest 1.3.0, revision 1.2](wepp_forest_rs_261219/wepp_forest_rs_261219_release-notes-r1.2.pdf) covers the sediment correction and optional hillslope pollutant delivery. See the [operator notes](../../release/wepp_forest_rs_261219_release_notes.md) for compatibility and rollback.

[WEPP-Forest 1.2.2, approved revision 1.1](wepp_forest_rs_261219/wepp_forest_rs_261219_release-notes-r1.1.pdf) covers long hillslope batches, identical outputs and storage requirements. See the [1.2.2 operator notes](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/e04d156c2353b7eb943e2d730803d5da6f7d95e7/release/wepp_forest_rs_261219_release_notes.md) for migration and rollback.

[WEPP-Forest 1.2.1, approved revision 1.0](wepp_forest_rs_261219/wepp_forest_rs_261219_release-notes-r1.0.pdf) explains changes in flood peaks, channel deposits and sediment delivery. See the [1.2.1 operator notes](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/ed4c4779eb63c1e8ded61b7debd0d4f094f7741d/release/wepp_forest_rs_261219_release_notes.md) for migration and rollback.

[Version 1.2.0 draft 0.1](wepp_forest_rs_261218/README.md) compares Fortran 260430 and Rust 1.0.0 with the five-minute estimates in 1.2.0. The [operator notes](../../release/wepp_forest_rs_261218_release_notes.md) describe the new output and limitations.

[Approved revision 1.1](wepp_forest_rs_261217/wepp_forest_rs_261217_release-notes-r1.1.pdf) covers the 1.1.1 Cedar repair and the Blackwood and Cedar calibration study. The [operator summary](../../release/wepp_forest_rs_261217_release_notes.md) links the [1.1.1 release record](https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/tag/wepp_forest_rs_261217) and matching source.

[WEPP-Forest 1.1.0, candidate 261216](wepp_forest_rs_261216/README.md)
has an [approved report](wepp_forest_rs_261216/wepp_forest_rs_261216_release-notes-r1.0.pdf). The binaries remain unpublished. See the [operator summary](../../release/wepp_forest_rs_261216_release_notes.md)
for compatibility and rollback.

The [approved 1.0.0 retrospective, revision 1.0](wepp_forest_rs_261215/wepp_forest_rs_261215_release-notes-r1.0.pdf)
and its [operator summary](../../release/wepp_forest_rs_261215_release_notes.md)
remain available for the comparison baseline.

This workflow adapts Roger Lew's Forest authoring guide, templates and
linter at [Fortran revision 1a86cb0](https://github.com/wepp-in-the-woods/wepp-forest/tree/1a86cb0d4ca83643347efcb3009d74d736e710db/docs/release-notes).
The source of this Rust project is public. The guide preserves the distinction
between explaining a method and redistributing material from other sources.
See [attribution](../attribution.md) and [software management](../software-management.md).
Only include information suitable for a public repository in tracked files.
Keep any confidential review details outside Git.

## Which record to update

| Record | Responsibility |
| --- | --- |
| [Change log](../../change-log.md) | Add builds, rebuilds and version changes at the top. Link the dated summary and state compatibility consequences. |
| [Dated Markdown summary](../../release/_release_notes_template.md) | After building, write one summary for both roles and all targets. Use the template sections in order or follow [abstract summaries](#abstract-summaries). Record test results, caveats, pairing, migration, rollback, source and hashes. |
| [Source and citation](../requirements/release-framework.md#binary-bundle-and-identity) | For new public bundles, carry the direct source download and verified version DOI in the operator notes or linked report README. Track verified DOIs starting with 1.3.2 in the [release index](../../release/DOIS.md). |
| [Build evidence](../../release/README.md) | Preserve the archive checksums, executable sidecars and native qualification results for that exact source. |
| [Scientific report](AUTHORING.md) | For a notable release, explain changes, methods, evidence and consequences for readers who have no checkout. Carry changes from interim builds into the next report. |
| [Work packages](../work-packages/README.md) | Preserve detailed investigations, experiments and failed attempts at their actual source revisions. |

A Cargo version, dated build, source commit and document revision identify
different things. A corrected PDF gets a new document revision. A rebuilt
executable needs fresh provenance and qualification. Keep each issued pair
of PDF and manifest unchanged.

## Start a report

Use a new dated name. Run from the checkout root after reviewing the
[authoring guide](AUTHORING.md#drafting-the-report). Copy the templates once
so later changes to them cannot change an issued document.

```sh
tag=wepp_forest_rs_YYMMDD
report="docs/release-notes/$tag"
mkdir "$report" && cp docs/release-notes/templates/* "$report/"
cp -n release/_release_notes_template.md "release/${tag}_release_notes.md"
```

Use the [approved 1.1.1 report, revision 1.1](wepp_forest_rs_261217/wepp_forest_rs_261217_release-notes-r1.1.pdf)
as the layout reference for every scientific report, including retrospectives.
Keep the copy of [main.tex](templates/main.tex) unchanged. Put `PackageVersion`,
the dated tag, document revision, status, disclosure and baselines in
`metadata.tex`. Draft lint compares the main file with the template and
the displayed version with the manifest. The
[authoring guide](AUTHORING.md#drafting-the-report) describes the visual check.

Fill the register from the shipped range. Replace every prompt and example
in the copies, including the placeholder bibliography. Record a separate
disposition for each review role. List the shipping triples in `targets`. Use the exact executable name prefixed
by its target triple as each manifest key because different platforms share
the same role names. Keep draft approvals and the issued PDF hash null.

## Check the report

Run the [release checklist](../release-checklist.md) and compile locally
with TeX Live and Poppler. The template also compiles in its own directory.

```sh
cd "$report"
mkdir -p build
pdflatex -no-shell-escape -halt-on-error -interaction=nonstopmode -output-directory=build main.tex
pdflatex -no-shell-escape -halt-on-error -interaction=nonstopmode -output-directory=build main.tex
pdftotext -layout build/main.pdf build/main.txt
pdfinfo build/main.pdf
pdfdetach -list build/main.pdf
```

If LaTeX requests another pass, rerun it and regenerate the text. Inspect
the rendered pages and extracted text. Record the reviewed draft
revision and digest. Resolve warnings and compare the approved edition
against the reviewed text. The [publication steps](AUTHORING.md#review-and-publication)
cover approval, source freezing, verification and corrections.

## Handoff to WEPPpy

Only after explicit authorization, copy the approved PDF and public manifest
to `wepppy/weppcloud/static/reports/wepp/release-notes/<tag>/` in the
WEPPpy checkout. Name them `<tag>_release-notes-r<revision>.pdf` and
`publication-manifest-r<revision>.json`. Verify hashes before and after
copying, add the navigation link and verify the content type and digest of
the public download under `/weppcloud/static/reports/`. Link the issued
edition from all applicable summaries. Leave drafts, raw inputs, authoring
sources, review records and build logs out of the static tree. PDF publication,
binary vendoring, registry publication and deployment have separate decisions.

## Abstract summaries

When the report includes a LaTeX abstract, put it at the start of
`sections.tex` and keep the canonical layout. Finish the report first.
Use the product name and version as the dated Markdown title, followed by
an Abstract heading, the same paragraphs and a single link to the report
README. Keep the source commit, package version, target digest table,
downstream effects and rollback in that README. Include the direct
Corresponding Source link and verified version DOI there for public
releases under the new framework. The linter compares the
paragraphs and checks this build record. For reports without an abstract
and standalone releases, keep the full operator summary.
