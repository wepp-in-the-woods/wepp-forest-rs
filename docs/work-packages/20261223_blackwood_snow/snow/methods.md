# S13 · Reproduce the comparisons

December 23, 2026 · [Findings](README.md) · [Review decision](../package.md) · [Fixture notes](../../../../tests/fixtures/snow.md)

Use the [analysis group](../../../python.md) from the repository root.
The portable baseline uses only repository data. We checked all 362 files
before running it and reproduced the [opening contrasts](../package.md#opening-evidence).
We also verified the local global phase archive and compared its Tahoe
extract byte for byte using the fixture instructions.

```sh
s=docs/work-packages/20261223_blackwood_snow
sha256sum --quiet -c tests/fixtures/snow.sha256
.venv/bin/python -B "$s/baseline.py"
```

The full analysis needs the retained [S12 archive](../../20261223_blackwood_diagnosis/calibrated/methods.md)
including D.csv, S.csv, both sets of Rust WAT and HBP files, logs and channel
outputs. The [wepp_260430 comparison](../forest/README.md) also needs F.csv
and the archived 260430 WAT, PASS and input files. The distributed
analysis uses the original generated controls from the [S9.3 archive](../../20261223_blackwood_diagnosis/storm/methods.md)
for the direct infiltration and temporary surface stores. The other
schedules never enter the ledgers. Rust revisions were `fd748085` and
`41cb7ccf` respectively, with [identical model sources](../../20261223_blackwood_diagnosis/package.md#reproducing-the-model-revisions).
No new simulations are required. Run the [manual check](../verify.sh)
with fresh scratch space.

```sh
s=docs/work-packages/20261223_blackwood_snow
out=$(mktemp -d)
bash "$s/verify.sh" /home/workdir/blackwood-three-TOsLHmyQ /home/workdir/s93-1mMmBWLE "$out"
```

This reproduces and compares the saved tables, including [snow closure](../balance/README.md),
[soil budgets](../soil/README.md), [outlet budgets](../outlet/README.md) and [Fortran checks](../forest/README.md).
The extra files `$out/snow/daily.csv` and `$out/snow/intervals.csv` hold
every daily pair and individual spell, including input and quality columns
in the daily file. To check the annual spreads, field aggregates and event
identities without the archives, use a fresh directory with the saved tables.

```sh
s=docs/work-packages/20261223_blackwood_snow
out=$(mktemp -d)
cp "$s/snow/"*.csv "$out/"
.venv/bin/python -B "$s/snow/field.py" "$out"
.venv/bin/python -B "$s/snow/summary.py" "$out" "$s/outlet"
for table in inventory regional ward spread; do cmp "$s/snow/$table.csv" "$out/$table.csv" || exit 1; done
```

## Observations and chronology

- USDA NRCS National Water and Climate Center AWDB SNOTEL, California.
  Stations 848, 809, 724 and 784 use the [frozen responses](../../../../tests/fixtures/blackwood_snow/observations/sources.csv)
  prepared December 23, 2026. [Field code](field.py) uses [S8 metadata](../../20261222_s8_blackwood/calibration/storm/sites.csv),
  feet × 0.3048, and great-circle distances with mean radius 6,371 km.
- CSS Lab 428:CA:SNTL uses the June 25, 2026 [donor snapshot](../../../../tests/fixtures/snotel_observed/observations/provenance/snotel_css_lab_ca.json).
  Its normalized series has only 7,047 populated SWE and 8,323 cumulative
  precipitation records. We verified both source hashes in that provenance
  file. [css.py](css.py) retains date, value, QC and QA from five published
  elements in [428.json.gz](428.json.gz). This preserves 15,212 SWE and
  15,068 PREC values and agrees with every populated overlapping value
  in the normalized series. Do not treat blank normalized entries as zero.
  Only rebuilding the extract needs the donor cache. Its station metadata
  give 6,890 ft, distinct from the donor deck elevation. All five station
  clocks use UTC−8. No CSS model results enter this comparison.
- [Comparison code](compare.py) first expands the calendar, then differences
  consecutive endpoints in integer tenths of an inch. Each tick is 2.54 mm.
  On October 1 take the reported new accumulation itself, including any
  positive amount, and continue SWE across the reset. Reindexing preserves
  missing observations. January 1, 1982 has no preceding local reading.
  The one daily gauge decrease at Ward (August 13, 2018, −2.54 mm, V)
  stays signed. Flags `p_down` and `gain_gt_p` identify decreases and
  ΔSWE > P. `PREC`, `WTEQ`, `SNWD`, `TMIN`, `TMAX` retain QC/QA codes,
  with a dash for a missing code. `prev_` denotes the prior endpoint.
  `strict` requires QC V for P and SWE at both ends, even across resets.
  The primary record includes edited and corrected data. No site has a
  complete pre-peak window of only V endpoints. The strict subsets select
  a different sample of storms.
- The [subdaily Ward table](ward.csv) differences consecutive gauge readings,
  assigns the interval to the day before its ending midnight when applicable,
  and retains signed increments, endpoint temperatures and QC. The two
  extracts have six-hour and one-hour spacing, respectively. Positive
  increments mark wet intervals. Midnight SWE and signed daily sums agree
  with the daily archive. TOBS is an instantaneous endpoint. The archive
  supplies daily hill extrema, not model temperatures during observed wet
  hours. No hourly model states were reconstructed for attribution.
- Celsius = (°F − 32) / 1.8. Depth in metres = SNWD × 0.0254.
  Positive SWE in mm divided by positive depth in m gives kg/m³.
  Zero depth is usable for depth comparisons. [Climate statistics](climate.csv)
  pair each quantity on its own available dates. Counts in [inventory](inventory.csv)
  cover all 16,071 scored days. PREC missing refers to the daily increment.
  `source` is CLIGEN depth, `low/high` are daily CLIGEN °C, `D_p/S_p`
  are received WAT depths. Difference stocks before any selection.
  D and S have identical wet and snow-presence masks. For lag +1 pair
  model day t with station day t+1, shifting complete observations including
  increments and flags. Repeat at −1. The model calendar and event masks
  stay fixed. Only lag zero uses the station's exact water-year boundaries.

## Reduction rules

- [Years](years.csv) require October through September plus the preceding
  stock with no P or SWE gaps. Use the earliest maximum. `pre_p` and
  `pre_rm` accumulate through the station peak inclusive. `margin` uses
  each series' own opening stock and P against the station maximum.
  `on_peak` is the stock on that day. `mar` is March 31, `gone` the
  first zero after the year's last positive stock. `dry_change` sums
  signed changes on jointly dry, packed November–March dates. Spring runs
  April 1–July 31. All water quantities are mm. [Summary code](summary.py)
  computes paired differences by year, checks day and interval totals,
  and joins [outlet years](../outlet/years.csv) by calendar spring.
  [Spread](spread.csv) reports quartiles and signs. These describe
  variability, without assuming independent days or sites.
- [Samples](samples.csv) and [class years](by_year.csv) sum the daily
  quantities over the selected days. `ND` means November–December and
  `NM` November–March in calendar 1982–2025. Thus yearly groups here
  can include partial boundary winters. Wet means P > 0 in both series,
  dry means zero in both, pack means both opening SWE > 0. `bare` and
  `pack` require joint wetness and `dry` requires a pack. The disjoint
  [partition](partition.csv) assigns wetness disagreement before opening
  stock disagreement. Counts for quality fields are numbers of days.
  [Contrasts](contrasts.csv) give the earliest unequal change, largest
  absolute gap and first gap above one tick with P within one tick, no
  gain above P and varying valid extrema. Selected [event days](days.csv)
  accompany the [interval totals](events.csv). Overlapping events are
  separate comparisons. Event temperatures are extrema over complete
  windows and depth and density are closing values.
- Use measured maxima below 0 °C for cold and minima above 0 °C for
  warm. Touching or spanning freezing is mixed. Unknown includes absent
  or reversed extrema. [Spell summaries](spell_summary.csv) group
  consecutive dates of the same class within November–March, then use
  extrema over the whole run, with any unknown day making the spell
  unknown. A single day can be a spell. Some station series include
  stretches of exactly 0/0 °C (151 days at Ward). `varyingT` excludes
  equal and missing extrema. `warmV` requires warm and strict endpoints,
  `bothWarm` also checks the hill minimum on warm days without a V filter.
- `consistent` excludes decreases and gains above P. `nearP` limits
  absolute daily P difference to one tick, `nearPconsistent` also
  excludes gains above P. `sameStock` compares opening SWE within a tick.
  These are resolution checks, not confidence limits on true inputs.
  `dryInterior` requires jointly dry days immediately before and after.
  `interiorV` adds strict endpoints and removes positive pillow changes.
  Subsets overlap and zero-count groups are absent.
- Apply the [S12 week rules](../../20261223_blackwood_diagnosis/drainage/methods.md)
  independently to ND and NM. Rank daily means on complete centered
  weeks, chronological tie break, at least seven days apart, intersect
  ±3 days with the season. `obs20/50` use gauge centers and `any20/50`
  the union with F, S and D centers. `in_` and `out_` partition each
  selection. All four ND masks reproduce the archived flags exactly.
  The opening 104 bare and 682 dry counts are checked again. Tables
  retain ten significant digits. Native precision is discussed in the
  [balance audit](../balance/README.md).

## Interactive report

[Blackwood Creek](../blackwood.html) embeds the [shared theme](../../../../tools/pages/theme.css),
charts and compressed data in one file. Open in a browser supporting
DecompressionStream. Chart labels toggle individual lines without changing
the readout, calculations or export. Hover or tap to inspect a date.
With chart focus, use left and right arrows, Home or End. Choose a water
year in Snowpack or use the button above its year table. Missing dates
break the observed line. CSS Lab uses only its complete years.

The [generator](../render.py) checks the saved snow and Fortran results against the
scratch directory created by [verify.sh](../verify.sh). It reads the
continuous station and hill pairs from that directory, together with
the S12 gauge record and scores and the saved S13 tables. The [phase trial](../basin/README.md#reproduce) adds the two outlet
series and verified station histories under a separate data key. It
checks the saved basin tables and station hashes. The generator embeds
both the [shared charts](../report.js) and [phase controls](../basin/phase.js)
in one offline report. From the repository root after
running the full check above, with `out` pointing at the S13 results and `work` at the basin replay, run

```sh
s=docs/work-packages/20261223_blackwood_snow
.venv/bin/python -B "$s/render.py" "$out/snow" "$work/analysis" "$out/blackwood.html"
cmp "$out/blackwood.html" "$s/blackwood.html"
```

**Airborne & gridded snow** uses the [separate spatial replay](../spatial/README.md#reproduction).
The main CSV includes all survey and storm comparisons. Additional buttons
export grid coverage, complete water budgets and both USGS peak records
for January along with the April maximum. Changing the flight close or the
SNODAS alignment leaves observed values unchanged.

The all-years hydrograph groups daily means by calendar month and displays
October first. Seasonal volumes average annual totals. Daily statistics
use dates with both an observation and a value for that model, including
gauge estimates. The F line shows wepp_260430. Fortran snow depth and
density remain blank. All three temperature curves share the CLIGEN input.
RMSE is the square root of the mean squared daily
difference. The snow-condition bars divide signed totals by selected days.
Storm shading follows the budget interval. Snow totals below the charts
always refer to the original event. Use the daily download for paired
observations, the basin export for individual budget terms and the hill
export for terminal delivery. Both follow-up intervals begin on day one.
The first two days are also part of the seven-day window.

After the [viewer build](../../20261223_pages_viewer/package.md#local-verification),
use the [browser checks](../browser.py) with Playwright and Chrome.
Give the built site directory ending in `wepp-forest-rs` as the first
argument and the local browser executable as the second.

```sh
uv run --no-project --with playwright python -B "$s/browser.py" \
  "$preview/wepp-forest-rs" /usr/bin/google-chrome
```
