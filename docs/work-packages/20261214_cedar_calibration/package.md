# Cedar Creek discharge calibration and Forest comparison

Rust calibration and shared-input routing validation complete. Independent native validation originally stopped on P296. The [P296 follow-up](../20261214_cedar_p296/package.md) completed both frost-off runs on all 864 hillslopes and both frost-on runs on P296. The calibrated parameters apply to the archived Cedar Creek network only. Model defaults are unchanged.

The [follow-up calibration with hillslope frost](frost/README.md) selected the same parameters. Validation KGE changed from 0.81263 to 0.81299 and simulated sediment export increased 2.45%. This page retains the original frost-off results.

**Held-out daily KGE increased from 0.720 to 0.813.** The calibrated hydrograph captures more of the observed day-to-day variation. It underestimates total validation volume by 2.4% and misses the largest flood. The corresponding increase in simulated sediment export is large enough to warrant a separate sediment evaluation.

| Sample | Days | Daily KGE | Daily NSE | Bias in volume | Daily RMSE, m³/s | Monthly KGE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Fit, default | 4,748 | 0.558 | 0.459 | −8.37% | 1.598 | 0.715 |
| Fit, calibrated | 4,748 | 0.684 | 0.515 | −8.93% | 1.513 | 0.816 |
| Validation, default | 3,194 | 0.720 | 0.619 | −1.22% | 1.552 | 0.847 |
| Validation, calibrated | 3,194 | 0.813 | 0.638 | −2.40% | 1.514 | 0.883 |

[Scores](fit.csv) include complete calendar months and years and a check excluding estimated discharge. Validation KGE excluding estimates was 0.808 compared with 0.730 by default. The eight complete validation years give annual NSE of 0.928 versus 0.854, but annual KGE slips to 0.819 from 0.830. Interpret annual results cautiously with so few years.

![Monthly discharge and flow duration for each period. The calibrated series follows observed high flows more closely and overstates low flows. November discharge remains low.](flow.png)

## Hydrographs

[Download all four figures as a PDF](hydrographs/cedar-creek-hydrographs.pdf). The plots compare USGS daily mean discharge with the default and calibrated Rust runs. The simulated series use the Rust router.

* [Monthly flows](hydrographs/monthly.png) show both study periods. Calibration reduced the absolute error in 67 of 104 complete validation months.
* [Water year 2000](hydrographs/water_year.png) pairs daily precipitation and discharge for the year containing the largest observed flood.
* [Flood hydrographs](hydrographs/floods.png) show the highest observed and calibrated daily mean in each period. The dotted vertical lines mark the dates used for the three reported values.
* [Nine validation summers](hydrographs/summers.png) compare 1 July through 29 September on a common logarithmic scale. The calibrated median exceeds the observed median in all nine windows.

Run `python hydrographs.py` in this directory to regenerate the figures from [daily.csv](daily.csv) without replaying WEPP. The [plotting script](hydrographs.py) also accepts `--csv` and `--output` for new runs.

## Design

