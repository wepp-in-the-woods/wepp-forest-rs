# WEPP-Forest 1.2.0 scientific report

[Read draft 0.2 (PDF)](wepp_forest_rs_261218_release-notes-r0.2-draft.pdf) · [Operator notes](../../../release/wepp_forest_rs_261218_release_notes.md) · [Review record](publication-review.md) · [Build manifest](publication-manifest.json)

Draft 0.2 revises **Release in Brief** on page 2. It traces the historical event crest, the internal 1.0.0 hourly estimate, the five-minute controls and the adaptive time stepper. The [earlier draft](wepp_forest_rs_261218_release-notes-r0.1-draft.pdf) remains available.

Pages 2–4 distinguish the historical crest, the hourly mean and the new rolling five-minute estimate. Pages 5–6 describe the 240 controls, P0 through P6c and why the release uses P6b. Pages 7–9 compare runoff and sediment from Fortran 260430, Rust 1.0.0 and Rust 1.2.0. Pages 10–12 give the field names, worktrees and maximum rates. See also the [1.0.0 report](../wepp_forest_rs_261215/README.md), pages 6–9.

## Reproduce the historical comparison

Use Python 3.11 or later from the repository root on Linux. Supply the exact archived `wepp_260430` executable, Rust 1.0.0 built from [122577e](https://github.com/wepp-in-the-woods/wepp-forest-rs/commit/122577e229dd88acdc4f02e86d008949a79e5936), the [published 1.1.1 Linux executable](https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/tag/wepp_forest_rs_261217) and the 1.2.0 Linux executable from [run 50139711603](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/50139711603). See [the binary identities](binaries.sha256). The 1.0.0 source rebuild used Rust 1.92.0 and `cargo build --locked --release --bin wepp-forest-rs`. Fortran's retrospective metadata identifies archive revision `dac3c950d8b16cc73774bf5ce2e7e11f80baac70` and the 20029107 source with its fixed-form correction. Its original timestamp is unknown.

```sh
report=docs/release-notes/wepp_forest_rs_261218
scratch=$(mktemp -d)
python3 -B "$report/compare.py" "$FOREST260430" "$RUST100" "$RUST111" "$RUST120" "$scratch/history"
for name in periods maxima peaks; do
    cmp "$report/$name.csv" "$scratch/history/$name.csv"
done
```

[The script](compare.py) stages complete verified [inventory](../../../diagnostics/hillslopes/inventory.csv) rows counted from one. It retains management and sidecars, soil formats 7778 and 9002 and the archived conductivity switches. Each input uses one element, hourly balance and no water quality configuration. The comparison starts at the first date and checks each previous CSV field against 1.1.1 before computing statistics. It runs independently of the [manual diagnostic campaign](../../work-packages/20261217_peakflow_suite/methods.md).

- [Periods](periods.csv) includes the first year, years, day counts, soil version, conductivity flag, counts of missing and positive estimates, full-period runoff in mm, export in kg/m of field width and maximum reported rates in mm/h. Peaks can occur on different dates.
- [Daily extremes](maxima.csv) lists the largest absolute daily difference per pair and quantity with its sign, both values and the sum of absolute differences. The first date wins ties. Fortran and Rust peaks have different definitions.
- [Positive five-minute estimates](peaks.csv) retains all four reported rates on those dates. In all tables `f` means Fortran, `a` means 1.0.0, `b` means 1.2.0 and `b_p6b` is the rolling direct estimate. The script also writes the full joined history under each inventory ID in scratch.

Fortran daily runoff uses the water balance Q column at its printed scientific precision. Element PeakRO and SedLeave use three decimals. Days without an element record enter as zero for those fields only after confirming there is no unreported positive runoff. Rust values retain the CSV precision. We excluded three preliminary histories beginning in model year 1. IDs 26 and 1627 each had 36,525 Fortran days and 36,524 Rust days. ID 1342 repeated the Fortran key for year 104 day 365. The 30-year campaign has no such exclusion.

## Trace the worktrees

Use `git worktree list` in the original repository. Sibling folders have the prefix `wepp-forest-rs-`. The experiment starts at `fc5e2e5`. The [campaign instructions](../../work-packages/20261217_peakflow_suite/methods.md) give the manual commands. The [first](../../work-packages/20261217_peakflow_suite/candidate-results/run.json) and [second](../../work-packages/20261217_peakflow_suite/candidate-results/32/run.json) records pin the assembled source and family revisions. A public clone alone may lack the experimental refs.

| Branch | Revision | Contents |
| --- | --- | --- |
| `revised-peakflow` | 9754fc4 | Clock, suite, P0 and P5, evidence, integration and [PR 10](https://github.com/wepp-in-the-woods/wepp-forest-rs/pull/10) |
| `peakflow-reconstruction` | 7ad8909 | P1 and P2 |
| `peakflow-reservoir` | 71b0252 | P3 |
| `peakflow-wave` | 871cbb8 | P4 and W32 |
| `peakflow-adaptive` | 4a22f80 | P6a through P6c at eight strips |
| `peakflow-adaptive-32` | 7ac2966 | Alternate revision without a separate checkout |
| `peakflow-integration` | edb71d3 | Reported P6b and output checks |
| `build/1.2.0` | f672459 | Tested source for all three targets |

## Rebuild the report

Run `python3 figure.py` with Matplotlib here to draw the plot from the [original intervals](../../work-packages/20261217_five_minute/p4.csv). The recorded plot is available for deterministic typesetting. Use the [canonical build commands](../README.md#check-the-report) here. Verify the recorded inputs with `sha256sum -c inputs.sha256`.
