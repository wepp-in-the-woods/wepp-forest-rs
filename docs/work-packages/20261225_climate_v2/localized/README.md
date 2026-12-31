# Restoring the daily temperature range

25 December 2026 · Forest 1713c9f2 · Diagnostic revision 1 ·
[Standalone report](temperature.html) · [Scores](scores.csv) · [Climate package](../package.md)

Report revision 3 · 25 December 2026. The [timing follow-up](../timing/timing.html)
uses the shared hourly explorer. The range experiment and embedded data are
unchanged. Revision 2 is preserved at `8aa8888d`.

Report revision 2 · 25 December 2026. The [scientific background](temperature.html#method)
distinguishes Förster et al.’s MELODIST temperature profiles from the
Forest regression and explains how H4 supplies hourly humidity. The
[worked example](temperature.html#correction) follows the ±3 h correction
through the opening Tahoe storm. [Scientific references](temperature.html#references)
identify the published methods. Revision 1 is preserved at `b991fdf7`.
The data, numerical results and interactive controls are unchanged.

## Reading the results

On 2,559 wet days the three-day daylight model reduced the mean daily
range from 8.64 to 6.04 °C. At Lake Tahoe it reduced 9.57 to 6.36 °C.
It missed 261 of the 666 days that had both a temperature at or below
freezing and one above freezing, including 61 of 161 at Tahoe.

The ±3-hour candidate reproduces both supplied extrema and leaves the
daylight model’s endpoints unchanged. The observed mean absolute jump
across 1,210 consecutive wet-day boundaries was 0.51 °C. Daylight and
the candidate both gave 0.90 °C, compared with 1.59 °C for a linear
stretch. Interior changes can grow as a result. The 95th percentile
absolute within-day change rose from 1.35 to 1.79 °C (observed 2.77 °C).

Across 4,748 wet hours from −3 to +5 °C, air temperature MAE moved
from 1.57 to 1.65 °C. Among 3,969 unambiguous reports the correction
lost 13 snow hits and 11 rain hits. The candidate lowered daily freezing
and thawing degree-hour MAE from 3.34 to 2.99 and 12.32 to 12.09 °C·h.
A ±2-hour taper retained more phase accuracy. A ±4-hour taper gave
smaller errors in daily hours at or below freezing.

The report opens on 22 January 2024 at Lake Tahoe to show a limitation.
Both rain and snow were reported. The daylight curve stayed above 0 °C.
Correction restores the observed low in the morning even though the
observed low first occurred in the evening. Reproducing a daily crossing
does not establish the right phase at the right hour.

## Design

Use the [solar evaluation](../solar/README.md) and its
[humidity and phase rules](../humidity/README.md). This study reuses
the 2021–2025 test years for exploratory radius comparisons. Only days
with valid H4 pairs and complete 24-hour station records and neighbors
are included. Daily bounds are the lowest and highest hourly observations
from that same day. A production climate file can have different bounds.
No watershed histories, fitted phase offsets or precipitation adjustments
enter this comparison.

Find the first minimum and maximum among local bins 01 through 22 of
the predicted daylight curve. For each anchor use the residual between
its value and the corresponding supplied daily bound. Multiply this by
a half-cosine taper on each side, reaching zero at the closest of the
nominal radius, the opposite anchor or the first or last bin. Add both
weighted residuals to the original curve and limit the result to the
daily range. The generator verifies both extrema to 1e−12 °C and requires
exact preservation of the boundary values. There were no coincident
anchors. Flat profiles and record edges need explicit treatment before
production use.

The airport and date filters apply to the hourly plot. Selecting a new
airport also sets the results sample, which can then be set independently.
The four headline values always describe the ±3-hour candidate across all
six sites. The observed-air row in phase results still uses reconstructed
humidity. Trace and absent precipitation do not get a modeled fraction.
The measured wet-hour sky report is categorical. No fractional observation
or snowfall volume is inferred.

## Reproduction

From the repository root reproduce the [solar study](../solar/README.md#reproduction)
through its temperature step, retaining the scratch directory and verifying
the input hashes. Then run the following commands using that directory.

```sh
p=docs/work-packages/20261225_climate_v2/localized
uv run --locked --group analysis python -B "$p/render.py" "$tmp"
git diff --exit-code -- "$p/scores.csv" "$p/temperature.html"
```

The [generator](render.py) joins hourly data to source temperatures,
checks the preceding profiles against the unchanged phase probe, and
embeds the shared theme, scripts, styles and comparison data. No browser
network requests are required for analysis. The package and source links
refer to companion documents.

The day export uses local standard hour bins. Display series store air to
0.001 °C and snow fraction to 0.0001, retaining the side of the 0.5
classification threshold. Scores use full-precision inputs. The aggregate
export contains seven profiles for the chosen sample. Counts are wet
days, transition wet hours, eligible phase reports, crossing days, missed
crossings, class totals and hits, and consecutive day pairs. Temperatures,
biases, changes and MAE are in °C, accuracy is percent and fraction MSE is
dimensionless. Freezing-hour bias and MAE use hours per day. The two
degree-hour metrics are daily absolute errors in sums below and above
freezing. Positive bias means modeled values exceed observations.
