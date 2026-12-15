# Blackwood Creek streamflow calibration

**Completed.** The fit selected on daily Kling–Gupta efficiency (KGE)
improved validation KGE from **0.427 to 0.569** at USGS 10336660.
Validation volume was still 23.8% low. Most of the improvement came
from reducing the basal crop coefficient (Kcb) from 0.95 to 0.65.
The archived project, model defaults and channel shear remain unchanged.

![Monthly discharge and two 1986 hydrographs. Both fits miss the March peak. The lower snow threshold captures more of the flood but sends less water into the spring melt.](hydrographs.png)

[Comparison with the historical Lake Tahoe Blackwood runs](tahoe/README.md) extends the frozen fits through 2016.

## Parameter choice

The highest eligible training KGE selected **rock25**. Set all 586
`pmetpara.txt` basal coefficients to 0.65 and multiply the bedrock
conductivity in the third field of each hillslope `1 10000.0` footer
by 0.25. Retain the 0 °C rain–snow threshold and 0.04/day baseflow
coefficient. This is the formal fit for the study.

For use on this watershed, **Kcb 0.65 alone** is the simpler starting
point. It was within 0.001 KGE of the formal fit on validation and
had slightly less volume bias. The small gain from modifying bedrock
does little to justify reducing already low conductivities. Of 586
footers, 178 were zero and the highest was 0.01 mm/h. Changing baseflow
alone from 0.04 to 0.02 or 0.08/day at Kcb 0.65 moved training KGE by
less than 0.00002.

| Trial | Training KGE | Validation KGE | Validation NSE | Volume bias | Monthly KGE |
| --- | ---: | ---: | ---: | ---: | ---: |
| Archived, Kcb 0.95 | 0.444 | 0.427 | 0.514 | −37.5% | 0.515 |
| Earlier flow fit, Kcb 0.75 | 0.518 | 0.516 | 0.552 | −28.9% | 0.610 |
| Kcb 0.65 | 0.556 | 0.568 | 0.573 | −23.5% | 0.667 |
| KGE fit, Kcb 0.65 and quarter bedrock | 0.557 | 0.569 | 0.574 | −23.8% | 0.666 |
| NSE fit, Kcb 0.65 and −1 °C | 0.498 | 0.627 | 0.667 | −22.9% | 0.654 |
| Sensitivity only, Kcb 0.55 | 0.592 | 0.623 | 0.591 | −17.1% | 0.730 |

[Daily scores](scores.csv) use 1,461 training and 2,464 validation days.
[Monthly means](monthly.csv) use complete calendar months. Excluding
322 estimated validation days gives 0.423 KGE for the original and
0.562 for the KGE fit. The fit reduced volume bias on the top 5% of
observed flow days from −36.5% to −27.7%. The fifth percentile improved
from 0.005 to 0.022 m³/s against 0.045 observed. Recession remains
slow. Median log decline on falling days with two consecutive zero
precipitation days was 0.027/day against 0.064/day observed. This
whole-stream measure includes snowmelt and lateral flow.

## Why the March 1986 flood still matters

The −1 °C trial with archived bedrock won on training Nash–Sutcliffe
efficiency (NSE). Its validation advantage depends heavily on 1986.
[KGE for 1986 alone](subperiods.csv) was 0.586 versus 0.462 for the
KGE fit. From January 1987 through 29 September 1992, it was 0.656
versus 0.667. In [four checks omitting one training year](folds.csv),
the KGE winner on the remaining years varied between 1, −0.5 and 0 °C.
NSE selected −1 °C three times and −0.5 °C once. All eligible winners
had Kcb 0.65. This checks the ranking within the tested grid.

| 6–11 March 1986 | Observed | Original | KGE fit | NSE fit |
| --- | ---: | ---: | ---: | ---: |
| Mean discharge, m³/s | 8.64 | 2.79 | 3.16 | 5.51 |
| Daily mean on 8 March, m³/s | 26.05 | 3.13 | 3.51 | 5.98 |
| Peak on 8 March, m³/s | 46.44 | 5.75 | 6.71 | 9.20 |
| Six-day sediment, metric tonnes | 2,854 | 142 | 167 | 385 |

