# Blackwood Creek observation inventory

**December 23, 2026 · Availability check for operator review**

Existing records can constrain outlet timing and some aspects of snow
cover. I found no public in-basin time series of measured snow water
equivalent (SWE) or soil moisture for the January 2017 and April 2018
storms. This inventory distinguishes downloaded measurements, satellite
classifications and model estimates. It changes no calibration settings.

## Observations checked

- **Outlet.** USGS station 10336660 returned 288 quarter-hourly values
  each for discharge, stage and water temperature in each three-day
  window. The highest sampled discharges were 1,680 ft³/s at 20:15 PST
  on [January 8, 2017](https://waterservices.usgs.gov/nwis/iv/?format=json&sites=10336660&startDT=2017-01-07&endDT=2017-01-09&parameterCd=00060,00010,00095,00065&siteStatus=all)
  and 1,160 ft³/s at 09:45 PDT on [April 7, 2018](https://waterservices.usgs.gov/nwis/iv/?format=json&sites=10336660&startDT=2018-04-06&endDT=2018-04-08&parameterCd=00060,00010,00095,00065&siteStatus=all).
  Retain the respective USGS qualifiers `A,R` and `A`. These samples
  support timing checks. They cannot by themselves identify snow release.
- **Snow cover.** The [April 7 Sentinel-2 scene](https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/10/S/GJ/2018/4/S2B_10SGJ_20180407_0_L2A/SCL.tif)
  classified 9,456 of 32,249 watershed cells (29.3%) as snow or ice.
  Clouds and cirrus occupied another 14,785 cells (45.8%). These are
  shares of all cells. Cloud, shadow and canopy prevent a reliable
  basin-wide snow fraction from this scene. The classification also
  provides no snow depth or SWE.

## Published records and gaps in access

- **Airborne snow surveys.** [Tahoe report, Table AH-6](https://www.tahoesciencecouncil.org/_files/ugd/c115bf_7f1e53b9c5b54100b2a88ae23a05f78e.pdf#page=111)
  reports Blackwood SWE of 275 mm in April 2022 and 1,222 mm in May
  2023. Dividing the paired volumes (670 and 2,970 acre-feet, converted
  at 1,233.48 m³ per acre-foot) by mean SWE in metres implies about
  3.0 km² in both cases. The watershed raster covers 29.02 km². Verify
  units, dates and coverage from the original [ASO grids](https://ava.airbornesnowobservatories.com/)
  before using either estimate. Raw grid access remains unverified.
- **Blackwood 2.** The [station inventory](https://www.tahoesciencecouncil.org/_files/ugd/c115bf_261cfb7e92ee4be28e9fdc9d448bd1dd.pdf#page=66)
  lists two soil moisture sensors, a heated precipitation gauge and air
  temperature and humidity at 1,938 m. The reported coordinates
  (39.111167° N, 120.186889° W) fall inside TOPAZ subcatchment 434.
  [Appendix H](https://www.tahoesciencecouncil.org/_files/ugd/c115bf_7f1e53b9c5b54100b2a88ae23a05f78e.pdf#page=107)
  confirms a riparian installation. No public sensor archive or storm
  overlap was verified. The gauge measures precipitation, not pack SWE.
- **Snow stations.** The [NRCS catalog](https://wcc.sc.egov.usda.gov/awdbRestApi/services/v1/stations?returnStationElements=false&activeOnly=false)
  returned no SNOTEL or snow-course station in the raster bounding box
  (120.273–120.143° W, 39.039–39.135° N). Keep Ward Creek as a regional
  comparison.
- **Stream archive.** [Dryad](https://datadryad.org/dataset/doi%3A10.25338/B8QG63)
  lists `Blackwood_Hourly_StreamData_2009_2017.txt`. The public file
  request returned HTTP 403. Check the reference file for gap filling
  and modeled fields before using the hourly series.

## Gridded snow estimates

[NOAA SNODAS](https://nsidc.org/data/g02158/versions/1) assimilates
observations into a model. Use these snapshots as secondary estimates
of storage. They do not measure drainage or independently validate SWE.

| Archive date at 06:00 UTC | Mask mean SWE (mm) | Range (mm) |
|---|---:|---:|
| [January 8, 2017](https://noaadata.apps.nsidc.org/NOAA/G02158/masked/2017/01_Jan/SNODAS_20170108.tar) | 379.5 | 107–567 |
| [April 7, 2018](https://noaadata.apps.nsidc.org/NOAA/G02158/masked/2018/04_Apr/SNODAS_20180407.tar) | 409.1 | 9–819 |

Both snapshots fall on the preceding evening in local time. For longer
comparisons, the [UCLA daily snow reanalysis](https://nsidc.org/data/wus_ucla_sr/versions/1)
catalog returned 74 overlapping files for water years 1985–2021. Only
catalog coverage was checked.

## Reproducing the spatial checks

Use cells equal to 1 in the local 30 m raster
`/wc1/runs/gr/graceful-ratification/dem/wbt/bound.tif`. The raster area
is distinct from the 26.58 km² of modeled hills used for runoff depths.
Sample `subwta.tif` in the same directory for the station identifier.

1. Reproject the 20 m Sentinel-2 scene classification to the mask grid
   with nearest-neighbor sampling. Count [class 11 and classes 8–10](https://custom-scripts.sentinel-hub.com/custom-scripts/sentinel-2/scene-classification/)
   separately for snow or ice and clouds or cirrus.
2. Read each SNODAS `1034` data member as signed big-endian 16-bit mm
   using its text header for grid bounds and spacing. Transform the mask
   cell centers to WGS84 and sample the containing SNODAS pixels. All 64
   distinct source pixels had valid data. Average over the 32,249 mask
   cells so each source pixel contributes according to its overlap.

**Next priority** is to verify the ASO survey files and Blackwood 2
record dates, sensor depths and quality flags before proposing new
measurements. The riparian station alone cannot establish the response
of upland soils.
