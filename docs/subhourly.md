# Subhourly hillslope diagnostics

For routine runs, use the [default P6b peak output](user-guide.md#five-minute-hillslope-peaks).
The commands below are for a separate experiment with aligned reporting intervals.

The scratch clock accepts two kinds of CLIGEN climate. Each peak is the
**largest interval mean**. Neither experiment establishes an instantaneous
peak or field accuracy.

| Climate | What the requested minutes change | Peak columns to compare in `comparison.csv` |
| --- | --- | --- |
| Untimed | Redistribute hourly rain and generated runoff and rerun erosion within each selected day | `hourly_peak_mm_h` and `peak_mm_h` before routing |
| Breakpoint | Observe the same routed surface flow and sediment at different intervals | `hourly_direct_peak_mm_h` and `direct_peak_mm_h` at the outlet |

The [30-year hillslope suite](work-packages/20261217_peakflow_suite/package.md)
is manual only for specific investigations. Keep it out of broad test runs
and CI. Its [event report](work-packages/20261217_peakflow_suite/package.md#five-minute-erosion-activity)
counts five-minute intervals with detachment and gaps separately from export
and runoff.

For a rolling five-minute surface peak and tests of adaptive stepping,
see the [candidate comparison](work-packages/20261217_peakflow_suite/candidates.md)
and [manual methods](work-packages/20261217_peakflow_suite/methods.md).
The single-deck command below reports aligned intervals.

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

At `dc39d2d6` and `71ab126c` the same standard deck also produces
0.04075 mm on day 176. The hourly CSV is identical across those two
revisions. Check interval totals separately for each storm.

Use a [hillslope TOML](run-files/v1/hillslope.md) or a `.run` listed in the
[hillslope archive](../diagnostics/hillslopes/README.md). The harness verifies
and converts archived inputs in scratch. For TOML, set
`distributed_hydrology = false` above `[inputs]`. This diagnostic records
the standard erosion driver's accepted intervals. Distributed routing uses
a different erosion driver and the harness rejects it before simulation.
Run the full preceding history when
comparing a later event. Use one rainfed overland flow element (OFE), hourly
water balance and a CLIGEN file. Irrigation, multiple OFEs and separate
`[[inputs.rain_events]]` schedules are outside this test.
The diagnostic writes no pass files and rejects hillslopes with a
`[water_quality]` table.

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

## Observe a breakpoint storm

The [builder](work-packages/20261217_peakflow_suite/suite.py) can stage the
suite without replaying it. This example holds the five-minute rain input
fixed for both reporting intervals. Use a new directory on each run.

```sh
work=$(mktemp -d)
python3 -B docs/work-packages/20261217_peakflow_suite/suite.py "$work/decks"
for step in 60 5; do
    python3 tools/subhourly.py "$work/decks/1342/p4-bp5.toml" \
        --minutes "$step" -o "$work/out-$step"
    grep '^6,208,1,' "$work/out-$step/comparison.csv"
done
cmp "$work/out-60/hourly.csv" "$work/out-5/hourly.csv"
```

On Middlebourne year 6 day 208 the routed surface peak rises from
16.393 to 82.745 mm/h. Both reports retain 13.327 kg/m sediment export.
Switching the input to `p4-bp60.toml` changes rainfall timing, which can
change infiltration, sediment and subsequent model state.

## Read the outputs

| File | Interpretation |
| --- | --- |
| `comparison.csv` | One row per day. Use the peak columns above. Compare `hourly_export_kg_m` with `export_kg_m`. Both reports share `runoff_mm`. |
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

### Breakpoint outlet reporting

`method=routed` includes every day handled by the timed wave, even a dry
day with recession or deposition. Each interval records net liquid reaching
the surface (`net_rain_mm`, including winter release), direct water leaving
the toe (`direct_mm`), its mean rate (`direct_rate_mm_h`) and sediment
export, detachment and positive deposition in kg/m. The clock groups
accepted steps before ten-minute pass aggregation. It never reruns erosion
on a coarser grid. Both daily export columns retain the production value
after checking interval sums against hourly and daily production totals.

**Soil return is booked at hour close.** The last interval of the hour
contains the full `return_mm` from the hourly soil balance. The combined
`rate_mm_h` and `peak_mm_h` include this amount. A return-only hour can
therefore show a twelvefold increase at five minutes. Use the direct
columns for physically resolved surface flow. The timing of return within
the hour remains unknown.

Daily `opening_mobile_mm` and `closing_mobile_mm` track water still moving
on the surface. The corresponding `*_mobile_kg_m` fields on daily and
interval rows track suspended sediment. For one OFE, opening suspended
mass plus detachment should equal closing suspended mass plus deposition
and export to numerical precision. A date with no routed history uses
`method=dry` or `hourly`, keeps production values and has blank direct
peak fields and no interval rows.

### Untimed runoff generation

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
[clock](../tools/subhourly/clock.rs), [outlet observer](../tools/subhourly/outlet.rs),
[paired solver](../tools/subhourly/diagnostic.rs)
and [entry point](../tools/subhourly/main.rs) only in scratch. If the patch
fails after a driver change, check where the entering rill geometry is saved
and where the hourly solve finishes. Keep the diagnostic out of production.

The first build can take several minutes. Later runs verify and reuse
`target/subhourly/<digest>/model` and ask Cargo for the executable. If the
cached sources have changed, move the indicated digest directory aside and
rerun. The digest identifies the sources only. It does not identify the
compiler, binary or deck.

Routine Python discovery checks cache integrity, invalid time steps and
existing output directories without building the diagnostic. Run the
following checks after changes to the clock, harness, breakpoint handling
or subhourly erosion timing. The direct Python command runs the two
routine checks and all five [diagnostic replays](../tools/subhourly_replays.py).
To run just the five replays, use `python3 -B tools/subhourly_replays.py -v`.

```sh
cargo test --locked --test subhourly_clock
python3 -B tools/test_subhourly.py -v
```

The Rust tests exercise clock boundaries and mixed flows. The CLI tests
compare the hourly history with the normal executable and replay a full
century for the hourly control. A breakpoint storm tests mobile water and
sediment across midnight and a dry gap within a second storm. Set `WEPP_FOREST_TEST_BIN` to an absolute
path to a matching release executable to reuse it. Otherwise the tests
build the baseline with Cargo in the working tree.

See the [clock review](work-packages/20261217_five_minute/review.md) for
regressions and the [ten-deck study](work-packages/20261217_five_minute/package.md)
for the pinned 1.0.0 replay, alternative erosion calculations and separate
routing experiment. The CLI runs the model at the current commit.
