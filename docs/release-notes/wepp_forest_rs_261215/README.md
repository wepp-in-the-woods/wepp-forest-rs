# WEPP-Forest 1.0.0 scientific and engineering release notes

**[Read the full draft, revision 0.3](wepp_forest_rs_261215_release-notes-r0.3-draft.pdf)** · December 17, 2026 UTC · [Operator notes](../../../release/wepp_forest_rs_261215_release_notes.md) · [Review record](publication-review.md)

The report compares **WEPP-Forest 261210 WQbeta6 revision 2** with **Rust 1.0.0, build 261215**. It explains the move from Fortran, features for land and water management, the completed validation studies and how to move an existing project. The Rust [source cut](https://github.com/wepp-in-the-woods/wepp-forest-rs/tree/122577e229dd88acdc4f02e86d008949a79e5936) and [native qualification](../../work-packages/20261215_release_builds/package.md) identify the programs.

| Pages | Where to start |
| --- | --- |
| 2–3 | Release in Brief, feature overview and how the port was developed |
| 4–5 | Parity with Forest across 1,672 histories and the Topanga fire study |
| 6–9 | Soil water, hourly hydrology (p. 7), revised sediment transport (p. 8) and stream storage |
| 10–12 | Platform comparisons, management, irrigation and water quality |
| 13–21 | Physical checks, release comparisons, field observations and their limits |
| 22–28 | Migration, supported inputs, units, an example run and references |
| 29–35 | Index of 113 study and replay records and the [28 change groups](change-register.csv) |
| 36–101 | Full Forest defect ledger, including source inspection notes and each record’s treatment in Rust |
| 102–108 | [Individual operations](planning/pre-draft/components.csv) within nine mixed historical records |

The comparison preserves the [earlier planning work](planning/README.md), [evidence tables](planning/pre-draft/README.md), [methods](planning/pre-draft/methods.md), [historical ledger](planning/ledger.csv) and [Rust mapping](planning/pre-draft/forest-crosswalk.csv). Git retains the working proof at `3e9b646` and draft 0.2 at `677554f`. No report for this build has been issued.

## Reproduce the draft

The TeX source includes the generated appendix and vector figures. From this directory, use TeX Live with Latin Modern fonts and the [two-pass build procedure](../README.md#check-the-report). Keep build output in scratch space.

```sh
out=$(mktemp -d)
for pass in 1 2
do
    pdflatex -no-shell-escape -halt-on-error -interaction=nonstopmode \
        -output-directory="$out" main.tex || exit 1
done
pdfinfo "$out/main.pdf"
pdfdetach -list "$out/main.pdf"
sha256sum "$out/main.pdf"
```

To regenerate the material before compiling, use the [comparison environment](planning/pre-draft/methods.md#check-the-enclosed-evidence). The scripts read the local study tables. They do not need the closed Forest source or the archived executables.

```sh
python3 -B planning/pre-draft/verify.py
python3 -B figures.py
python3 -B make_appendix.py
```

The [draft manifest](publication-manifest.json) identifies the program pair. The review hash covers the draft alone. The [follow-up campaign](../../backlog/20261217-release-comparison.md) waits for the report to land on `main`.
