# Blackwood snow storage from aircraft and storm grids

December 23, 2026 · [Operator review](../package.md#operator-review) · [Airborne & gridded snow in the S13 report](../blackwood.html) · [Observation inventory](../observations.md)

## Findings

**Most of the April 2022 storage gap was already present in March.**
Across the same hillslope cells, distributed Rust (D) was 219.88 mm below
the Airborne Snow Observatories (ASO) estimate on March 11. By April 9
D had lost another 218.77 mm while the ASO estimate declined 165.77 mm.
The gap grew to 272.87 mm. The standard Rust (S) switch changed the April
mean by less than 0.001 mm. Historical Fortran (F) fell 276.38 mm short.
This result spans all three elevation bands. The deficit persists on
May 14 after another 310.73 mm of modeled precipitation since April 9.

| 2022 flight | ASO SWE, mm | D SWE range, mm | ASO depth, m | D depth range, m |
|---|---:|---:|---:|---:|
| March 10–11 | 456.91 | 237.03–242.57 | 1.192 | 0.693–0.716 |
| April 8–9 | 291.14 | 18.27–30.04 | 0.596 | 0.052–0.086 |
| May 14 | 296.30 | 103.45–119.71 | 0.583 | 0.327–0.413 |

Ranges cover each model close from the evening before the survey through
the final flight day. Flight timing by pixel is unknown. These are timing
checks, not confidence limits. The [comparison rows](comparison.csv)
include all three controls, area with positive SWE and four individual
hills. A positive pixel need not be fully snow covered. On April 9, D
had positive SWE on 19.23% of these cells against 93.76% for ASO.
Use small hills cautiously. Eleven cells on H149 can sample the same
50 m pixel more than once.

**Depth provides a separate check on the density assumption.** The
[USBR Truckee release](https://data.usbr.gov/catalog/6401/item/72713)
includes the survey reports. The April report, Table 2, cites ±0.08 m
long-term depth uncertainty. Its sub-centimetre bare-ground registration
check does not quantify error beneath trees or on snow. On April 9 the
mean depth gap was 0.544 m. ASO converted lidar depth to SWE with modeled
density constrained by regional observations. The April team scaled
density to 84% of the original estimate where depth was below 0.6 m
(report p. 10). This dependence limits independent comparison with pillows.
Use the delivered grids as supplied. No basin-wide error distribution
is available here.

## Spatial support

- [Terrain hashes](terrain.sha256) identify the 30 m UTM zone 10N
  (EPSG 32610) grid and the TOPAZ to WEPP tables. In `bound.tif`, 32,249
  cells equal 1 (29.0241 km²). Pair `subwta.tif` hills with the one-based
  OFE in `mofe.tif`. Removing 2,717 channel cells leaves 29,532 cells
  spanning all 601 hills and 2,335 OFEs. The [mapping check](compare.py)
  also locates the published Blackwood 2 coordinates on channel 875.
- Sample the containing source pixel at each cell center. Include zero
  and omit nodata. Convert ASO SWE from metres to mm and retain depth in
  metres. March and April name the units on the bands. May omits band
  labels, so we use the corresponding Truckee report units. Use the same
  29,393 cells (26.4537 km²) with both variables on all three flights.
  Compare equal-area means with the corresponding OFE stocks. Bands use
  DEM elevation below 2,100 m, 2,100 to below 2,300 m and at least 2,300 m.
  Spatial correlation, registration, canopy and the uniform stock within
  each OFE limit interpretation. Cell counts are not independent samples.
- [Coverage](coverage.csv) also gives the all-terrain mean and volume on
  valid SWE cells, including channels. In April, 32,129 valid cells give
  282.45 mm and 8.17 million m³, compared with 291.14 mm on the shared
  hillslope cells. See the [published volume discrepancy](../observations.md#published-records-and-gaps-in-access).
  No missing area was filled and no published volume was rescaled.

## Physical accounting

[Water budgets](balance.csv) use S12 area weights on the original
26,579,114.31 m² for all fluxes and stocks in mm. This explains why the
March closing SWE here is 237.88 mm for D. Use the identical denominator
for [daily USGS and simulated outlet volumes](../../20261223_blackwood_diagnosis/calibrated/daily.csv).
The modeled area is 8.12% smaller than the gauge catchment. These budgets
cannot directly turn an ASO depth difference into streamflow error.

| D interval | Precipitation | Rain + melt | ΔSWE | Δsoil | ET | Lateral | Outlet | Gauge |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Oct 1, 2021 – Mar 11, 2022 | 1,228.33 | 990.44 | +237.88 | +244.09 | 178.67 | 481.80 | 568.34 | 259.12 |
| Mar 12 – Apr 9 | 36.08 | 255.43 | −219.35 | +29.75 | 68.88 | 138.79 | 155.71 | 152.46 |
| Apr 10 – May 14 | 310.73 | 224.53 | +86.19 | −0.66 | 81.77 | 129.84 | 144.67 | 221.31 |
| Apr 1 – Jul 31 | 372.79 | 457.31 | −84.52 | −217.49 | 334.25 | 298.21 | 341.93 | 622.79 |

The last row overlaps the flight intervals. Never sum all four.
Subtract rain plus melt and ΔSWE from precipitation for the snow
residual. Subtract Δsoil, ET, deep loss, surface and lateral export
from rain plus melt for the unassigned amount. It includes unresolved
stores and reporting differences. Add base flow once to terminal surface
and lateral export, then add net routing and channel exchange for outlet
flow. See the [outlet definitions](../outlet/README.md) and
[Fortran accounting limits](../forest/README.md#physical-checks).
The largest absolute snow residual in these windows is under 0.0001 mm
for Rust and 0.992 mm for F. Retain the signed amounts. The near match
in March 12–April 9 discharge coexists with a widening storage gap.

## Independent storm timing checks

Read the [NOAA SNODAS](https://nsidc.org/data/g02158/versions/1)
masked 1034 SWE members using the header geometry and signed big-endian
16-bit mm. Sample WGS84 coordinates at all 29,532 hillslope cells.
The 06:00 UTC grid represents 22:00 on the previous fixed UTC−8 day.
Pair it with that day's close two hours later. The alternative close is
22 hours earlier. Use neither alignment to infer subdaily drainage.

| Fixed-clock interval | SNODAS change, mm | D change at later closes, mm | D change at earlier closes, mm |
|---|---:|---:|---:|
| January 8, 2017 | +52.79 | +192.11 | +58.31 |
| April 6–8, 2018 | −58.40 | −8.53 | +9.29 |

January is especially sensitive to which close is used. The April D
pack also began about 227 mm above SNODAS at the later close.
These assimilated estimates constrain timing weakly. They do not
support increasing retention across all storms. [USGS samples](peaks.csv)
preserve both January peaks and local offsets. Integrate 288 quarter-hour
intervals using 289 endpoints and the trapezoidal rule on fixed UTC−8
days. Convert ft³/s to m³/s with 0.3048³. Keep those three-day means
separate from the daily gauge record used for seasonal scoring.

**Recommended next test for operator review.** Distinguish accumulation
and release before March 10 with independent precipitation phase, early
snow depth, SWE and pack outflow. Retain the warm 2017 storm and 2018
soil storage controls. Repeat the spatial comparison in a wet year when
May 2023 grids and survey dates are available. No S14 work was started.

## Reproduction

From the repository root use the [project Python setup](../../../python.md)
and [opening checks](../package.md#opening-evidence). Restore the
[six ASO files](../../../../tests/fixtures/snow.md#airborne-snow-grids)
from Git LFS if the working tree contains pointers. Reuse the full
[S12 archives](../../20261223_blackwood_diagnosis/calibrated/methods.md)
with positive precipitation ×1.20 and all calibration choices frozen.
D and S are Rust `fd748085`, F is `wepp_260430` at `dac3c950`.
All use the archived 1980–2025 histories.

```sh
s=docs/work-packages/20261223_blackwood_snow
work=$(mktemp -d)
bash "$s/spatial/verify.sh" /wc1/runs/gr/graceful-ratification \
  /home/workdir/blackwood-three-TOsLHmyQ "$work"
```

[verify.sh](verify.sh) checks the terrain and [ASO hashes](aso.sha256),
reuses or downloads [ten NOAA archives](snodas.sha256) and two USGS
responses in scratch, then compares all four CSVs byte for byte.
Future USGS revisions may change the peaks or qualifiers.
[stocks.py](stocks.py) matches OFE, year and Julian day and reproduces
area-weighted WAT SWE on 20 dates for all three models. [depth.py](depth.py)
checks Rust HBP hashes and verifies depth × density against WAT on
46,700 OFE-days per mode using the [publication precision bound](../balance/extract.py).
F lacks physical depth. [compare.py](compare.py) builds the four tables.
The manual replay matched all four. The [report generator](../render.py)
embeds these saved CSVs in the [single S13 report](../snow/methods.md#interactive-report).
