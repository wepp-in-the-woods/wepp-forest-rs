# Cedar timing and the canopy contrast with Blackwood

26 December 2026 · Exploratory archive screen at `84f09bb1` · [Snowpack package](../package.md) · [N5 histories](../n5/methods.md) · [Shared melt criteria](../qualification.md#shared-melt-physics-and-blackwood-protection)

**The discharge delay starts before substantial snow storage.** Check autumn soil recharge, storm timing and runoff delivery first. The mapped vegetation contrast warrants investigation, but replacing the canopy fraction directly would change Blackwood most. Keep the frozen candidate and defer physics changes and fitting.

**Follow-up** — The [hourly audit and controlled soil replay](../rain/README.md)
supersede the daily rain proxy for storm interpretation and address the
first investigation below. See the [next decision](../rain/README.md#next-decision).

## Is the melt actually late?

The [Cedar timing table](cedar.csv) separates a late outlet response from a late loss of snow. We have local streamflow observations but no matched Cedar pack observations. For each complete validation water year (1996–2002), calculate the center of discharge volume as the daily flow-weighted mean day. Average simulated minus observed dates across years. Positive delays occurred in all seven years for both distributed runs.

| Mean delay in days | Legacy | H–P and hourly pack |
| --- | ---: | ---: |
| Distributed | 11.3 | 19.1 |
| Standard | 11.0 | 18.8 |

The combined candidate delays discharge another 7.8 days on average relative to legacy. The annual delay includes the autumn volume error. Restricting the calculation to January–July of those same seven years reduces the combined delay to 2.2 days. This window sensitivity cannot date snow disappearance or isolate a snow process.

For the eight complete autumns starting in 1995–2002, the distributed histories give these means. Storage changes are modeled hillslope depths. Gauge flows use the original catchment support without area scaling.

| Interval | Observed flow (m³/s) | Legacy flow | Combined flow | Legacy ΔSWE (mm) | Combined ΔSWE | Legacy Δsoil (mm) | Combined Δsoil |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| October–November | 2.13 | 1.16 | 1.13 | +0.5 | +32.1 | +458.8 | +438.0 |
| December | 3.58 | 3.59 | 2.94 | +12.9 | +107.5 | +114.4 | +108.0 |

Both runs receive about 861 mm in October–November. Legacy passes almost all of it on as liquid and still misses nearly half the gauge flow. The modeled soil profile refills by over 400 mm in both runs. No observation here establishes whether that storage change is correct. December adds a clearer snow signal, with about 95 mm more net accumulation in the combined run. The [N5 seasonal ledger](../n5/seasonal_water.csv) shows 925 mm of April–July liquid delivery versus 776 mm under legacy. Different seasonal sample lengths and intervening storage preclude equating these differences.

**Core check.** The [driver](../../../../src/continuous/driver.rs) enters winter whenever pack depth is positive. In the [hourly pack path](../../../../src/continuous/winter.rs), the column steps before the legacy daily mean temperature gate. It includes wind exchange and rain heat. The [column](../../../../src/continuous/snowpack.rs) drains liquid each hour. Across every OFE and day of the two distributed combined histories, the maximum absolute precipitation minus liquid minus ΔSWE residual was below 0.00025 mm. Omitted precipitation was zero. This screens out a large snow mass leak and the legacy melt gate as explanations. It cannot establish correct energy inputs, phase, storm clocks or soil storage. No core defect was confirmed by this screen.

## What separates the sites?

[Annual RAP results](rap.csv) · [Cover, forcing and balances](controls.csv) · [Source windows and hashes](sources.txt)

| Hillslope measure | Cedar | Blackwood |
| --- | ---: | ---: |
| RAP v3 tree, annual mean 1995–2003 | 80.7% | 45.2% |
| RAP v3 shrub | 0.8% | 7.3% |
| RAP v3 shrub + tree | 81.5% | 52.5% |
| RAP shrub + tree weighted by days opening with modeled snow | 81.5% | 51.5% |
| RAP 2002 shrub + tree where modeled snow remained at the start of 13 April | 90.1% | 52.2% |
| Forest reported plant cover, full archive | 89.9% | 86.8% |
| USFS NLCD 2021 tree canopy, zeros retained | 77.5% | 44.8% |
| USFS NLCD 2021 tree canopy, zeros excluded | 77.6% | 48.9% |

The [Rangeland Analysis Platform](https://rangelands.app/products) maps annual functional groups. Its [v3 notes](https://rangeland.ntsg.umt.edu/data/rap/rap-vegetation-cover/v3/README) warn about application to forests. Sum shrub and tree as an index of woody cover, leaving overlaps visible. Some cells exceed 100%. Shrubs can be buried. The sum cannot directly prescribe winter sky view or wind exposure. [USFS NLCD tree canopy](https://data.fs.usda.gov/geodata/rastergateway/treecanopycover/) provides a second mapping method for a later year. The 2021 coverage service declares zero as nodata, so bracket the result with both zero conventions. Both maps use satellite imagery and neither measures under-canopy exchange.

The [radiation calculation](../../../../src/continuous/snow_radiation.rs) uses plant cover to reduce shortwave and replace obstructed sky with longwave from a surface at air temperature. The wind term scales the exposed contribution by 1 − 0.8 × cover and adds a sheltered air term. Lower cover would increase exposed wind and sunlight while also changing longwave and sheltered exchange. The net sign requires accounting for the actual hour. A direct substitution of the mapped sum would open Blackwood much more than Cedar, material given the [existing Blackwood spring SWE deficit](../n5/README.md#what-the-snow-observations-distinguish).

In the common period 1 January 1995 through 29 September 2003, the rain-weighted daily wind on terrain opening the day with snow was **6.09 m/s at Cedar and 7.21 m/s at Blackwood**. Corresponding daily dew points were 1.59 and 0.64 °C, daily temperature midpoints 3.36 and 2.60 °C and horizontal solar inputs 5.83 and 7.21 MJ/m²/day. Rain on those days totaled 10,884 and 3,997 mm respectively as basin depths over the period. These are climate file values weighted by OFE area and daily received rain (precipitation less accepted snow). The day can include rain after melt-out. Wind magnitude alone does not distinguish Cedar. Exposure to warm, humid rain over an existing pack is a better hypothesis to test.

## Next decision

1. Trace the autumn deficit through entering soil moisture, summer ET, bedrock drainage, storm arrivals and outlet routing. Start with 25 November 1999, when the combined pack opened with only 3.7 mm basin SWE and closed bare. Check the much higher [earlier Cedar response](../../20261214_cedar_calibration/package.md) against the same inputs and frost state. Establish the first divergence before proposing a repair.
2. If the underlying inputs and implementation check out, isolate December storage and the spring release on identical hourly arrivals. Compare canopy exposure, humidity, wind and radiation jointly in both basins. Verify the climate wind source and height, snow interception, and where the archived plant cover came from. Require an observation that distinguishes phase, melt and soil delay before fitting.
3. Use one formulation with independently constrained inputs and protect Blackwood snow and flow. Do not select a process per basin using outlet fit. Hold model changes for review.

## Reproduce the screen

Use the [N5 scratch layout](../n5/methods.md), Forest `69ba651b`, unchanged full histories and original terrain. The new extraction reads D-both only for spatial summaries and both hydrology modes for Cedar timing. The Blackwood D-legacy numerical sensitivity does not enter. No production simulation or calibration is needed.

Set `archive` to the N5 directory containing `cedar` and `blackwood`. Run from the repository root with the [analysis environment](../../../python.md) and rasterio. The two mapping commands fetch only the required raster windows. Compare the [recorded hashes](sources.txt) to detect upstream changes.

```bash
set -eu
q=docs/work-packages/20261226_hourly_snowpack/melt
work=$(mktemp -d)
.venv/bin/python -B "$q/forest.py" "$archive" "$work"
uv run --no-sync --with rasterio python -B "$q/rap.py" "$work" \
  /wc1/runs/gr/graceful-ratification /wc1/runs/wa/warming-championship \
  {1995..2003} 2021 2022 > "$work/rap.log"
uv run --no-sync --with rasterio python -B "$q/tcc.py" "$work" > "$work/tcc.log"
cat "$work/rap.log" "$work/tcc.log" | diff -u "$q/sources.txt" -
.venv/bin/python -B "$q/screen.py" "$archive" "$work" "$work"
for f in rap controls cedar; do cmp "$work/$f.csv" "$q/$f.csv"; done
```

[Terrain extraction](rap.py) samples nearest raster pixels at positive OFE cell centers in UTM zone 10N. Cedar has 192,583 centers at 10 m and Blackwood 29,532 at 30 m. Repeated samples of a 30 m product represent area, not independent observations. Exclude channel cells. Use bands 5 and 6 of RAP v3 and the [2021 NLCD coverage](tcc.py) in EPSG 5070. Average RAP over terrain cells then years equally. The snow-weighted check averages annual values within each hillslope and OFE, then weights by modeled area times days with positive opening SWE. The two later map years are context only.

[Forest extraction](forest.py) uses the mean of available H.element Cancov reports per OFE then weights by model area. These are sparse plant reports, not continuous winter canopy measurements. Area-weighting each OFE's reported minimum and maximum instead gives 89.7–90.0% at Cedar and 86.3–86.8% at Blackwood. The [aggregation](screen.py) matches all 1,904 Cedar and 2,335 Blackwood OFEs to the terrain. Annual lag uses complete years only. The separate January–July sensitivity quoted above restricts cedar.csv to the same water years 1996–2002. Preserve the additional partial water year in the seasonal rows.
