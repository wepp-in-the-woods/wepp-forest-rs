# S8 · Blackwood Creek observations and watershed comparisons

[Interactive outlet comparison](blackwood.html) · [Fortran 260430 and S7 results](paired.md)

The paired 1980–2025 runs completed with both sets of channel widths.
The [native peak warning](paired.md#fortran-outlet-peak-warning) affects
18 distinct dates. Preserve the raw series and resolve the inconsistent
Fortran peaks before using them for flood evaluation.

[Calibration results](calibration/README.md) · [Daily comparison](calibration/streamflow.html) · [Flood hydrographs](calibration/floods.html) · [Channel timing and hillslope friction](calibration/travel.html) · [Surface resistance](calibration/resistance.html) · [Storm timing](calibration/storm.html)

The gauge study uses the 601-hillslope project. Its [design](calibration/design.md)
covers the station, drainage area, full-record scoring and executable
revisions. The [event trace](calibration/january.md) documents a separate
water balance defect in historical Fortran H386. The [S7 watershed replay](../20261222_s7_wave1/blackwood11.md)
uses this same 601-hillslope project, graceful-ratification. Use its
corrected channel widths for any gauge evaluation of that project. Keep
its geometry separate from the two inventories below and from the
[earlier 19-OFE build](../20261222_s7_wave1/blackwood.md).

## Observations

[Blackwood Creek near Tahoe City, CA, USGS 10336660](https://waterdata.usgs.gov/monitoring-location/USGS-10336660/)
has the following coverage within the newer deck. The daily series are continuous and approved.
Keep estimated values flagged for a separate sensitivity check.

| Record | First | Last | Count |
|---|---|---|---:|
| [Daily mean discharge](daily.csv), 00060 in m³/s | 1980-01-01 | 2025-12-31 | 16,802 days, 2,021 flagged estimated |
| [Daily suspended load](daily.csv), 80155 in kg/day | 1980-01-01 | 1992-09-29 | 4,656 days |
| [Annual instantaneous flood peaks](peaks.csv), 00060 in m³/s | WY 1981 | WY 2025 | 45 complete water years |

A blank sediment field means no daily load. Keep zero values. The
[USGS station history](https://pubs.usgs.gov/wdr/1999/ca-99-3/ca99-3.pdf#page=103)
describes the change in sampling in October 1992. These suspended loads exclude bedload.
The [time series inventory](https://api.waterdata.usgs.gov/ogcapi/v1/collections/time-series-metadata/items?monitoring_location_id=USGS-10336660&limit=500&f=json)
lists instantaneous discharge from 1987-10-02. The [flood study](calibration/floods.md) records intervals and gaps for 108 selected windows.

From the repository root, reproduce the [USGS extraction](observations.py) with a fresh cache.

```bash
.venv/bin/python -B docs/work-packages/20261222_s8_blackwood/observations.py "$(mktemp -d)"
```

The daily requests use statistic 00003. Convert ft³/s by 0.3048³ and short tons/day by 907.18474.
The overlapping 4,749 daily means, 4,656 daily loads and ten annual peaks reproduce the
[earlier archive](../20261214_blackwood_hydrology/observed.csv) to 12 significant digits.

## Climate

Both projects stored ObservedPRISM (9) with Multiple (1). The
[WEPPpy build path](https://github.com/rogerlew/wepppy/blob/b6a9610099c7f26a79a0fcb197a8a9467f6d5b2e/wepppy/nodb/core/climate_mode_build_services.py)
uses the watershed Daymet sequence with monthly PRISM precipitation and temperature adjustments per hillslope.
MultipleInterpolated (2) takes a separate Daymet build path. Both use the Tahoe CLIGEN station ca048758.

- **straightforward-periodical** has 625 single-OFE hillslopes, 325 reaches and 1980–2025 forcing without an added precipitation multiplier. The [R3 acceptance](../20261217_default_r3/package.md#blackwood-acceptance) only used 1980–86. I compared the 625 prepared climate file hashes as a multiset with the project climate directory and checked the watershed file separately. All matched. Each of the 626 files contains all 16,802 dates. The prepared files are under `../wepp-forest-rs-remobilization-r3-candidate/target/outcrop/current/runs`.
- **throbbing-sylvan** has 586 hillslopes, 306 reaches and 1980–2023 forcing. The [earlier calibration comparison](../20261216_blackwood_cedar_110/replay.md#matched-inputs-and-observations) used a +15% precipitation adjustment in its reference case and stopped in 1992. Do not transfer this multiplier to the newer deck.

In the newer project's CLIGEN log the precipitation random-deviate quality check failed in July 1986 and 1987 and August 2002–04. The build continued. All watershed daily precipitation amounts in `wepp.cli` match `ws.prn` within 0.05 mm after converting hundredths of an inch. Within-storm timing is generated.

## Earlier proposal for the 625-hillslope project

This separate proposal remains unrun. Use the 625-hillslope geometry with corrected widths and Armored Bare on 381 and 591. Keep climate, management, soil, routing and channel parameters fixed across builds. Regenerate each set of passes from January 1980. Allow 1980–81 for warm-up. Score daily discharge through 2025 and annual peaks for WY 1983–2025. For sediment preserve the [36 observed event windows](../20261214_blackwood_negative_sediment/windows.csv) and the historical split of 19 in 1982–85 and 17 from 1986 through September 29, 1992. Both periods have been examined previously.

## Next actions on the 601-hillslope project

Check the duration and spatial timing of liquid input and the large
lateral-flow differences before further calibration. Use the [MC4 controls](calibration/mc4/README.md)
to assess an efficient channel revision. Preserve the existing erosion
laws, keep sediment assessment independent of discharge selection, and
treat the historical native water and peak defects separately.
