# Cedar Creek calibration with hillslope frost

The same [eight Rust trials](training.csv) selected **base0.12** again. Hillslope frost increased validation KGE by **0.00036**, too little to change the streamflow assessment. Simulated sediment export was more sensitive. It rose **2.45%** at the calibrated settings, with one storm accounting for 41% of the net increase.

| Hillslope frost | Parameters | Training KGE | Validation KGE | Validation NSE | Volume bias | RMSE, m³/s |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Off | Default | 0.55831 | 0.72027 | 0.61930 | −1.223% | 1.5522 |
| On | Default | 0.55794 | 0.71871 | 0.61947 | −1.229% | 1.5519 |
| Off | Calibrated | 0.68394 | 0.81263 | 0.63771 | −2.402% | 1.5142 |
| On | Calibrated | 0.68410 | 0.81299 | 0.63825 | −2.406% | 1.5131 |

The [original calibration](../package.md) supplies the frost-off comparison. The [new scores](fit.csv) use identical daily discharge observations at [USGS 14139700](https://waterdata.usgs.gov/monitoring-location/USGS-14139700/), with no area correction. All eight trials replayed January 1980 through December 2003. The first two years warmed up the model. Daily KGE for 1982–94 alone ranked the trials. Validation covers 3,194 days from January 1995 through 29 September 2003. Excluding estimated means gives a calibrated validation KGE of 0.80842.

Use 1.1 for all five basal crop coefficients, 0.25 times the original hillslope bedrock conductivities and 0.12/day for the baseflow coefficient. These are the best settings in this limited sweep. The baseflow coefficient is weakly constrained. Moving from 0.08 to 0.12/day gained only 0.00043 in training KGE. The live WEPPcloud run and model defaults are unchanged.

## Winter response

![Calibrated hydrographs with the frost switch off and on, daily differences, soil ice and snow water equivalent during the December 1998 freeze.](winter.png)

* Across 1,904 hillslope OFEs, all 864 hillslopes recorded frozen soil water at least once. Ice was present somewhere on 2,006 days and covered more than half the modeled hillslope area on 174 days. Mean frozen soil water reached 21.08 mm on 23 December 1998, with 99.1% of the hillslope area reporting ice. No hillslope reported soil ice in the previous calibration. Both runs had snow on 2,980 days. Their daily area-weighted snow water equivalents differed by less than 0.000004 mm.
* The largest change in calibrated daily mean discharge occurred on 27 December 1998. Frost lowered flow by 0.328 m³/s and raised it by 0.227 m³/s the next day. The simulated flood still peaked a day early. The largest observed validation flow, 42.76 m³/s on 25 November 1999, remains underestimated at 28.96 m³/s.
* Over 781 December–February validation days, [winter KGE](seasonal.csv) rose from 0.77644 to 0.77723. The calibrated model overpredicts winter volume by 7.62% and underpredicts March–November volume by 9.61%. Those errors partially cancel in the aggregate.

[Hydrograph PDF](hydrographs/cedar-creek-hydrographs.pdf) · [Monthly flows](hydrographs/monthly.png) · [Water year 2000](hydrographs/water_year.png) · [Floods](hydrographs/floods.png) · [Summers](hydrographs/summers.png) · [Seasonal means and flow duration](flow.png)

## Water and sediment at outlet 1235

The [paired comparison](switch.csv) holds the parameters fixed and changes the hillslope switch. Totals include all 8,766 days, including warm-up and the 93 days after the gauge record ends.

| Parameters | Water off, million m³ | Water on, million m³ | Change | Sediment off, t | Sediment on, t | Change |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Default | 1,265.700 | 1,265.647 | −0.0042% | 499.85 | 498.56 | −0.26% |
| Calibrated | 1,252.789 | 1,252.724 | −0.0052% | 834.27 | 854.72 | +2.45% |

With calibrated parameters, the sum of absolute daily volume changes was 0.196% of the original volume. On 27 April 1990 (day 117), a 175.52 mm precipitation day, daily outlet sediment increased from 26.691 to 35.013 t. The increase was already present at the inlet to the final channel (26.679 to 35.006 t). Daily discharge volume changed by only −349 m³ out of 2.708 million m³, while instantaneous peak flow dropped from 61.14 to 53.07 m³/s. The hillslopes had zero reported snow or soil ice at day’s end.

The V7778 soil switch also changes the calculation of surface conductivity on unfrozen days. Earlier state can affect later events. These results measure the complete switch with the current Rust code. They cannot isolate individual frost patches or attribute the April sediment change to ice. [Changing the calibration parameters with frost enabled](impact.csv) increased modeled sediment export by 71.4%. No sediment observations entered this fit. **Next check** the upstream sediment sources and storm timing on day 117 before applying these parameters to erosion forecasts.

## Reproduction and checks

The Rust executable was built with `cargo build --release --locked` at `692970c01b6adb17f9c9bc240dbf7459cc14a847`. Its model sources match the earlier calibration at `3d6fc571a024d008d4c6ffd5ca7ea24ff9987dc0`. This study used Rust for hillslopes and routing. The earlier native Forest parity results cover only the original configuration.

[enable.py](enable.py) changes KSFlag from 0 to 1 on the 864 V7778 hillslope soils in a separate copy. The 371 channel soils already used flag 1. The explicit `frost.txt` contains the WEPPpy defaults, identical to the Rust defaults when the file is absent. See [frost initialization and daily conductivity](../../../../src/continuous/mod.rs) and [conductivity adjustments](../../../../src/continuous/frost.rs). The −2 °C snow threshold, 100 and 250 kg/m³ snow densities, hourly water balance, anisotropy, forcing, management, groundwater seepage and routing match the original design.

[states.py](states.py) regenerated the daily water tables for both calibrated configurations. All 1,728 binary passes matched their routing inputs byte for byte. The script checks calendar year and Julian day for each OFE. [Frost on](on.csv) and [frost off](off.csv) show end-of-day soil ice and snow in mm of water equivalent, and fractions of hillslope area with positive stores. Means weight the OFE areas in H.wat (19.258143 km² excluding channels). [Daily outlet results](daily.csv) retain 12 significant digits. [Annual values](annual.csv) and [yield and recession diagnostics](diagnostics.csv) use the original definitions.

Run from the Rust repository root with NumPy, pandas, PyArrow and Matplotlib. An optional third argument points to the original frost-off `base0.12` run directory to reuse its passes. Otherwise the script rebuilds that reference.

```sh
pkg=docs/work-packages/20261214_cedar_calibration
PYTHON=/workdir/wepppy/.venv/bin/python bash "$pkg/frost/replay.sh" \
    /workdir/warming-rrinit-20261006/snapshot /home/workdir/cedar-frost-new
```

The [replay](replay.sh) prints the SHA-256 of the sorted input checksum listing before and after staging. The original digest was `b1cab3f55f270bbe6aaac4da0ad9a06f6887c129262fee027a3b6e00317096b2` and the modified digest was `421615427617e4c2c255afd64f6427712a106373c472497d345afc2547018690`. The experiment reused the original approved USGS series, SHA-256 `05ce01d1b6989f6b6ea267bdef3d484bf81239ecf7b37beab631f1ace5d4932b`. [compare.py](compare.py) checks identical observations, estimate flags and precipitation. To regenerate the paired tables and winter figure from the archived CSVs alone, run `python "$pkg/frost/compare.py" "$pkg/frost"`.
