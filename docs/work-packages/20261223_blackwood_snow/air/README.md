# Blackwood snowpack with daily and embedded hourly temperature

25 December 2026 · Forest `ef58062a` · cligen-rs `b63800b` · WY 1983–2025

[Interactive report](stations.html) · [Work package](../package.md) · [Six-airport study](../../20261225_climate_v2/hourly/README.md) · [Historical watershed comparison](../watershed/README.md)

## Decision

Keep smoothed daily temperature as the control. Hourly ERA5-Land reduced
mean absolute SWE error at Ward Creek in 2022 from 34.6 to 23.3 mm with
RST and from 533.3 to 491.5 mm with Harder–Pomeroy (H–P). The 43-year
record reverses that result at Ward and across the four stations.
The improvement in H–P precipitation classification at Lake Tahoe Airport
did not carry through to a consistent gain in snow storage here.

| Phase and temperature | SWE MAE (mm) | Accumulation MAE (mm) | Depletion MAE (mm) | Peak bias (mm) | Peak lag (d) | First zero lag (d) | Depth MAE (m) | Daily NSE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| RST daily | 117.6 | 116.0 | 120.4 | +19.8 | +9.3 | +3.9 | 0.384 | 0.562 |
| RST hourly | 124.9 | 120.9 | 130.2 | +37.6 | +12.9 | +6.1 | 0.437 | 0.516 |
| H–P daily | 326.6 | 229.8 | 426.8 | +624.0 | +37.0 | +37.0 | 1.336 | −2.175 |
| H–P hourly | 328.4 | 226.3 | 433.6 | +620.8 | +39.3 | +38.6 | 1.346 | −2.203 |

These are equal station means in distributed mode. [Scores](scores.csv)
include both hydrology modes. [Annual results](years.csv) separate
peak-to-peak differences from bias on the observed peak date and April 1.

- H–P hourly improved accumulation in 99 of 172 station winters and
  depletion in 50. It still stored about 621 mm too much at peak.
  A later first zero can follow a larger starting stock, further snowfall
  or slower release. Post-peak error alone cannot identify melt rates.
- With RST daily, peak biases of +163 mm at Ward and +327 at Rubicon
  offset −45 at Tahoe City Cross and −365 at Palisades. The mean absolute
  peak error was 271 mm. Palisades was the one site where hourly RST
  reduced full-record daily MAE (154.7 to 151.4 mm).
- The [paired uncertainty check](changes.csv) gives hourly minus daily
  MAE of +7.27 mm for RST (95% interval +0.01 to +14.39) and +1.80 for
  H–P (−3.15 to +6.76). The small lower bound for RST is sensitive to
  sampling. [Resample](uncertainty.py) 43 whole water years with
  replacement 10,000 times, retaining all stations and cases together
  and weighting full years by length. These percentile intervals assume
  exchangeable winters and omit spatial, measurement and structural
  uncertainty. The sites and years informed earlier work.

The subsequent [spring retention study](../retention/README.md) compared
entering SWE, snowfall, retained rain and liquid release at all four sites.
Use independent phase and melt evidence where available. Keep adoption,
watershed retuning and further calibration on hold for operator review.

## Controlled experiment

[Run setup](run.py) uses the [four SNOTEL coordinates](../../20261222_s8_blackwood/calibration/storm/sites.csv)
and the [earlier station map](../calibration/design.md). Each site gets
the same level 1 × 1 m single-OFE test plot, S12 hillslope 195 management,
soil and sidecars, hourly water balance and snow densities 100 and
250 kg/m³. The plot isolates the weather treatment within each site.
It can pond water and does not represent local slope, vegetation or
outlet response. The previous proxy hillslope fits and historical
`wepp_260430` comparison remain in the [earlier study](../calibration/README.md).

- Use the [nearest gridMET cells](pixels.txt) for daily precipitation
  ×1.20, temperature, RH extrema, radiation and wind. Convert K to °C
  and daily mean W/m² to langleys/day with factor 2.0645. Use the same
  Tahoe CA 48758 parameter file, Fourier interpolation and zero RNG burn.
  CLIGEN supplies scalar dew point without the wepppy Tmin clip.
- Compare Forest smoothed v2 with v3 `bounded_smooth_v1` using the
  ERA5-Land 2 m temperature profile at the nearest cell, without
  elevation adjustment. Use 403,248 hourly samples per station in fixed
  UTC−08 days. CLIGEN constrains hourly temperature to the daily extrema.
  Check equality of all shared weather and storm columns. Both use
  MELODIST H4 inputs. H–P uses hourly humidity, which responds to the
  reconstructed temperature. RST uses the S12 −1.5 °C threshold and
  H–P uses zero offset. Neither rule was refit.
- Run distributed and standard from 1 January 1980 through 31 December
  2025 continuously. The 32 primary histories plus 8 Rubicon sensitivity
  runs each have 16,802 days. Score 15,706 days per station from 1 October
  1982 through 30 September 2025, including zero SWE and edited values.
  Match NRCS SNOTEL WTEQ on the same calendar date to simulated closing
  SWE. Retain [observation flags and units](../snow/methods.md).
  Depth uses available SNWD, including zeros, on 8,080 days per site
  and 8,444 at Palisades. Station reporting times, canopy, grid elevation
  and the footprint of a snow pillow can all affect comparisons.