The modeled daily means peaked on 7 March during this event. The
[annual instantaneous peaks](peaks.csv) use October–September water
years and are distinct from daily means. The USGS suspended load
comparison uses WEPP total export. With shear fixed at 19 Pa, the
KGE fit put 10 of 17 [validation events](events.csv) within ±50%
versus 9 originally. Total event mass was 76% low. The NSE fit put
8 within range and underpredicted total mass by 64%.

[Hillslope diagnostics](components.csv) show why reducing ET alone
could not reproduce the storm. The KGE fit lowered simulated annual
training transpiration from 774 to 582 mm. Yet during the storm,
both 0 °C cases put about 133 mm of 242 mm precipitation into net snow
storage and delivered 110 mm of liquid input. At −1 °C the snow gain
fell to 80 mm and liquid input rose to 162 mm. The −1 °C run already
held 568 mm of snow water before the storm versus 930 mm in the KGE
fit. These are simulated area-weighted hillslope means. The threshold
affects the full preceding winter as well as the storm.

**Next action.** Check independent snow water equivalent, precipitation
phase and temperature by elevation for winter 1985–86. Verify storm
dates and the timing of the 7 March precipitation maximum against the
8 March gauge peak. The test results support investigating the snow
threshold before further sediment calibration.

## Inputs, method and repeatability

* Rust `20c1661b8a0c6e6513a010e713e9131e36616aa5` only. Archived
  `throbbing-sylvan` uses ObservedPRISM, hourly PM, 584 V9002 hillslopes
  with frost off, two V7778 hillslopes with frost on, 306 channels, V7778 channel soil,
  600 s routing and zero ponds. All trials preserve the archived
  frost flags, snow densities, vegetation and channel properties.
  Native Forest did not enter selection or validation.
* [Gauge inputs](observed.csv) reuse approved [USGS 10336660](https://waterdata.usgs.gov/monitoring-location/USGS-10336660/)
  daily means (00060 × 0.3048³ for m³/s) and suspended load
  (80155 × 907.18474 for kg/day), with [annual peaks](observed_peaks.csv)
  in m³/s. Precipitation in mm is weighted across archived slope and
  channel areas. The modeled area is 26.696 km² versus 29.01 km² at the
  gauge. Scores compare raw discharge without area adjustment. Training
  precipitation averaged 1,837 mm/year. Observed yield was 1,632 mm
  versus 1,152 originally and 1,341 after fitting, using respective areas.
* The [WEPPpy guidance](https://github.com/rogerlew/wepppy/blob/32d8efa320e54a017a879e7b6a1c09d670e8b478/wepppy/weppcloud/routes/usersum/weppcloud/weppcloud-calibration-guidance.md)
  guided the trials. I used 0.65 as the lower selection bound from the
  [undisturbed example](https://github.com/rogerlew/wepppy/blob/32d8efa320e54a017a879e7b6a1c09d670e8b478/wepppy/weppcloud/routes/usersum/weppcloud/disturbed-land-soil-lookup.md#basal-crop-coefficient-pmet_kcb).
  This is a study choice. The three 0.55 runs quantify sensitivity below
  that example. There is no field ET constraint here to establish an optimum.
* [Training grid](training.csv) uses 1980–81 warm-up and 1982–85
  daily KGE (2009), with absolute volume bias breaking ties. Flow is
  element 892 outlet volume divided by 86,400 s. The [daily series](daily.csv)
  use m³/s for flow and peak, kg for sediment. Labels match the trial
  names. The six long runs reproduced all training histories exactly.
  January 1986 through 29 September 1992 is the previously used comparison
  period. These observations have been examined in earlier studies and
  did not enter this ranking. The 36 sediment windows are fixed by the
  [prior study](../20261214_blackwood_negative_sediment/windows.csv).
* From the Rust checkout run `bash docs/work-packages/20261214_blackwood_hydrology/run.sh`
  with the local archive, Cargo, Python, NumPy, pandas and Matplotlib.
  [Staging](stage.py) checks the archived manifest. [Runner](run.sh)
  creates private decks, regenerates all passes and compares the tables.
  The original and earlier Kcb 0.75 runs reproduced the previous corrected
  outlet files byte for byte. [Independent checks](check.py) recompute
  12 daily score rows and 216 event comparisons from the published series.