* The WEPPcloud run is `warming-championship` on **Cedar Creek, Oregon**. The [USGS station 14139700](https://waterdata.usgs.gov/monitoring-location/USGS-14139700/) and [Oregon DEQ station table](https://www.oregon.gov/deq/wq/Documents/tmdlRepLCsandyQAPP.pdf#page=135) identify the gauge. The modeled outlet at 45.4585905, −122.0317200 is about 47 m from the gauge. WEPPcloud reports 19.328028 km² versus 7.93 mi² (20.538606 km²) at the gauge, about 5.9% smaller. Raw discharge comparisons use each actual volume without area scaling. Depth comparisons use the respective areas.
* The [USGS download](gauge.py) selects approved daily means for parameter 00060 and statistic 00003. There are 8,673 consecutive days from 1980-01-01 through 2003-09-29, including 304 estimated values. Conversion uses 0.3048³ m³ per ft³. Use 1980–81 for warm-up, 1982–94 to select parameters and 1995-01-01 through the last observation for validation. All runs start in 1980 and end in December 2003. The final 93 days have no observed flow.
* The [preselected objective](score.py) is daily Kling–Gupta efficiency (2009), one minus the Euclidean distance of Pearson correlation, standard deviation ratio and mean ratio from (1, 1, 1). The signed bias is 100 times the simulated to observed volume ratio minus 100. Positive means high. Daily mean discharge is routed outlet volume divided by 86,400 seconds. Daily peaks in [annual.csv](annual.csv) are maxima of those means. The 2003 row is partial.
* The [WEPPpy calibration guide](https://github.com/rogerlew/wepppy/blob/32d8efa320e54a017a879e7b6a1c09d670e8b478/wepppy/weppcloud/routes/usersum/weppcloud/weppcloud-calibration-guidance.md) informed the order of the sensitivity tests. This is a streamflow fit on the supplied forest cover. No burn scenario, sediment target or phosphorus target was introduced.

## What changed

The [eight Rust trials](training.csv) vary one parameter family at a time. Final selection uses the highest calibration KGE. Forest was excluded from fitting. Concurrent simulations used private copies. No holdout score entered parameter selection.

| Trial | Basal crop coefficient | Bedrock conductivity multiplier | Baseflow coefficient per day | Fit KGE |
| --- | ---: | ---: | ---: | ---: |
| control | 1.2 | 1 | 0.04 | 0.5583 |
| et1.1 | 1.1 | 1 | 0.04 | 0.5654 |
| et1.0 | 1.0 | 1 | 0.04 | 0.5721 |
| rock0.5 | 1.1 | 0.5 | 0.04 | 0.6198 |
| rock0.25 | 1.1 | 0.25 | 0.04 | 0.6826 |
| base0.02 | 1.1 | 0.25 | 0.02 | 0.6818 |
| base0.08 | 1.1 | 0.25 | 0.08 | 0.6835 |
| **base0.12** | **1.1** | **0.25** | **0.12** | **0.6839** |

1. **Yield.** GridMET forcing and the −2 °C snow threshold were held fixed. During fitting, mean annual precipitation was 3,571 mm. Observed discharge depth was 2,704 mm versus 2,633 mm by default. Setting all five `pmetpara.txt` basal coefficients to 1.1 gave 2,691 mm. The 1.0 trial gave 2,752 mm. The 1.1 branch was carried forward to keep the yield close without compensating for the basin area difference. The final fit yields 2,617 mm. Its P − Q residual is 954 mm/yr versus 867 mm/yr at the gauge. This residual also includes storage changes and forcing or boundary errors. [Precipitation](climate.py) weights individual weather files by their slope areas, including channels. Rounded slope geometry sums to 19.326809 km².
2. **High flows.** Scaling the third field of each hillslope `1 10000.0` soil footer preserved the spatial pattern of bedrock conductivity. The 0.25× trial delivered most of the skill gain. The 95th percentile during fitting rose from 3.45 to 4.26 m³/s versus 5.52 observed. On 1999-11-25, the largest validation day, the gauge recorded 42.76 m³/s. The default produced 28.18 and the calibrated run 28.95. The calibrated maximum occurred on 2003-03-07 instead.
3. **Recession.** Only the second line of `gwcoeff.txt` changed in the last step. The 0.12/day endpoint gains just 0.00043 KGE over 0.08/day. This sweep cannot establish a unique recession coefficient. Validation fifth-percentile flow rises to 0.335 m³/s versus 0.232 observed and 0.209 by default. Median log decline on falling days with two consecutive precipitation-free days is 0.014/day versus 0.074 observed and 0.020 by default. This is a whole-stream diagnostic, sensitive to snowmelt and lateral flow. [Diagnostics](diagnostics.csv) show the tradeoff.

[Full-period impacts](impact.csv) include warm-up and the ungauged tail. Discharge volume falls 1.02% and sediment export rises from 499.85 to 834.27 tonnes (+66.9%). No sediment observations were fitted. Check the bedrock map, November precipitation and rain–snow partitioning against local evidence before using this configuration for management comparisons. Keep the original inputs available.

## Parity

See [Rust patches and remaining discrepancies](patches.md) for the failed cases, threshold checks, independent eight-hillslope replay and limitations. The native and Rust models were evaluated separately at the hillslope boundary and on identical routing inputs. A native P296 stop in both parameter sets blocks independent end-to-end outlet parity.

### Independent hillslope outputs

Each side has 863 comparable hills, or 7,565,058 hill-days keyed by hillslope, receiving element, calendar year and Julian day. P296 is excluded from both sides of this check. The daily HBP volumes use scaled integers in 10⁻⁹ m³ increments. Upstream single precision limits the meaningful digits. Sediment mass is the sum of five concentrations times event volume.

| Full-record quantity | Default Forest | Default Rust | Calibrated Forest | Calibrated Rust |
| --- | ---: | ---: | ---: | ---: |
| Surface flow, million m³ | 193.3825 | 193.3761 | 351.4420 | 351.4200 |
| Lateral flow, million m³ | 398.5238 | 398.5238 | 663.5073 | 663.5073 |
| Baseflow, million m³ | 667.9096 | 667.9096 | 231.9900 | 231.9900 |
| Sediment, kg | 56,010.794 | 56,010.799 | 133,343.149 | 133,343.558 |

Lower bedrock conductivity shifts simulated discharge from groundwater to lateral and surface flow. The [default](boundary.csv) and [calibrated](calibrated_boundary.csv) comparisons include the largest differences and their dates. Rust surface totals were 0.0033% and 0.0063% below Forest, respectively. [Default](control_mismatches.csv) and [calibrated](calibrated_mismatches.csv) event presence differed on 1,353 and 4,063 hill-days. All 4,062 native-only calibrated events had zero storm duration and hourly return components. The one Rust-only event had the same source type. The largest calibrated gap occurred on P835, 1991 day 53. Forest passed 52.69741 m³ and Rust passed zero. Aggregate agreement does not imply identical events.

### Watershed routing on identical inputs

Both routers read all 864 Rust passes for each parameter set. The outlet is element 1235, channel 371. Daily volume comes from the sixth column of native CHANWB (0.01 m³) and the Rust water event table. The native event table prints peak discharge to 0.00001 m³/s and sediment to 0.01 kg. The [daily volume comparison](parity.csv) calls native A and Rust B. [Peak and sediment differences](routed_events.csv) use the same sign.

Both routers completed all 8,766 days in both configurations. Rust delivered 471.16 m³ more water than Forest by default (+0.0000372%) and 514.55 m³ more under calibration (+0.0000411%). The largest daily differences occurred on 1993-03-14, at +11.31 m³ and +13.55 m³ respectively. Calibrated daily mean discharge was 12.268799 m³/s in Forest and 12.268956 m³/s in Rust on that date. The calibrated sum of absolute daily differences was 0.000222% of native discharge volume.

Calibrated sediment totals were 834,267.95 kg in the native printed event file and 834,269.43 kg in Rust. The largest daily gap was −0.371 kg on 1990-04-27. The largest calibrated difference in instantaneous daily peak was +0.0003703 m³/s on 1993-05-02. These comparisons establish close numerical agreement when both routers receive the same event timing and loads. They cannot establish the accuracy of sediment yield or replace the missing independent Forest outlet.

## Reproduction

Use Rust `3d6fc571a024d008d4c6ffd5ca7ea24ff9987dc0`, Forest `076cfc22597e92e5ba6fd8151b5cc6797dfd05ba` and the Forest build script's published WEPP-WQ pin `f2a99bf7906db066763f27a8f0bbb65ce84750c3`. The paired build supplies HBP support. No WQ reaction configuration is active. Forest sources and the archived snapshot are read-only.

The snapshot contains 864 hillslopes with 1,904 OFEs and 371 channels, no impoundments, outlet element 1235, MC4 routing and 600 s steps. V7778 hillslope soils retain KSFlag 0, initial saturation 0.75, measured horizon conductivities and their 1 or 10 anisotropy ratios. The channel soil has flag 1. The `wepp_ui.txt` marker selects hourly balance. Snow, surface conductivity, anisotropy, management, climate, routing and deep seepage settings stay fixed. The [stager](run.py) changes the output paths and watershed prompts to use Forest HBP 2.1 on both sides.

From the Rust repository root, use a new scratch directory, a Python environment with NumPy, pandas and Matplotlib, and sibling Forest and WEPP-WQ clones. Expect roughly 40 GB for the complete replay. Append `--rust-only` to skip native validation.

```sh
pkg=docs/work-packages/20261214_cedar_calibration
src=/workdir/warming-rrinit-20261006/snapshot
work=/home/workdir/cedar-replay-new
PYTHON=/workdir/wepppy/.venv/bin/python bash "$pkg/replay.sh" "$src" "$work"
```

The SHA-256 of the input checksum listing printed by [replay.sh](replay.sh) was `b1cab3f55f270bbe6aaac4da0ad9a06f6887c129262fee027a3b6e00317096b2`. The downloaded gauge CSV was `05ce01d1b6989f6b6ea267bdef3d484bf81239ecf7b37beab631f1ace5d4932b`. [Daily results](daily.csv) include observed and simulated m³/s, estimated flags, precipitation in mm and simulated sediment in kg. The workspace suite passed 412 tests with three ignored. The rebuilt release completed the nine failed decks and reproduced the control HBP bytes on P2, P830, P514, P296 and P321.
