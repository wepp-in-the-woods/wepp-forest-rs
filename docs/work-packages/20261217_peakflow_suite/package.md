# Paired hillslope test deck for peak flow and erosion

**Built and replayed 17 December 2026 on revised-peakflow.** Use 208
non-breakpoint hillslopes and 32 additional breakpoint controls for 16 of
those hillslopes. Each simulation covers the first 30 years of its station
record. All 240 controls passed the production hillslope executable. The
[diagnostic clock](../../subhourly.md) currently accepts the non-breakpoint
controls only.

## Build and run

Run from the repository root with a clean production checkout, Python 3.10
or newer, Git, tar, patch and Cargo. The archive and profiles are local.
The full replay writes about 1.1 GiB. Choose a fresh output directory.

```sh
work=$(mktemp -d)
python3 -B docs/work-packages/20261217_peakflow_suite/suite.py "$work/decks" --run --jobs 4
head "$work/decks/manifest.csv"
```

Omit `--run` to stage only. [The builder](suite.py) writes TOML controls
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

With `--run`, each control has a sibling directory with the same stem
containing production `daily.csv` and `model.log`. The `cligen` controls
also have `60/` and `5/` [diagnostic outputs](../../subhourly.md#read-the-outputs).
The builder runs the hourly control first, checks daily row counts and compares
both hourly histories byte for byte with production. The production binary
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

## Next work

Extend the scratch clock to observe [timed outflow and sediment](../../../src/continuous/erosion/timed.rs)
before the 600-second pass aggregation. Compare five-minute and hourly
means of the same departures. Preserve hourly toe return separately, include
dry-day recession and mobile stocks across midnight, and require identical
production daily histories. Use the [timed rain and breakpoint tests](../../../tests/timed_rain.rs)
for midnight, dry gaps and winter cases. Keep this reporting experiment
separate from changing rainfall resolution. Field validation still needs
independent rain, outlet discharge and sediment on the same events.
