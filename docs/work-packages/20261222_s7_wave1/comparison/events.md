# Event correlation across the three hillslope models

Open [events.html](../events.html) offline. The [default statistics](event-statistics.csv)
cover ten outlets and 43 OFEs. The [input and executable record](README.md#inputs)
is shared with the daily comparison. The historical reference here is
WEPP Forest 260430. The two Rust builds are production 1.3.3 and the
distributed S7 candidate with the H2637 corrections at `d5a72f2b`.

## How close are the models?

The Rust pair has the highest Pearson correlation and the lowest
mean absolute difference on seven of eight comparable hills for runoff,
eight of eight for peak flow, and both hills where all three sediment
correlations are defined. These counts are unchanged after excluding
the single largest window for each hill and measure.

Each cell below gives the median of the individual outlet scores.
Hills carry equal weight. No events were pooled across hills.

| Measure | Hills | Statistic | Rust pair | Candidate vs Fortran | Production vs Fortran |
|---|---:|---|---:|---:|---:|
| Runoff | 8 | Pearson r | 0.995 | 0.765 | 0.766 |
| Runoff | 8 | Concordance | 0.993 | 0.389 | 0.355 |
| Peak flow | 8 | Pearson r | 0.968 | 0.727 | 0.706 |
| Peak flow | 8 | Concordance | 0.948 | 0.176 | 0.166 |
| Sediment | 2 | Pearson r | 0.998 | 0.698 | 0.722 |
| Sediment | 2 | Concordance | 0.997 | 0.228 | 0.239 |

### Where to look

- **H2637 runoff.** The candidate is closer to production in 867 of
  891 windows. Candidate vs Fortran Spearman ρ is 0.943 but concordance
  is 0.292. The models tend to rank large events similarly and often
  disagree on their size. From OFE 7 to 19 the candidate vs Fortran
  Pearson r falls from 0.951 to 0.806 while the two Rust results stay
  above 0.999. Positive-response counts vary by OFE.
- **H2637 sediment.** The Rust pair has r = 0.998. Only 239 of the 512
  windows have positive export from both Rust models. The 270 windows
  with only candidate export account for 1.266 t of its 1,323.247 t
  in the sample, or 0.096%. Frequency and exported mass give different
  impressions.
- **1143 peak flow.** All three builds track runoff volume closely.
  From 11 December 2024 through 7 January 2025, peak discharge is
  0.99345 m³/s in Fortran, 0.12814 in production and 0.12317 in the
  candidate. Removing that window raises candidate vs Fortran peak r
  from 0.327 to 0.805. The Rust pair changes from 0.979 to 0.978.
- **485 runoff.** Production and Fortran have the smallest mean absolute
  difference at 6.56 m³ per window. The Rust pair differs by 39.55 m³.
  Peak flow reverses that result, with the lowest mean absolute difference
  in the Rust pair. Aggregation matters here. On individual days the
  Rust pair leads in runoff r, while production and Fortran still have
  the smallest mean absolute difference.

Shared erosion relationships alone do not establish that the solvers
see the same water, state or time history. The [historical H2637 investigation](../../20261221_distributed_hydrology/investigation.md)
documents differences in water accounting. The [S7 coupling](../package.md#what-runs)
also changes how sediment responds to that water. The analysis above
cannot isolate any one mechanism or establish accuracy against observations.

## Definition and limitations

Use the common CLIGEN daily precipitation input. An event begins on a
positive precipitation day following zero precipitation or at the start
of the record. Include consecutive positive days and the first following
dry day when available to capture some delayed response. Windows do not
overlap or split at year boundaries. They can include snowfall, several
storms or a prolonged wet period. Consecutive runoff alone would combine
as many as 287 days on H2637. The default covers 94.1% of candidate
H2637 surface volume and 66.5% on hill 1. The daily and seven-day options
include the entire calendar before response filtering.

Within a window sum runoff and sediment and take the maximum reported
peak. Keep a window when any model has a positive value for the selected
measure and location. Use those same dates in all three pairs, including
zeros. Fortran pass admission and printed zeros are described in
[the field notes](README.md#reading-the-series). The all-positive option
excludes missed events. With that restriction the Rust pair leads
peak r on six of eight hills. The two exceptions each have only three
qualifying events. On 1143 only six windows have positive sediment in
all three models.

Pearson r measures linear association. Spearman ρ is Pearson r of the
average ranks, including ties. Lin’s concordance uses population moments
and measures agreement with the equality line. Use the mean absolute
difference in original units to assess practical size. Correlations
are blank with fewer than three windows or either series constant.
Hill 45 has only two positive outlet windows and 1641 has none.
Small samples, many zeros, related inputs and serial dependence limit
inference. The analysis is descriptive.

## Reproduce

After [building the daily report](README.md#rebuild-on-forest) run

```bash
.venv/bin/python -B "$s/comparison/events.py" "$w"
```

The builder checks the CLIGEN dates and identical forcing across the
three replay directories. It embeds daily data from the adjacent
`hillslopes.html`, shared styles and the [event template](events.html).
Open the generated `../events.html` with default controls and choose
**Export statistics** to reproduce the CSV here with browser line endings.

Chromium and WebKit ran offline. Both produced identical statistics for
all 477 combinations under seven settings. These covered the default,
precipitation only, daily, seven-day, all-positive, largest removed and
both filters together. Independent NumPy aggregation of the daily data
reproduced the counts, all four statistics and the 891 H2637 runoff
event records under the default. CSV exports store the raw values.
