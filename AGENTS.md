# Working on the port

Search the pinned openWEPP tree for the implementation before translating a routine. Bring over complete modules when they fit. Use the pinned WEPP Forest source for branch order, numerical precision and state updates. A source path in the module is enough provenance for a direct translation.

Land working translations even while their callers are under construction. Describe what the executable actually runs. Use a real deck as soon as pieces connect. When a number differs, save the input, date, quantity and both values so the next person can reproduce it. Keep moving on independent code.

Build with Cargo. The sample and the side-by-side replay command are in README.md.

## Model speed and practical accuracy

**WEPP-Forest must be fast enough to run decades of weather across watersheds
with thousands of hillslopes. Speed is a design and release requirement.**
A small cost paid at every cell and timestep can make a watershed run
impractical. Consider elapsed time and memory per worker from the start.

WEPP represents physical processes on simplified hillslopes. Flowpaths are
aggregated, and mapped land use and soil properties are uncertain. Choose
the simplest calculation and coarsest resolution that reliably answer the
application question. Justify finer spatial or temporal detail by its effect
on runoff, flood timing, erosion, sediment delivery or a management decision
relative to input uncertainty. Use fine grids to measure numerical error.
A more precise local result alone does not justify its cost in production.

Use representative management assignments where appropriate. Avoid creating
routing domains just to follow map pixels or soil subdivisions. Preserve
hillslope area, consequential changes in treatment or material, conservation,
nonnegative stocks, causal transfers and deterministic results.

For changes to frequently executed calculations, compare representative
end-to-end release runs with the accepted baseline. Include a demanding wet
hillslope. Match inputs, history, outputs, hardware and worker count. Report
wall time, CPU time and peak resident memory alongside physical results.
If a design misses the agreed performance budget, simplify it or retain the
fast baseline. Keep costly diagnostics and refinement studies opt-in.

## Production CLI and environment governance

The production executable has one source for each model setting. Put
scientific choices, identities, pass formats and requested reports in
the applicable [run file](docs/run-files/v1/README.md). Reject unknown
and duplicate keys. Define defaults and validation in the reader. Never
provide a second way to set a field through a flag, positional override
or environment variable, even if the values agree.

Use arguments to select commands and files. Keep flags operational,
such as help, version, stderr diagnostics and worker counts. Verify that
these leave scientific results unchanged. Avoid environment variables.
Do not read ambient settings for model configuration, output selection
or instrumentation. Keep any necessary platform concerns separate from
the model and document them.

Scope this rule to the shipped CLI. Standalone diagnostics and replay
tools may use their own flags. Keep their choices out of production
schemas. For production changes, update current callers, tests and the
migration guide together. Check omitted and invalid settings, obsolete
arguments, inherited environments and equivalent full-deck results.
See the [governance package](docs/work-packages/20261218_production_cli/package.md).

## Interval channel sediment

R3 is the default in `src/channel_r3.rs`. See [channel parameterization](docs/usersum/channel-parameterization.md)
and the [Blackwood replay](docs/work-packages/20261217_default_r3/package.md).
Keep the two sediment updates on one accepted MC4 water interval. Check
source and class balances, remaining substrate and the connected storm.
Keep the full Blackwood histories manual.

## Subhourly hillslope diagnostics

