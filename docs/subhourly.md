# Subhourly hillslope diagnostics

Use this scratch experiment to compare hourly runoff generation and sediment
export with shorter intervals on the same simulated days. The peak is the
**largest interval mean** of generated runoff before routing. Estimating
instantaneous outlet discharge requires additional timing and travel information.
Finer intervals test sensitivity to the assumed storm shape. They do not
establish higher accuracy.

For a larger comparison use the [30-year hillslope suite](work-packages/20261217_peakflow_suite/package.md).
It runs 208 untimed cases through this diagnostic and tests 32 breakpoint
controls in the production hillslope runner. The latter vary rainfall
resolution and retain hourly peak reporting.

## Run a five-minute example

From the repository root with Python 3, Git, tar, patch and Cargo installed,
choose a new output directory for each run.

```sh
work=$(mktemp -d)
python3 tools/subhourly.py diagnostics/hillslopes/disturbed/p4-one-year/p4.run \
    --minutes 5 --output "$work/p4"
grep ',refined,' "$work/p4/comparison.csv"
```

On the 1.1.1 model the first year of McKenzie P4 has 366 daily rows and one
eligible day, year 2000 day 261, OFE 1. Its 288 five-minute intervals cover
4.653 mm of runoff. The peak rises from 3.153 to 6.697 mm/h and sediment
export rises from 1.543 to 1.777 kg per metre of field width.

Use a [hillslope TOML](run-files/v1/hillslope.md) or a `.run` listed in the
[hillslope archive](../diagnostics/hillslopes/README.md). The harness verifies
and converts archived inputs in scratch. Run the full preceding history when
comparing a later event. Use one rainfed overland flow element (OFE), hourly
water balance and untimed CLIGEN rain. Irrigation, multiple OFEs, breakpoint
climate, scheduled rain and connected or routed events are outside this test.
The diagnostic writes no pass files and clears inherited `WEPP_WQ_*` settings
for the run.

`--minutes` accepts whole-minute divisors of 60 and defaults to 5. Use 60 as
an exact control, then compare shorter steps using the same deck. For example,
continue in the same shell with the following loop.

```sh
for step in 60 15 1; do
    python3 tools/subhourly.py diagnostics/hillslopes/disturbed/p4-one-year/p4.run \
        --minutes "$step" -o "$work/p4-$step"
    cmp "$work/p4/hourly.csv" "$work/p4-$step/hourly.csv"
done
```

## Read the outputs

| File | Interpretation |
| --- | --- |
| `comparison.csv` | One row per day. Compare `hourly_peak_mm_h` with `peak_mm_h` and `hourly_export_kg_m` with `export_kg_m`. Both calculations share `runoff_mm`. |
| `intervals.csv` | Every interval of each selected day, including zero flow. `start_min` counts from model midnight. A five-minute slot starting at 15 includes minute 15 and ends just before minute 20. |
| `hourly.csv` | The hourly model's ordinary **daily** output. Only this calculation advances the simulation overnight. |
| `run.txt` | Git source revision, SHA-256 digest of patched source inputs, deck path and requested minutes. Preserve the input files with the results for replay. |

Join the two diagnostic CSVs on `year`, `julian_day` and `ofe`. Add
`start_min` to identify an interval. To join `hourly.csv`, convert its
one-based simulation year to the climate year with
`first_year + simulation_year - 1`. Use the first simulated year for
`first_year`. The comparison computes the hourly peak from double-precision
depths. The standard daily output reports a single-precision peak. Use the
paired columns in `comparison.csv` for equality checks.

`method=refined` identifies an active direct-runoff day, including days with
soil return. It also identifies the days selected for the 60-minute control.
The control uses the original hourly inputs and fails on any peak or export
difference. Days marked `dry`, `inactive`, `melt`, `contour` or `return_only`
keep both hourly values and show 60 minutes. If no days qualify,
`intervals.csv` contains only the header.

* The clock weights positive storm increments by elapsed overlap with each
  minute, then scales net rain and direct runoff separately to preserve each
  hour's final depths. It spreads soil return uniformly within the hour.
  The interval depths `net_rain_mm`, `direct_mm` and `return_mm` are in mm.
  The mean rate in mm/h is `(direct_mm + return_mm) * 60 / minutes`.
  Roundoff can put effectively equal peaks one floating-point value apart.
* Each wet interval reruns erosion using its duration, rain and runoff. Rill
  width evolves within the day. Detachment, positive deposition and export
  are interval masses in kg/m. Sum export to recover the daily value.
  Detachment minus deposition should agree with export to numerical precision.
* Soil drainage, infiltration, winter processes and next-day state retain
  their production timing. Summing the paired daily exports measures the
  effect of substituting those days in the hourly history. A fully coupled
  subhourly simulation could evolve differently.

## Maintain and verify the harness

[The CLI](../tools/subhourly.py) archives model files from Git HEAD. Local
edits to production sources are excluded. It applies the working tree's
[driver patch](../tools/subhourly/driver.patch) and adds the
[clock](../tools/subhourly/clock.rs), [paired solver](../tools/subhourly/diagnostic.rs)
and [entry point](../tools/subhourly/main.rs) only in scratch. If the patch
fails after a driver change, check where the entering rill geometry is saved
and where the hourly solve finishes. Keep the diagnostic out of production.

The first build can take several minutes. Later runs verify and reuse
`target/subhourly/<digest>/model` and ask Cargo for the executable. If the
cached sources have changed, move the indicated digest directory aside and
rerun. The digest identifies the sources only. It does not identify the
compiler, binary or deck.

```sh
cargo test --locked --test subhourly_clock
python3 -B tools/test_subhourly.py -v
```

The Rust tests exercise clock boundaries and mixed flows. The CLI tests
compare the hourly history with the normal executable and replay a full
century for the hourly control. Set `WEPP_FOREST_TEST_BIN` to an absolute
path to a matching release executable to reuse it. Otherwise the tests
build the baseline with Cargo in the working tree.

See the [clock review](work-packages/20261217_five_minute/review.md) for
regressions and the [ten-deck study](work-packages/20261217_five_minute/package.md)
for the pinned 1.0.0 replay, alternative erosion calculations and separate
routing experiment. The CLI runs the model at the current commit.
