# Default P6b peak output · 17 December 2026

**Integrated for reporting** at `7fd2f9f` from parent `8f8d127`. The
[output guide](../../user-guide.md#five-minute-hillslope-peaks) documents
the units, missing values and companion Parquet table. The estimator
is the 32-strip P6b hydraulic calculation from `7ac2966`. All other
candidate routines, including the adaptive erosion substitution, remain
outside the model. No clock setting or run-file change is required.

## Verification

The [screening results](candidates.md#spatial-check-and-decisions) motivated
the selection. For integration, run four individual controls from the
original complete suite in release mode. Replay the full preceding history
for each. Compare CSV by control, OFE, calendar year and Julian day using
the manifest's first year plus simulation year minus one. Use only P6b
from the [32-cell run](candidate-results/32/run.json) as the numerical
reference for this check. The original production CSV comes from
`2ac95a9`. Retain the round-trip output precision.

| Control | Days | P6b event-days | Largest absolute difference in mm/h | Unavailable estimates |
| --- | ---: | ---: | ---: | ---: |
| 1342/p4-cligen.toml | 10,957 | 338 | 0 | 243 |
| 1342/p4-bp60.toml | 10,957 | 323 | 0 | 210 |
| 1342/p4-bp5.toml | 10,957 | 382 | 0 | 210 |
| 746/p1-bp5.toml | 10,958 | 55 | 0 | 0 |

All 1,098 screened peaks matched exactly. Every prior daily CSV value
was identical after removing the new trailing field. Maximum daily and
period-total changes in runoff and sediment were zero. Output for the
Middlebourne five-minute breakpoint example, hill 4, year 6, day 208
was 81.55288402307886 mm/h or 0.20390395749343668 m³/s. The rolling
window began 2,685 s after midnight. The native timed wave on the same
date gave 83.00154068756467 mm/h in the separate screening experiment.

Against the parent release-mode executable, both Middlebourne P4
non-breakpoint and five-minute breakpoint HBP files matched byte for
byte. In the latter case, all six existing hillslope Parquet files also
matched byte for byte. The new companion had 10,957 hill-days. Use a
fresh destination to inspect this example with previously staged inputs.

```sh
cargo build --release --locked --bin wepp-forest-rs
deck=target/peakflow-events/1342/p4-bp5.toml
out=$(mktemp -d)
target/release/wepp-forest-rs run "$deck" > "$out/daily.csv"
target/release/wepp-forest-rs hillslopes "$out" --write-pass 4 "$deck"
ls "$out/interchange/H.peak.parquet"
```

The 240-control experiment remains manual only. Automated tests use
small numerical checks and existing independent fixtures. Workspace tests
passed with 552 successful and four ignored. The seven subhourly harness
checks also passed. The tests check hourly volume preservation, critical
shear switching, the analytical steady plane, recession closure, ties,
clock boundaries, dry days, melt, overnight carry, and agreement of
the CSV views with Parquet.

## Next action

Compare the reported rolling peaks with colocated five-minute flow and
rain records. Inspect storms with reinfiltration, saturation return and
cross-midnight delivery separately. The estimate represents only a
same-day direct surface wave. Agreement with the experimental solver
establishes reproducibility. Field accuracy remains open.