For the default rolling five-minute direct peak, see the [output fields](docs/user-guide.md#five-minute-hillslope-peaks)
and [P6b integration checks](docs/work-packages/20261217_peakflow_suite/integration.md).
Keep `src/continuous/peakflow.rs` reporting-only. The hourly peak and HBP
still drive the existing model. For aligned peak and erosion sensitivity, use the
[subhourly harness](docs/subhourly.md) in scratch. From the repository root run

```sh
python3 tools/subhourly.py diagnostics/hillslopes/disturbed/p4-one-year/p4.run --minutes 5 -o "$(mktemp -d)/p4"
```

It uses the committed model at HEAD, one rainfed OFE, CLIGEN and
hourly soil balance. Compare untimed generation or routed breakpoint
peaks and sediment in `comparison.csv`. Keep production stepping unchanged. After clock or harness
edits run `cargo test --locked --test subhourly_clock` and
`python3 -B tools/test_subhourly.py -v`. The [pinned study](docs/work-packages/20261217_five_minute/package.md)
shares the clock and includes a separate routing test.

The [240-control suite](docs/work-packages/20261217_peakflow_suite/package.md)
is **manual only**. Run it only for a specifically requested investigation.
Never include it in broad tests, CI, release checks or routine verification.
Use the package's `--manual-run` command for the full replay. For existing
results use [event_report.py](docs/work-packages/20261217_peakflow_suite/event_report.py)
to compute activity and gaps without running the model.
The production hillslope runner accepts breakpoint CLIGEN files. The
`bp5` and `bp60` labels specify rain input spacing. Both preserve the historical hourly peak alongside the P6b estimate. Hold a breakpoint input fixed and compare
`hourly_direct_peak_mm_h` with `direct_peak_mm_h` in the scratch output.
The combined rate includes the entire soil return at hour close.

For P0–P6 see the [candidate decisions](docs/work-packages/20261217_peakflow_suite/candidates.md)
and [manual replay instructions](docs/work-packages/20261217_peakflow_suite/methods.md).
Use `tools/peakflow/report.py` on completed results for analysis without
model execution. The same manual-only restriction applies to the candidate
campaign. Keep isolated candidate routines off production branches.

## Development infrastructure

Read [development infrastructure](docs/dev-infrastructure.md) before using
a build host, registering a runner or changing CI. Keep pull requests,
Pages deployment and release qualification on GitHub-hosted runners.
For protected `main` CI and Pages builds and the separate admin native
check, use single-job VMs by default. Approved hosts may use the
[persistent runner exception](docs/dev-infrastructure.md#persistent-runner-exception).
Keep both runner groups restricted to their listed workflows. The native
check still requires a fresh repository-admin dispatch from protected `main`.

## Python and release tests

Use the [project Python environment](docs/python.md) for analysis and
plotting. Keep routine Python discovery standard-library only and reuse the
built CLI. Follow [release test governance](docs/release-test-governance.md)
when adding a blocking check. Identify the failure it catches and its measured
cost. Keep patched builds and long replays opt-in and record their evidence
in the relevant work package.

## Release notes

Follow the [release checklist](docs/release-checklist.md). Update the
[build ledger](change-log.md) and write the dated Markdown summary after
the native builds. For notable releases start with the
[scientific authoring guide](docs/release-notes/AUTHORING.md#drafting-the-report)
and copy [the canonical templates](docs/release-notes/templates/). Keep
`main.tex` unchanged. Match the [approved 1.1.1 report, revision 1.1](docs/release-notes/wepp_forest_rs_261217/wepp_forest_rs_261217_release-notes-r1.1.pdf)
when drafting or revising a report. Preserve issued revisions and separate
report approval, binary publication and deployment.

## Numerical decisions

Avoid magic constants and thresholds. Prefer a physical constraint, an input parameter or a bound derived from the calculation's scale and precision. Name necessary constants, give their units and explain their basis. Never tune a cutoff to close a replay gap.

When reproducing an unexplained Forest rule, isolate it, cite the source routine and record what it changes. Flag any unknown rationale. Test values just below, at and just above a threshold and check the affected physical quantity independently. Investigate discontinuities before treating the rule as a model requirement.

## Work packages

Read the [campaign board](ROADMAP.md) for the branch goal and dependencies.
Keep the live board forward only. Before a pull request merges into `main`,
move outstanding actions into the linked packages and leave only the rules
and template in `ROADMAP.md`.

Start at the [work-package index](docs/work-packages/README.md) for open assignments. Read the linked package before editing. Keep its status, reproducible evidence, and next action current so another agent can resume. For development packages, use the documented physical and management invariants to decide correctness. Use Forest comparisons to investigate differences. Record justified deviations with an independent check.

## Work-package viewer and interactive reports

Organize the site by dated work package. Use the package and its entry in
the [index](docs/work-packages/README.md) for status, findings and next
actions. Link finished reports from the package alongside their methods,
data and follow-up studies. Exclude generator templates from report lists.
Preserve published URLs and provide a route back to the owning package.
Follow the [viewer build and metadata guide](docs/work-packages/20261223_pages_viewer/package.md)
when adding reports or changing presentation. Use the [shared theme](tools/pages/theme.css).

Treat each report as a dated experiment. Show the study date, model
versions or revisions actually evaluated, input scenario and comparison
period. Distinguish these from the page edit date and documentation
revision. Identify experimental runs and link later corrections or
superseding results. Keep earlier results available at their original
revisions. Mark unknown model revisions explicitly.

Use the [Blackwood template](docs/work-packages/20261222_s8_blackwood/calibration/viewer.html)
as the visual reference for the viewer and interactive reports. Reuse
its dark header, light background, white panels, system type, tabular
numerals, compact controls and tables. Share styling in the generators.
For model comparisons use charcoal for observations, indigo for Fortran,
amber for production Rust and teal for candidate Rust. Pair colors with
labels and distinct line styles or markers. Show units and use common
scales across comparable panels. Keep the release-note rules separate.

Embed styles, scripts and data in standalone downloads. When restyling
an existing report, verify that the data, calculations, exports and
scientific conclusions are unchanged. Test affected pages under the
`/wepp-forest-rs/` site path at desktop and mobile widths. Check links,
keyboard controls, chart interactions and offline use of standalone files.

## Comparing the models

Use the production requirements to choose decks. Favor large differences in runoff, erosion and water balance across climates, soils and management. Check the soil version, parameter overrides, sidecars and hourly balance mode. Use pond cases when the task concerns ponds. The archived production deck inventory and staging code are in `tools/replay_local.py`.

Record both source revisions and replay the entire preceding history for stateful events. Match rows by OFE, calendar year and Julian day. Record units, output precision, the largest daily difference and the full-period total. To trace an event, compare entering stocks and forcing first, then the updates within the day. Supply identical inputs to a single production routine in both models to distinguish an implementation difference from sensitivity to earlier state. Keep instrumentation and experimental substitutions in scratch copies.

For a Rust defect, check the correction against native Forest with a focused regression and the affected deck. Run `cargo test --workspace --locked`, rebuild the release executable for the replay, and commit the verified change. Keep historical replay results tied to their revisions. A smaller runoff gap alone does not establish physical correctness.

During an incongruence hunt, halt and report a confirmed Forest defect with the first reproducible input, routine, output and violated invariant. When authorized to patch Forest, resolve its default branch from the remote HEAD, use an isolated checkout, and follow its AGENTS.md. Put a bounded production-routine reproducer, parent failure, corrected result and deck impact in a Forest work-package. Review the Rust equivalent. Verify the remote default commit after landing Forest, and report the Rust commit and whether it was pushed. Compare unexpected gate failures against the parent before attributing them to the patch.
