# Work-package viewer and report styling

The viewer publishes the dated work packages and their evidence from
the main branch. The [original catalog](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/9e12f922/docs/index.html)
listed 26 finished reports. Preserve their URLs and archived sources.

## Scope

Use existing package Markdown for navigation and scientific interpretation.
Show the experiment separately from the date of a documentation edit.
Render a consistent Blackwood-style presentation and preserve the original
numbers, scripts and conclusions. Keep archived studies discoverable.

## Publishing a package

Create a dated directory under [work packages](../README.md) with a
`package.md` overview. Keep the index assignment, status and next action
current. The viewer orders packages by directory date and uses the index
to break ties. It also discovers archived directories outside the table
and accepts the legacy `tracker.md` overview. The topic filter matches
terms in directory names and titles. It is a search aid.

Link a finished HTML report from Markdown in its package. Use a complete
HTML document with a title and inline data, styles and scripts. Reserve
`viewer.html` and `*-viewer.html` for generator templates. Include a short
study description in the head, for example

```html
<meta name="wepp-study" content="Fortran 260430 · Rust 1.3.3 · Candidate d5a72f2b · 10 matched hillslopes">
```

Give the model revision, inputs and evaluation period in the study itself.
Use a distinct filename for new results. Link corrections or later
experiments from the original package. The [historical annotations](../../../tools/pages/legacy.csv)
apply only to the exact archived Git blobs and never determine discovery.
A regenerated report without matching metadata shows an unspecified revision.

The site uses the [shared theme](../../../tools/pages/theme.css) and
[report styles](../../../tools/pages/reports.css) based on the Blackwood
template. Pages builds apply these styles to copies. Scientific scripts,
data and plot encodings stay with the report. The early dry-front comparison
has a separate chart script, which the build embeds for offline use.

## Local verification

Use a full Git checkout, Python 3.12 and Pandoc 3 with GitHub-flavored
Markdown support. Stage new files so the builder sees them. From the
repository root, choose a fresh directory outside the source tree.

```sh
preview=$(mktemp -d)
.venv/bin/python -B tools/pages/build.py "$preview/wepp-forest-rs"
.venv/bin/python -B tools/pages/check.py "$preview/wepp-forest-rs"
.venv/bin/python -m http.server --bind 127.0.0.1 --directory "$preview" 8000
```

Open [the local preview](http://127.0.0.1:8000/wepp-forest-rs/). Check
the package list, search, date and status filters, linked Markdown,
report controls, CSV exports and a standalone download. Check mobile
and keyboard use before changing the shared styling. The source history
links use Git commits. The deployment records the exact site revision.

## Verification record

Against the original catalog and this package, the build discovered 189
packages, 377 Markdown documents and 26 published reports across 16 packages.
Four archived research packages lacked index rows and one earlier package
used a tracker. The verification script checks local destinations and
anchors, the historical URLs and the contents of script blocks including
embedded datasets. It caught the obsolete P144 reproduction anchor and
a release PDF link relative to the wrong directory. The local build took
21 seconds and the checks took 11 seconds in one run. They run on the
documentation workflow without adding a model replay to release checks.

Chrome loaded the catalog and reports under the project path. The S7
event and daily CSV exports matched the original reports byte for byte.
Keep original source files in their packages. Recheck presentation and
exports when changing the generator.