- [Scoring](measure.py) uses the first maximum, then first value at or
  below half of that peak and first zero for each series. New snow can
  follow. Lags and biases are simulation minus observation. Accumulation
  runs through the observed peak and depletion through September 30.
  Average each period's daily absolute error within year, then average
  winters equally. Full-record MAE, Nash–Sutcliffe efficiency and original
  Kling–Gupta efficiency use daily pairs. Selecting only SWE QC V changes
  storm coverage and reverses the small H–P difference (434.8 to 434.3 mm).
  The [report](stations.html) shows distributed daily values rounded
  to 0.01 mm SWE and 0.001 m depth. Score calculations use original values.
  Exported received and liquid are WAT P and RM. RM includes melt.

## Rubicon input audit

The wepppyo3 PRISM temperature-ordering fix `d3e51c2` and McCall
regression `8d716ba` concern spatial revision. This experiment reads
gridMET directly. In the two original NetCDF fields at 38.983333° N,
120.141667° W the following five pairs were already inverted before any
unit conversion. No PRISM revision was invoked. The upstream cause of
these gridMET values is unknown.

| Date | Tmin (K) | Tmax (K) |
|---|---:|---:|
| 2010-10-03 | 281.5 | 280.1 |
| 2010-10-23 | 277.1 | 275.7 |
| 2015-10-17 | 279.9 | 279.4 |
| 2017-11-04 | 273.6 | 273.2 |
| 2018-11-22 | 272.2 | 272.1 |

For these rows only, use the midpoint for both extrema to preserve
the mean without imposing a range. Set `source_observed=false`, retain
precipitation and station observations and mark the daily export.
[Swapping the bounds](rubicon.csv) instead in complete histories changed
no RST SWE. Across H–P cases the largest daily difference was 0.112732 mm
(standard daily, 20 December 2018) and absolute NSE change stayed below
0.000027. The archived inputs retain the raw values.

## Physical checks

[Balances](balances.csv) include all days and terminal storage. Starting
with zero SWE, the largest absolute daily residual P − RM − ΔSWE was
0.000242 mm or less in distributed mode and 0.002518 mm or less in
standard. Absolute full-history residuals stayed below 0.000141 and
0.044 mm respectively. All 100 distributed checks passed their
reported bounds. The WAT stock agrees with HBP depth times density
within float32 and depth serialization precision. [Paired verification](paired.csv)
found a maximum daily SWE difference of 3.916 mm on 14 May 1985
at Palisades with embedded RST. Standard confirmed the error rankings.
First-maximum dates can move on almost level peaks, shifting mean peak
lag by around two days even with similar stocks.

## Offline reproduction

Use the [project analysis environment](../../../python.md), materialized
fixtures, Forest source at `ef58062a` (unchanged for this report) and
a local checkout of cligen-rs at `b63800b`. From the Forest repository
root the following commands regenerate results in place.

```sh
b=docs/work-packages/20261223_blackwood_snow
q="$b/air"
cl=/workdir/cligen-rs-observed-hourly
work=$(mktemp -d)
uv sync --locked --group analysis
sha256sum --quiet -c tests/fixtures/snow.sha256
sha256sum --quiet -c "$q/snapshot.sha256"
.venv/bin/python -B "$b/baseline.py"
cargo build --release --locked
(cd "$cl" && cargo build --locked -p cligen --bin cligen)
.venv/bin/python -B "$q/run.py" "$work" tests/fixtures/blackwood_air "$cl" > "$work/climate.txt"
diff -u "$q/climate.txt" "$work/climate.txt"
.venv/bin/python -B "$q/measure.py" "$work"
.venv/bin/python -B "$q/uncertainty.py"
.venv/bin/python -B "$q/render.py" "$work"
git diff --exit-code -- "$q"
```

The [frozen inputs](snapshot.sha256) contain original pixel CSV bytes
and little-endian hourly Celsius arrays. The donor file is a gzip copy
of wepppy `climates/cligen/2015_par_files/ca048758.par`. Replays verify
[pixel and donor hashes](gridmet.sha256) and [hourly series and generated
climate hashes](climate.txt). The independent offline repeat matched
all ten climate artifacts and the daily report data byte for byte.

For an optional source audit, [freeze.py](freeze.py) reads the University
of Idaho gridMET aggregate NetCDF subsets from Northwest Knowledge Network
and ERA5-Land via [Open-Meteo](https://open-meteo.com/). The latter is
a reanalysis. The script contains the exact requests. Use a separate
directory for this network check. Archive updates may change the hashes.

```sh
audit=$(mktemp -d)
uv run --locked --group analysis --with netcdf4==1.7.6 python -B "$q/freeze.py" "$audit/grid" "$audit/air" "$audit/frozen" > "$audit/pixels.txt"
diff -u "$q/pixels.txt" "$audit/pixels.txt"
```

With Chromium installed for Playwright, run
`uv run --no-project --with playwright python -B "$q/browser.py"`.
Append a [local Pages URL](../../20261223_pages_viewer/package.md)
to exercise both versions at desktop and mobile widths.
