# WEPP-Forest 1.0.0 scientific and engineering release notes

**[Approved report, revision 1.0 (PDF)](wepp_forest_rs_261215_release-notes-r1.0.pdf)** · December 17, 2026 UTC · [Operator notes](../../../release/wepp_forest_rs_261215_release_notes.md) · [Review record](publication-review.md)

The report compares **WEPP-Forest 261210 WQbeta6 revision 2** with **Rust 1.0.0, build 261215**. It explains the move from Fortran, features for land and water management, the completed validation studies and how to move an existing project. The Rust [source cut](https://github.com/wepp-in-the-woods/wepp-forest-rs/tree/122577e229dd88acdc4f02e86d008949a79e5936) and [native qualification](../../work-packages/20261215_release_builds/package.md) identify the programs.

| Pages | Where to start |
| --- | --- |
| 2–3 | Release in Brief, feature overview and how the port was developed |
| 4–5 | Parity with Forest across 1,672 histories and the Topanga fire study |
| 6–9 | The peak flow investigation, hourly hydrology, revised sediment transport and stream storage |
| 10–13 | Platform and routing performance, management, irrigation, water quality and hillside water |
| 14–17 | Evaluation methods and changes in runoff, peak flow and soil loss |
| 18–22 | Matched basin inputs, [local Rust fits](planning/calibration/README.md), measured floods and sediment |
| 23–24 | Field comparisons for crops and soils |
| 25–31 | Migration, supported inputs, units, an example run and references |
| 32–38 | Index of 113 study and replay records and the [28 change groups](change-register.csv) |
| 39–104 | Full Forest defect ledger, including source inspection notes and each record’s treatment in Rust |
| 105–111 | [Individual operations](planning/pre-draft/components.csv) within nine mixed historical records |

The comparison preserves the [earlier planning work](planning/README.md), [evidence tables](planning/pre-draft/README.md), [methods](planning/pre-draft/methods.md), [historical ledger](planning/ledger.csv) and [Rust mapping](planning/pre-draft/forest-crosswalk.csv). Git retains the working proof at `3e9b646`, draft 0.2 at `677554f` and draft 0.3 at `9744ad2`. The [reviewed draft 0.4](wepp_forest_rs_261215_release-notes-r0.4-draft.pdf) remains available alongside the approved report. The original binaries retain candidate status.

## Reproduce the approved report

The TeX source includes the generated appendix and vector figures. From this directory, use TeX Live with Latin Modern fonts and the [two-pass build procedure](../README.md#check-the-report). Keep build output in scratch space.

```sh
out=$(mktemp -d)
for pass in 1 2
do
    pdflatex -no-shell-escape -halt-on-error -interaction=nonstopmode \
        -output-directory="$out" main.tex || exit 1
done
sha256sum -c --quiet inputs.sha256
cmp "$out/main.pdf" wepp_forest_rs_261215_release-notes-r1.0.pdf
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

To reproduce the new model runs, see [storm and gauge replays](planning/calibration/README.md) and the [routing benchmark](planning/calibration/benchmark.md). The [publication manifest](publication-manifest.json) identifies the report and program pair. The [review record](publication-review.md) preserves both PDF hashes and the [input inventory](inputs.sha256) covers the issued sources. The [follow-up campaign](../../backlog/20261217-release-comparison.md) covers the remaining investigations.
