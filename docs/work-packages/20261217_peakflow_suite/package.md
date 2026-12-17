# Paired hillslope test deck for peak flow and erosion

**Built and replayed 17 December 2026 on revised-peakflow.** Use 208
non-breakpoint hillslopes and 32 additional breakpoint controls for 16 of
those hillslopes. Each simulation covers the first 30 years of its station
record. All 240 controls passed the production hillslope executable. The
[diagnostic clock](../../subhourly.md) checks all 240 against production.
See the [routed comparison](#breakpoint-reporting-intervals) for the
effect of changing only the reporting interval.

See the [rolling five-minute candidate comparison](candidates.md) for the
separate P0–P6 replay and dispositions.

## Build and run

**Manual investigation only.** Run the 240 controls only when explicitly
requested for a specific investigation. Never attach this replay to Cargo
tests, Python test discovery, CI, release checks or general verification.
The CLI requires an explicit `--manual-run` to replay. It rejects CI and
pytest execution contexts. Importing the module cannot start a replay.

Run from the repository root with a clean production checkout, Python 3.10
or newer, Git, tar, patch and Cargo. The archive and profiles are local.
The full replay writes about 2.3 GiB. Choose a fresh output directory.

```sh
work=$(mktemp -d)
python3 -B docs/work-packages/20261217_peakflow_suite/suite.py "$work/decks" --manual-run --jobs 4
head "$work/decks/event-summary.csv"
```

Omit `--manual-run` to stage only. [The builder](suite.py) writes TOML controls
relative to each station directory. The manifest gives the archive ID,
station, first year, profile, burn severity, texture, climate type, control
path and climate SHA-256. IDs are local to the station. Run controls
individually. For example, use the high-severity clay loam at Canoga Park.

```sh
cargo run --quiet --release --locked --bin wepp-forest-rs -- run \
    "$work/decks/746/p4-bp5.toml" > "$work/production.csv"
python3 tools/subhourly.py "$work/decks/746/p4-cligen.toml" \
    --minutes 5 -o "$work/diagnostic"
```

With `--manual-run`, each control has a sibling directory with the same stem
containing production `daily.csv` and `model.log`. All controls
also have `60/` and `5/` [diagnostic outputs](../../subhourly.md#read-the-outputs).
The builder checks daily row counts, runs the 60-minute control before the
five-minute diagnostic and compares both daily histories byte for byte with
production. The production binary
builds from the checkout and the scratch diagnostic archives Git HEAD.
`version.txt` records the revision and diagnostic source digest.
Model runs clear inherited `WEPP_WQ_*` settings.

## Sampling design

The [initial ten-deck comparison](../20261217_five_minute/review.md) was
dominated by McKenzie P4. This experiment crosses the [13 station records](stations.csv)
in the single-OFE hourly archive with at least 30 years and no active water
quality configuration with **four textures × four burn severities**. Use
the longest archived control at each station, with the first inventory row
breaking ties. Each station supplies the same weather to all 16 profiles.

The [profiles](profiles/) come from the forest rows of the [Disturbed matrix](../20261214_disturbed_equifinality/cases.csv)
generated with WEPPpy `32d8efa320e54a017a879e7b6a1c09d670e8b478`.
The original inputs matched the recorded physical SHA-256 values before
removing soil build dates and trailing whitespace. Four management files
are shared across textures. The 9002 soils retain the treatment-specific
conductivity and erodibility settings. All cases use the [P4 geometry and sidecars](../../../diagnostics/hillslopes/disturbed/p4/),
including the 87.9 m long, 102.4 m wide slope and hourly balance.
These are controlled weather substitutions. The terrain, soils and fixed
burn treatments do not describe actual conditions at the stations or a
30-year post-fire recovery sequence.

### Non-breakpoint experiment

[Untimed results](untimed.csv) cover 2,279,136 hillslope-days at model
revision `ee1f99cae126b98aa06ac86bcb422ef1b9354e3e`. The five-minute
diagnostic holds hourly hydrology and overnight state fixed. The peak
is a mean generation rate before routing. The hourly control reproduced
both peak and sediment exactly on all 25,632 selected hillslope-days.
These represent 10,754 distinct station dates, with frequent reuse across
treatments. Retain the 31 cases without eligible runoff in coverage counts.

| Severity | Cases with direct runoff out of 52 | Eligible hillslope-days | Median of case median peak ratios, 5 min / 60 min | Change in summed export on eligible days |
| --- | ---: | ---: | ---: | ---: |
| Unburned (0) | 27 | 302 | 1.20 | −9.4% |
| Low (1) | 49 | 1,083 | 1.57 | +1.4% |
| Moderate (2) | 49 | 1,211 | 1.77 | +1.0% |
| High (3) | 52 | 23,036 | 2.52 | +17.9% |

Only cases with eligible days contribute peak ratios. High severity supplies
89.9% of the eligible days. Compare by severity and station before pooling.
Across all histories, paired export summed to 86,835.976 kg/m hourly and
93,634.461 kg/m with five-minute substitutions. These totals check the
replay across profiles. They have no watershed interpretation.

The largest daily peak change was Middlebourne, profile 64, year 6 day 208,
from 24.10686 to 118.78841 mm/h. The largest daily export change was Canoga
Park, profile 4, 1995 day 3, from 49.98503 to 61.15521 kg/m. Match the
sole OFE by station, profile, climate year and Julian day. The diagnostic
CSVs retain double-precision results.

### Breakpoint experiment

Alpine AZ, Alta UT, Canoga Park CA and Middlebourne WV span different
precipitation seasons and temperatures. Each uses the four clay-loam burn
treatments and two generated rainfall grids. The [generator](../../../examples/peakflow_climate.rs)
calls the pinned Forest storm reconstruction, starts the storm at midnight
and scales its cumulative depths to the source daily precipitation.
It samples every five minutes and takes every twelfth endpoint for the
hourly file. The final partial slot ends at the next grid boundary. Both
grids preserve every hourly cumulative depth, including the final depth.
The builder independently checks the dates, weather fields, daily totals
and hourly agreement. These are synthetic breakpoint inputs. They supply
no independent evidence of storm timing.

[Breakpoint results](breakpoint.csv) compare **rainfall input resolution**
in two full production histories. The timed path routes water and five
sediment classes on its internal clock. Each history carries its own state
overnight. Both `bp60_peak_mm_h` and `bp5_peak_mm_h` are maxima of reported
**hourly** outlet rates. Production daily CSV precision applies. Each
column pair covers 175,316 hillslope-days. Across the 16 profiles, runoff
summed to 73,070.825 and 73,818.352 mm and export to 5,078.311 and
6,026.451 kg/m for hourly and five-minute forcing respectively.

| Largest absolute daily change on profile 4 | Station, climate year, Julian day | Hourly rain | Five-minute rain |
| --- | --- | ---: | ---: |
| Runoff (mm) | Canoga Park, 1983, 27 | 67.00996 | 56.981125 |
| Hourly outlet peak (mm/h) | Alta, 1999, 153 | 1.4847189 | 8.486629 |
| Export (kg/m) | Canoga Park, 1995, 3 | 51.11973 | 60.91522 |

## Breakpoint reporting intervals

**Verified 17 December 2026.** The [outlet observer](../../../tools/subhourly/outlet.rs)
samples the [accepted wave and sediment steps](../../../src/continuous/erosion/timed.rs)
before aggregation for the pass file. The hydraulic solver already splits
steps at minute boundaries. All allowed reporting intervals align with those
boundaries. The observer rejects any step spanning two reporting bins.
The production source was `9ed4cb35def8a9b56f2fb0d4d51e4f9de6489f41`
and the patched source digest was
`0689a343a723375f3c44ce2b9274f1b25c13d2823e5529268236b181c207abfe`.

For each [control](routed.csv) hold rainfall input fixed and compare the
largest five-minute and hourly means of **direct routed surface outflow**.
Each row below pools days with positive direct outflow. The CSV also
reports the median within each control. The rainfall treatments produce
different sets of wet days.

| Rain input | Days with a routed history | Days with direct outflow | Median daily peak ratio, 5 min / 60 min | Export on routed days at either reporting interval (kg/m) |
| --- | ---: | ---: | ---: | ---: |
| Hourly | 49,858 | 1,059 | 2.89 | 2,703.315 |
| Five-minute | 49,858 | 1,283 | 3.20 | 3,653.928 |

The largest increase was at Middlebourne on profile 4, year 6 day 208
with five-minute rainfall. The hourly peak was 16.39252 mm/h and the
five-minute peak was 82.74490 mm/h. Export remained 13.32731 kg/m.
For hourly rainfall the largest increase was Middlebourne profile 1,
year 29 day 245, from 8.85235 to 48.64121 mm/h. See the
[one-case example](../../subhourly.md#observe-a-breakpoint-storm).

Keep the hourly soil return separate from the direct peak. In 4,431
routed cases with positive water and zero direct outflow, all the water
came from return. For example, on Alpine profile 2 with hourly rain,
year 25 day 273, the combined hourly maximum was 2.24726 mm/h. Assigning
the return to the last five minutes of each hour gives 26.96709 mm/h.
The direct rate and sediment export were both zero. This illustrates the
bookkeeping effect of the hourly soil clock.

### Verification

Both diagnostics preserved all 240 production daily histories byte for
byte, including the full 350,632 breakpoint hillslope-days. Daily export,
hourly peak references, runoff and opening and closing mobile stocks
matched across reporting intervals. The [previous rainfall comparison](breakpoint.csv)
and [untimed results](untimed.csv) reproduced byte for byte.

An independent check grouped 28,718,208 five-minute rows by control,
OFE, climate year, Julian day and hour. The maximum discrepancies from
the 60-minute rows were 6.40 × 10⁻¹⁴ mm for liquid, 3.56 × 10⁻¹⁴ mm for
direct water, zero for soil return and 1.07 × 10⁻¹⁴ kg/m for export.
Opening suspended mass plus detachment minus deposition, export and
closing mass agreed within 2.67 × 10⁻¹⁵ kg/m per interval. The observer
also checks the five sediment classes individually against the
model stocks.

The generated storms left no mobile stocks at midnight. A separate
[regression](../../../tools/test_subhourly.py) places 25 mm in the last
half hour of day 59 at Grand Lake and checks water and sediment carry,
dry-day export and an intrastorm gap at 1, 5 and 60 minutes. Run
`cargo test --locked --test subhourly_clock` and
`python3 -B tools/test_subhourly.py -v` for the focused checks.

## Five-minute erosion activity

The 17 December 2026 manual replay used production revision
`2ac95a97d15cd1b85a6cff94cf5a55ceb8a06262` and the diagnostic digest above.
The manifest, untimed, breakpoint and routed summaries matched the previous
replay byte for byte. The [event report](event_report.py) writes
`events.csv` and [event-summary.csv](event-summary.csv) under the replay
directory. Rebuild just these two files from a completed replay with

```sh
python3 -B docs/work-packages/20261217_peakflow_suite/event_report.py "$work/decks" --jobs 4
```

The event key is control, climate year, Julian day and OFE. The control
includes station, profile and forcing type. The same storm may occur in
multiple treatments. Multiple pulses on one day share a row. A storm
crossing midnight has a separate row on each modeled event day.

* **Erosion** means positive gross detachment (`detachment_kg_m > 0`) in a
  five-minute interval. A simultaneous deposit does not cancel detachment.
  `erosion_intervals` counts active intervals. Multiply by five for the
  minutes covered by active bins. Activity may occupy only part of a bin.
* `erosion_runs` counts consecutive groups. `erosion_discontinuous` is 1
  when at least two groups are separated by a complete zero-detachment
  interval. Leading and trailing zeros do not count as gaps. The total
  and longest internal gaps are in five-minute intervals.
  `erosion_windows_min` lists start-inclusive, end-exclusive minute ranges
  from midnight, separated by vertical bars.
* `export_*`, `runoff_*` and `direct_*` independently count positive
  sediment export, combined water and direct water. Interpret the combined
  water gaps with care because of hourly toe return.
* All 125,348 refined or routed days have exactly 288 time-ordered bins,
  including 103,870 with no detachment. Missing, extra or repeated slots
  fail the report. An additional 88,708 hourly-only days retain their daily
  results with **blank** activity fields. Filter `minutes=5` for observed
  interval counts. Days classified as dry without interval data are omitted.

| Input | Five-minute event-days | With detachment | Median active bins when eroding | With interrupted detachment | Share of eroding days |
| --- | ---: | ---: | ---: | ---: | ---: |
| Untimed CLIGEN | 25,632 | 19,136 | 10 | 2,098 | 11.0% |
| Hourly breakpoint | 49,858 | 1,059 | 11 | 49 | 4.6% |
| Five-minute breakpoint | 49,858 | 1,283 | 9 | 47 | 3.7% |
| All | 125,348 | 21,478 | 10 | 2,194 | 10.2% |

Across the 305,904 erosive intervals, 2,118 event-days had two runs,
62 had three and 14 had four. The median longest gap among interrupted
days was 10 minutes. Of 96 breakpoint days with interrupted detachment,
36 also had interrupted export. Another 59 had a single export period.
In 54 of those 59, export stayed positive through every interval of every
detachment gap. The last day had no export. On Canoga Park profile 4 with
five-minute breakpoint rain, 1996 day 362, all 0.00001957 kg/m of detached
sediment redeposited.

For example, Canoga Park profile 4, five-minute breakpoint rain, 2009
day 287, had 32 erosive bins in `0-70|80-170`. Gross detachment was
24.62502 kg/m. Export was 24.53703 kg/m in 35 consecutive bins.
This distinction matters when testing whether fewer solver calls can
capture the timing of both detachment and delivery.

The [model-free checks](check_events.py) exercise gaps, a run crossing an
hour, missing observations and manual execution guards. Run them directly
with `python3 -B docs/work-packages/20261217_peakflow_suite/check_events.py`.
An independent scan of the raw intervals checked the active counts, run
counts, gap lengths and export counts for every observed day.

## Next work

Compare direct outlet rates and integrated sediment with independent
short-interval observations. Separate saturation return from measured
quickflow where possible. Retain the hourly production soil clock until
the timing of that return is independently constrained.

## Default five-minute report

The [P6b integration](integration.md) adds a rolling direct peak to
eligible hourly runs. The commands for aligned diagnostics and candidate
comparisons remain manual.

## Candidate experiment

[Screened on all 240 controls](candidates.md). Compared P0 hourly and P5 native timed surface discharge with
P1 reconstructed excess, P2 concentration time, P3 nonlinear storage,
P4 reduced wave and P6 adaptive hydraulics and erosion. The common interface is
in [contract.rs](../../../tools/peakflow/contract.rs). Keep candidate modules
on separate branches. Measure the largest rolling 300 s mean separately from
the highest step mean. Audit water remaining at midnight. Production stays
hourly. A model comparison alone cannot establish field accuracy.
