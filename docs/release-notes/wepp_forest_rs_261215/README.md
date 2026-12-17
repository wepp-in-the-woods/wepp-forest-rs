# WEPP-Forest 1.0.0 scientific and engineering release notes

**[Read the full draft, revision 0.2](wepp_forest_rs_261215_release-notes-r0.2-draft.pdf)** · December 17, 2026 UTC · [Operator notes](../../../release/wepp_forest_rs_261215_release_notes.md) · [Review record](publication-review.md)

The report compares **WEPP-Forest 261210 WQbeta6 revision 2** with **Rust 1.0.0, build 261215**. It explains the move from Fortran, features for land and water management, the completed validation studies and how to move an existing project. The Rust [source cut](https://github.com/wepp-in-the-woods/wepp-forest-rs/tree/122577e229dd88acdc4f02e86d008949a79e5936) and [native qualification](../../work-packages/20261215_release_builds/package.md) identify the programs.

| Pages | Where to start |
| --- | --- |
| 2–4 | Release in Brief, scope and how the port was checked |
| 5–9 | Water, erosion, deposits, large projects, management and water quality |
| 10–17 | Evaluation, fire and roads, stream gauges, sediment, wheat and soil samples |
| 18–24 | Migration, supported inputs, units, an example run and references |
| 25–31 | Index of 113 study and replay records and the [28 change groups](change-register.csv) |
| 32–90 | Full historical Forest ledger, including source inspection notes and each record’s treatment in Rust |
| 91–97 | [Individual operations](planning/pre-draft/components.csv) within nine mixed historical records |

The comparison preserves the [earlier planning work](planning/README.md), [evidence tables](planning/pre-draft/README.md), [methods](planning/pre-draft/methods.md), [historical ledger](planning/ledger.csv) and [Rust mapping](planning/pre-draft/forest-crosswalk.csv). The previous working proof and its inputs remain at Git revision `3e9b646`. No report for this build has been issued.

## Reproduce the draft

The TeX source includes the generated appendix and vector figures. From this directory, use TeX Live with TeX Gyre fonts and the [two-pass build procedure](../README.md#check-the-report). Keep build output in scratch space.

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
