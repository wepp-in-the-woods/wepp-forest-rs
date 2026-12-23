# S9.3 · Storm schedule replay

[Findings](README.md) · [Offline viewer](storm.html) · [R25 history](../lateral/availability/calibration.md) · [Channel methods](../mc4/README.md)

## Inputs and controls

Use the corrected-width Blackwood project `graceful-ratification`, distributed
hourly R25 with 601 hills, 2,335 OFEs, 315 reaches and outlet 916. Keep
precipitation ×1.20, rain–snow threshold −1.5 °C, Kcb 0.95 and Manning’s
n = 0.040. Only horizons originally at anisotropy 10 change to 25. These are
the [archived runs and hashes](../lateral/availability/passes-P25.csv).
All dates use fixed UTC−8. The calibration record includes these events.
The modeled area is 8.12% smaller than the gauge drainage area.
Scores compare discharge directly, without an area adjustment.

Use the five S9 floods with complete gauge coverage over the first two days.
The [earlier station archive](../../20261222_s8_blackwood/calibration/storm/README.md)
supplies the first four. For October 2021 use the [six-hour observations](october.csv)
from [NRCS AWDB](https://wcc.sc.egov.usda.gov/awdbRestApi/services/v1/data?stationTriplets=848%3ACA%3ASNTL%2C809%3ACA%3ASNTL%2C724%3ACA%3ASNTL%2C784%3ACA%3ASNTL&elements=PREC%2CWTEQ%2CTOBS&duration=HOURLY&beginDate=2021-10-21&endDate=2021-10-28).
The downloaded response had SHA-256
`5897ed163dfb5ffb2fdb4fee834b66851a65f61b3fbe542983c16f0c192d52e7`.

[Schedule selection](schedule.py) tries Ward Creek #3 (848), Tahoe City
Cross (809), Rubicon #2 (724) and Palisades Tahoe (784) in that order.
Take the first station with all nine six-hour cumulative precipitation
readings from hour 0 through 48, no decreases and positive amounts on
both days. Retain [all readings and gaps](stations.csv) in hundredths of
an inch. The selection uses no discharge data. Within each day, divide
each increment by the daily total and assign a constant rate over its
six hours. Uniform timing uses four equal shares. Neither treatment
changes spatial precipitation amounts or models a moving storm. A single
station cannot establish basin timing or intensity within a block.

## Paired histories

1. Build the coupled executable from [the shared source revision](../package.md#reproducing-the-model-revisions) with the S8 read-only
   capture in scratch. Route the archived 1980–2025 passes. Require exact
   file agreement for the outlet daily Parquet and sediment budget.
2. [Replay each hill](hills.py) from January 1980. At each first day,
   [fork](probe.py) two independent four-day trials from the single-threaded
   generated history before updating any OFE. Only the parent continues to
   the next event, ending October 27, 2021. For days one and two, first
   let the winter clock assign precipitation across midnight, including
   pending tails. Redistribute only the depth received that day. Leave
   trace accounting and pending water intact. For direct rain apply the
   selected shape to the natural rain depth. Revert to generated timing
   on days three and four. Keep the snow, surface resistance, infiltration
   and hillslope sediment equations unchanged. Liquid release can respond
   to the timing of precipitation.
3. [Verify](verify.py) the deck and archived HBP hashes, generated daily
   payload bytes, finite diagnostics, unchanged resistance multiplier,
   equal initial soil and surface stocks, area and daily received depths.
   Use HBP outlet rates for surface export. Summing internal plane outflows
   would count runon repeatedly. Daily diagnostics in [hills.csv](hills.csv)
   have offsets 0 through 3. [Supply](supply.csv) sums the first two days
   and reports stocks at their close.
4. [Reconstruct](route.py) each head and side inlet from the 601 hills,
   including lateral, tile and baseflow with the production area rule.
   Require exact generated agreement at every inlet. Use the [S9 routers](../mc4/network.py)
   built from the same production channel source at `4587bff7`. Start from
   the coupled inventory on December 1, 1996, December 1, 2005, December 1,
   2016, March 1, 2018 or September 1, 2021. Warm each method on identical
   inputs. Only the four event days change. The volume trial uses the
   same total opening stock per reach with its own storage representation.
   Check generated 600 s endpoints and stores against the capture and daily
   means against [R25](../lateral/availability/calibrated-daily.csv) at
   binary32 reporting precision. Check identical external supplies across
   routers, unchanged pre-event supply and fixed requested channel exchange.
   Account for curtailed withdrawals in each water balance. Score through
   day four only. The altered routes are water-only trials.

## Scores

[Scoring](score.py) integrates accepted linear endpoint segments for MC4
and uses interval means for the volume calculation. Average these to
ten-minute and then half-hour means. Each USGS 10336660 half hour uses
the trapezoidal integral of three successive quarter-hour readings.
All 193 samples per event are present, including the following midnight.
January 2017 includes 157 revised samples. See [weekly coverage](../../20261222_s8_blackwood/calibration/coverage.csv)
for gaps outside these windows and the missing 1982 and 1986 records.

Compare 96 paired half hours per event. Use the first day's largest
half-hour mean, its interval start and the daily volume divided by the
crest for equivalent duration. For the gauge this duration uses the
integrated half hours, which can differ slightly from the published daily mean. Midnight is the first half hour of day
two. The gauge daily mean and centered seven-day volume use official
daily values. Days −3 through −1 precede the timing change. Seven-day
bias is 100 × (modeled / observed − 1). In [metrics.csv](metrics.csv)
the fields ending in 30 or containing half_hour use half-hour support.
The legacy fields peak10, equivalent_h and after_midnight use ten minutes.
Flows and RMSE are m³/s, time offsets are minutes and volumes are m³.
The chart rounds flow series to five decimals after scoring.

## Manual reproduction

From the repository root use Linux with the [project Python environment](../../../python.md),
Rust, GNU time and patch. Supply the R25 distributed archive, S8 calibration
directory containing continuous/observations.csv and a new directory.
The replay compiles and patches a private source tree. It never edits the decks.

```sh
study=docs/work-packages/20261223_blackwood_diagnosis/storm
work=$(mktemp -d)/trial
bash "$study/replay.sh" \
  /home/workdir/blackwood-hourly-SEHELZS5/P25/full/distributed \
  /home/workdir/blackwood-s7-11-wJBQjzfU/rerun/calibration "$work"
```

The optional [offline check](browser.py) uses Python Playwright and Chromium.
Run `python -B "$study/browser.py" "$work"` in that environment.
An optional second argument supplies a local Chromium executable.
[Elapsed times](times.csv) include file I/O with six concurrent routing
jobs. The full coupled capture and hillslope replay can overlap. Their
wall times cannot be added to estimate production runtime.
