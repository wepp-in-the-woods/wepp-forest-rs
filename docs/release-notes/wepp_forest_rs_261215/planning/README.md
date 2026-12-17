# Planning the 1.0.0 retrospective

**[Read the plan and full appendix](review.pdf)** · [Plan only](report-plan.pdf) · [Forest ledger only](forest-ledger.pdf)

**New evidence before drafting** · [Six-page figure review](pre-draft/evidence.pdf) · [Results and methods](pre-draft/README.md) · [Migration](pre-draft/migration.md) · [Review status](pre-draft/review.md)

The [new report draft](../README.md) supersedes this local planning preview. The first twelve pages show how to present the transition from WEPP-Forest 261210 WQbeta6 revision 2 to Rust 1.0.0. The appendix starts on page 13. It covers Forest history from the May 2020 root through December 16, 2026. Its 275 entries include 234 patches with repairs. The original 001–144 numbers, historical ratings and separate open rainfall finding are preserved. This draft has not been approved for distribution.

The first three pages preview the regular opening, the changes since the last report and a controlled snow example. In the combined proof, select a linked entry number to jump to the relevant defect. Select a number in the appendix to return to its contents.

## Finding a defect

The shaded note for each record gives a primary location in Forest and names the operation to inspect. For changes affecting several routines, start there and follow the related variables in the note. A line can identify the affected calculation even when the repair added a check elsewhere.

- `source_file` is the historical path. `line` counts from one. Dates identify changes, not the onset of defects.
- `source_version` is `prior` for 228 locations in the parent revision and `revised` for 47 locations in newly added or revised code. The PDF labels these “Before” and “After.”
- `inspection_cue` describes the trigger, branch or quantity to check. For an integrated dependency, the location may be a Forest patch file or build selection. The note points to the affected calculation.
- For a later checkout, search for the routine or variable first. Maintainers can join the ID to the exact source revision in the separate Forest key. The appendix reproduces no legacy source.

## Evidence and scope

- [Plan source](plan.md) and [study index](evidence.csv). D001–D101 point to the source-cut work packages, R01–R06 to the historical replay guides and L01–L06 to qualification and retrospective work. Read each result against the actual build in that study. The index includes overlapping tests, experiments and planning records.
- [Reader ledger](ledger.csv). Import the ID column as text. H covers the earlier period. Numbers 001–144 follow the old December ledger. Entry 145 covers the later Grand Lake repair. P, T and N add precision, tooling and excluded or uncertain changes. “Before or at beta” is Git ancestry. The private Forest key joins each ID to an original commit. Keep the key outside the public report.
- [Full-history results](pilot.csv) and [selected daily values](examples.csv). Five original inputs and three density variants ran from the first day on both programs. Each run has one slope section. The 19,720 matched section-days include variants of the same weather. Simulation year 1 is the first year of the climate file. Day numbers start at one. Liquid input and runoff are summed in millimeters. Stored snow uses the closing amount. Ties in absolute daily differences use the earliest key. When the difference is zero all dates agree.
- [Blackwood and Cedar](../../../work-packages/20261216_blackwood_cedar_110/replay.md). Figures read the gauge and `old-ref` columns only. The flood windows show daily averages on February 11–26, 1986 and November 16–30, 1999. The Blackwood sediment bars use `old-ref,test` and fixed event periods. Hydrographs are from a previously calibrated study. [The study](../../../work-packages/20261216_blackwood_cedar_110/package.md) explains selection and uncertainty.

## Reproduce the pilot

[replay.py](replay.py) requires Python 3.11 or later, Git, tar and authorized local copies of the Linux hillslope executables. It verifies both files by SHA-256. It extracts the original inputs and conversion tools from [Rust 122577e](https://github.com/wepp-in-the-woods/wepp-forest-rs/tree/122577e229dd88acdc4f02e86d008949a79e5936). The Forest comparison uses the [December 10 release](https://wepp.cloud/weppcloud/static/reports/wepp/release-notes/wepp_261210_wqbeta6/wepp_261210_wqbeta6_release-notes-r1.0.pdf), revision 2 of the Linux pair, whose executable is identical to the 261210 hillslope alias. This is different from the [original qualification comparison](../../../work-packages/20261215_release_builds/package.md#separate-fortran-check).

Set `BETA_HILL` and `RUST_HILL` to the executable paths. Run from this directory with a new scratch location and a clean environment without project-specific chemistry overrides.

```bash
scratch=$(mktemp -d)
python3 replay.py "$BETA_HILL" "$RUST_HILL" "$scratch/runs"
cmp pilot.csv "$scratch/runs/pilot.csv"
cmp examples.csv "$scratch/runs/examples.csv"
```

Use the original sidecars for the unchanged controls. The controlled McCall inputs replace the three values in the snow settings file with 0 °C, 50, 100 or 200 kg/m³ for new snow and 250 kg/m³ for settling. The first day ranges from −7.0 to −2.4 °C. The 5.90 mm precipitation becomes snow, with no liquid released. Forest prints snow, drainage and irrigation to 0.01 mm and runoff in scientific notation with seven fractional digits. Rust uses round-trip CSV values. Sums of printed values do not create additional measurement precision.

## Render and review

Use Python with Matplotlib, Markdown and WeasyPrint, with DejaVu Sans and Lato fonts. [figures.py](figures.py) uses the pilot tables and the basin CSVs in this checkout. [render.py](render.py) makes review proofs. The eventual scientific report follows the [canonical authoring guide](../../AUTHORING.md).

```bash
python3 figures.py
python3 render.py
```

The [Rust crosswalk](pre-draft/forest-crosswalk.csv) now gives a disposition for every ledger entry. Confirm the mapped behavior and flag any uncertain claims before issue. Preserve failed runs, incompatible controls and unsupported features. Confirm original data redistribution terms. The ledger is a historical synthesis by Codex with agent-assisted review. It is neither an independent scientific sign-off nor a claim that all historic failures have been reproduced in both programs.
