# Blackwood calibration design

Run the 601-hillslope `graceful-ratification` histories from January
1980. Route to element 916 on the [corrected geometry](../paired.md)
using Fortran 260430 and Rust S7. Each model generates its own passes.
Hold sediment parameters, channel widths and the outlet fixed.

## Selection

* Use 1980–81 for state warm-up. Fit each executable independently on
  every daily mean at [USGS 10336660](../daily.csv) from 1 January 1982
  through 31 December 2025. No holdout. The main scores include estimated
  means. Check sensitivity to excluding them. Divide outlet volume by
  86,400 s. Use absolute m³/s without basin-area rescaling.
* Maximize the arithmetic mean of daily NSE and original KGE. Also
  identify the separate maxima of each metric. Break an exact tie by
  the other metric, then by the order below. These are in-sample maxima
  among successful trials. Monthly scores use the 528 calendar-month
  mean discharges and do not affect selection.
* NSE is one minus the sum of squared errors divided by the sum of
  squared observed deviations from the observed mean. KGE is one minus
  the Euclidean distance of (Pearson correlation, standard deviation
  ratio, mean ratio) from (1, 1, 1). Both ratios use simulated over
  observed. Positive volume bias indicates excess discharge.
* Do not optimize instantaneous peaks. The [native peak issue](../paired.md#fortran-outlet-peak-warning)
  can affect daily flow too. Keep the raw history. Check both models on
  a common calendar excluding the union of flagged dates as a sensitivity.

## Search

Start from the delivered model inputs. Test all combinations of daily
precipitation ×1.00, ×1.10 and ×1.20 and rain–snow thresholds of 0 and
−1.5 °C at Kcb 0.95. Also vary Kcb to 0.65 at the original forcing and
at ×1.20 with −1.5 °C. The order for exact ties is the baseline, then the
remaining grid in ascending precipitation with 0 °C first,
then the two reduced-Kcb cases. Vary the hillslope and watershed inputs
together. Kcb changes all 40 basal crop coefficients in `pmetpara.txt`.
The [earlier Blackwood profiles](../../20261216_blackwood_cedar_110/package.md)
motivate the forcing range. The [earlier ET test](../../20261214_blackwood_hydrology/package.md)
motivates the lower Kcb. A precipitation adjustment is a forcing
sensitivity. A good fit cannot establish a precipitation measurement
error or a true site value for any of these parameters.

## Sediment check after selection

Compare total daily outlet sediment with observed suspended load from
1 January 1982 through 29 September 1992 inclusive. Keep observed zeros
and end the comparison at the last observation. Apply no bedload factor.
Combine the 36 [archived Blackwood windows](../../20261214_blackwood_negative_sediment/windows.csv)
from both historical periods. Sum daily masses in each inclusive window.
A hit is 0.5–1.5 times observed, endpoints included. Report whole-period,
event and outside-event totals, hits and the number of events above and
below the band. Do not use any sediment quantity to choose a fit.

## Station and inputs

The [USGS station coordinates](https://api.waterdata.usgs.gov/ogcapi/v1/collections/monitoring-locations/items/USGS-10336660?f=json)
place the gauge 41.48 m from the outlet center in UTM zone 10N.
The 30 m grid puts them in adjacent pixels on TOPAZ reach 24, WEPP
element 916. The outlet mask covers 29.0241 km², within 0.056% of the
[published 11.2 mi²](https://pubs.usgs.gov/wdr/1999/ca-99-3/ca99-3.pdf#page=101).
The hillslopes cover 26.5791 km². Channel labels occupy 2.4453 km² on
the grid, but the corrected channel widths and lengths represent only
0.0737 km². The modeled total of 26.6528 km² is 8.12% below the USGS
area. Keep this difference in mind when interpreting negative volume
bias or selecting a precipitation multiplier.

The [paired inputs and executables](../paired.md) supply 601 hills with
up to 11 OFEs, 315 reaches, hourly soil water and a 600 s routing
interval. For each variant multiply positive daily depths in the
fourth CLIGEN column after the 15-line header. Write six decimals for
changed depths. Retain the original files at ×1.00. Use the same
transformation for all hillslopes and the watershed. At −1.5 °C write
`rst`, `newsnw` and `ssd` as −1.5, 100 and 250 in Fortran
`snow.txt` and Rust `[inputs.snow]`. Omission uses 0 °C and the same
densities. At Kcb 0.65 replace column two in all 40 PMET rows. Keep
groundwater and all channel inputs fixed.

## Model histories

Fortran uses the two historical [260430 release executables](../paired.md)
at `dac3c950`. Its original corrected-width history supplies the control.
Regenerate every other native pass from January 1980. Match daily outlet
volume from the event file to `chanwb.out`. Preserve the [peak
checks](../paired.md#fortran-outlet-peak-warning), accounting for half a
printed unit of volume and peak. For Rust use full Parquet precision.

The S7 trials exposed five types of stops and a gross exchange instability. Each correction
retains the mass checks. The detailed reproductions include comparisons
with historical Fortran.

| Observation | Local correction |
|---|---|
| [H565 rejected a finite positive rill width](width.md) | `3ccfe993` |
| [H186 lost precision at a short deposition exit](deposition.md) | `91121295` |
| [H65 missed deposition at a dry toe](carrier.md) | `402eae31` |
| [H562 and H513 disagreed on capacity at a handoff](handoff.md) | `33d8f3f0` |
| [H565 amplified gross exchange on recession](recession.md) | `e8f69f07` |
| [H45 lost class supply on stiff recession](stiffness.md) | `260dc20c` |

Use the same release executable at `260dc20c` for every scored S7 run,
including the control. Each trial starts with an empty pass directory.
The SHA-256 of this build in `final` is
`228663fb24cc7c6fbcf7296d26f1a13cfbb6c949ff8346af2247d6d7cdb41ccc`.

The earlier integration at `e8f69f07` completed six histories. H45
stopped the ×1.00 and ×1.10 precipitation cases at −1.5 °C and Kcb
0.95. The focused ×1.00 replay then completed all 16,802 days with
pass SHA-256
`9b9903ef5b0a7a35df155c8dfa1dafe5d68d91dad000df5a63432c335ef10e75`.
Compare the [common passes](previous_integration.csv) and
[six outlet records](previous_integration_daily_differences.csv)
separately. Both held cases had 600 completed hills apiece.
The [pass digests](previous_integration_pass_differences.csv) and
[gross changes](stiff-turnover.csv) cover common hills. The final
H45 pass at ×1.00 matches the focused hash above. The six complete
histories have the same daily discharge volumes and peaks on all
100,812 days. The largest daily change in export was 5.68 × 10⁻⁷ kg
on June 3, 2019 at ×1.20, −1.5 °C and Kcb 0.65.

The earlier `integration` SHA-256 was
`baaf538c63c5996285e1a8469784cf5c08293deeec2cac5ea95e57e3c96cf984`.
The release rebuild after test edits had different symbol metadata.
After removing symbols and the build ID both binaries had SHA-256
`0a13a070b0ebb121fc71ed30de4105afcfa057287689287bb9b4031ee6ebdc28`.
The rebuilt executable matched the 46-year H565 pass byte for byte.

The [first differences](first-differences.csv) compare preliminary Rust passes
with `e8f69f07`. Those five comparisons cover the earlier control
and four preliminary trials. The preliminary control used S7
`0d8853d6`. Each preliminary trial used that build with individual
retries for stopped hills as listed in [recoveries.csv](recoveries.csv).
All comparisons use the same source files as the scored runs.
See the [gross changes](turnover.csv) and [outlet differences](daily_differences.csv) for those histories.
The [gross audit](turnover.py) decodes the integer 10⁻⁹ kg and m³ fields
in HBP 2.2 for surface EVENT days. It checks every stored surface
volume. Other pass days omit gross terms. Report gross changes for
this subset separately from full hillslope reports and routed export.

## Reproduction

With the project environment, rebuild the scores in a fresh folder
using the daily values embedded in the offline report. This also
checks the archived USGS series and all observed event totals.

```bash
study=docs/work-packages/20261222_s8_blackwood/calibration
dest=$(mktemp -d)
.venv/bin/python -B "$study/score.py" "$study/streamflow.html" "$dest"
```

For the original simulation records on forest, the following paths
refer to the captured project, prior results, complete replays and
scratch-only staging scripts. Keep the historical runs in place.
The native and final subdirectories contain the model-specific
execution notes. These large replays are manual.

```bash
capture=/home/workdir/blackwood-s7-11-wJBQjzfU/rerun/calibration
.venv/bin/python -B "$study/score.py" "$capture" "$dest"
.venv/bin/python -B "$study/diagnostics.py" "$capture" "$dest"
.venv/bin/python -B "$study/check_inputs.py" "$capture" > "$dest/inputs.csv"
.venv/bin/python -B "$study/turnover.py" "$capture" "$dest/turnover.csv"
.venv/bin/python -B "$study/turnover.py" "$capture" "$dest/stiff-turnover.csv" --stiff
```

The score inputs are daily CSV files with date, volume in m³, peak
in m³/s and exported mass in kg. The Fortran flag files also preserve
raw `chan.out` peaks. The SHA-256 values in the score table identify
the original CSVs including warm-up. The HTML retains the scored flow
and sediment periods, the original digests and the dates flagged for
each model. It contains no executable dependencies outside the file.
