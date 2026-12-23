# Blackwood Creek calibration and flood diagnosis

[Daily discharge and sediment](streamflow.html) · [Flood hydrographs](floods.html) · [Channel travel time](travel.html) · [Dynamic resistance](resistance.html) · [Storm timing](storm.html)

Each HTML file works on its own offline. The [study design](design.md)
defines the models, inputs, objectives, warm-up, observation coverage,
manual replay and limitations. The [S7 repairs](design.md#model-histories)
are in the candidate. All routing, resistance and storm timing experiments
here use separate builds or replays.

## Independent discharge calibration

The two solvers reach similar combined scores after calibration. Both
select 1.20 times the supplied precipitation, a −1.5 °C phase threshold
and Kcb 0.95. Evaluate each of eight combinations independently on all
16,071 daily means from 1982 through 2025, including estimates. No
holdout. Selection maximizes the mean of daily NSE and original KGE.
These are in-sample scores on a small grid. The selected precipitation
is at the upper edge. The [modeled area](design.md#station-and-inputs)
is 8.12% below the gauge area. The fit cannot determine the correct
precipitation multiplier.

| Model and choice | Daily NSE | Daily KGE | Volume bias | Monthly NSE | Monthly KGE |
|---|---:|---:|---:|---:|---:|
| 260430 supplied | 0.5775 | 0.5923 | −27.0% | 0.6966 | 0.6440 |
| 260430 joint and KGE | 0.5571 | 0.7706 | −2.7% | 0.7538 | 0.8139 |
| 260430 NSE | 0.6111 | 0.7012 | −14.3% | 0.7408 | 0.7032 |
| S7 supplied | 0.5227 | 0.5614 | −27.8% | 0.6175 | 0.6199 |
| S7 joint and KGE | 0.5616 | 0.7586 | −4.6% | 0.7541 | 0.8017 |
| S7 NSE | 0.6161 | 0.5595 | −26.9% | 0.7033 | 0.5585 |

[All scores](scores.csv) · [Selection and gains](selection.csv) ·
[Annual results](annual.csv) · [Flow errors](flow-errors.csv)

* Optimizing only NSE selects +10% precipitation for 260430 and
  unchanged precipitation for S7, both at −1.5 °C. The S7 +10% case
  is within 0.0011 of its best NSE and improves KGE from 0.5595 to
  0.6848. Optimizing joint score increases KGE in both models. In
  260430 this costs 0.0204 NSE relative to the delivered settings.
* Omitting 34 dates flagged in any trial for peak/volume inconsistency
  leaves both joint choices unchanged. Excluding 2,021 estimated
  daily means shifts both to Kcb 0.65 at the same forcing. The
  full-record volume biases then rise to +10.7% and +9.1%.
* Seasonal biases at the joint fits are large. October–December
  volumes are 118% high for 260430 and 104% high for S7. Both are
  about 27% low in April–June. The largest daily errors occur on
  October 24 and 25, 2021 respectively. Across the 20 largest
  observed seven-day flood windows S7 is 29.3% low and 260430 is
  20.8% low. Outside those weeks the deficits are 2.6% and 1.2%.

## Where the flood water goes

1. The [pass comparison](floods.md) locates 8.81 of the 8.90 million
   m³ difference across the 20 flood weeks upstream of channel
   routing. Lateral delivery accounts for 5.22 million m³. An
   explanation based on surface reinfiltration alone is inadequate.
   [January 1997](january.md) also exposes a historical 260430 water
   balance defect on H386. Treat the native difference with caution.
2. The [MC4 pulse and clock tests](mc4/README.md) isolate artificial
   travel time through short reaches. On January 1 finer routing
   makes the peak higher and earlier. Increasing wave friction by
   16× attenuates the 600 s peak by only 4.9%.
3. [Dynamic resistance](enhanced/README.md) combines the four
   openWEPP resistance terms in a private S7 build. The frozen-depth
   tests expose two valid discharges at the Reynolds transition.
   All eight complete cases increased the peak and changed weekly
   volume by at most 0.21%. Retain the existing S7 resistance.
4. [Nearby weather and snow measurements](storm/README.md) test
   the timing of the precipitation and the direction of snow storage
   change. The controlled January experiment retains each hill's
   daily totals. Changing only the timing to match six-hour Ward Creek fractions cuts 48-hour RMS error from 47.36 to 25.51 m³/s at 600 s. Investigate the early-week storage gain and subsequent
   release by elevation, including lateral water, before tuning
   hydraulic travel times.

## Sediment after discharge selection

The [observed series](../daily.csv) is suspended sediment. Modeled
outlet loads include total exported sediment. Use all 3,925 daily
values from 1982 through September 29, 1992, preserving zeros. No
sediment parameters enter selection.

| Quantity | USGS | 260430 | S7 |
|---|---:|---:|---:|
| Full-period load (t) | 14,647 | 5,195 | 1,299 |
| Load in 36 windows (t) | 13,238 | 1,566 | 803 |
| Outside windows (t) | 1,410 | 3,628 | 496 |
| Flow-weighted concentration (mg/L) | 42.73 | 17.71 | 4.51 |
| Windows within ±50% | | 4 | 1 |
| Windows below half observed | | 32 | 35 |

[Individual windows](events.csv) · [Supply, storage and export](load-path.csv)

The sediment-period S7 volume deficit is 15.9% and the mass deficit
is 91.1%. Of the 19 windows with S7 runoff volume within ±50% of
observed, 18 still export less than half the observed mass. For
260430 the count is 20 of 24. Improving discharge alone is unlikely
to resolve the load deficit.

S7 supplies 8,686 t from hillslopes and detaches 993 t in channels.
Net storage increases 8,381 t including suspended inventory. The
remaining 1,299 t reaches the outlet, within independent rounding.
Fortran supplies about 2,402 t in the native pass and exports 5,195 t.
The net channel contribution changes sign between models. Audit
retention and release on the windows with acceptable discharge
before proposing changes to erosion laws. The [roughness sweep](roughness.csv)
decreases S7 export further.

## Numerical verification

All [eight S7 histories](verified.csv) completed on `260dc20c` with
4,808 fresh hillslope passes and 134,416 daily outlet records including
warm-up. The [paired input checks](inputs.csv) cover 28,920 matching
files, with [snow comparisons](driver_parity.csv) at 4,816 hill and
watershed entries. Maximum daily sediment residual was 2.91 × 10⁻⁹ kg
and maximum class error was 1.57 × 10⁻⁹ kg.

Daily water and peaks agree exactly with the five preliminary paired
histories. The largest daily export change was 3.46 kg on July 10,
2006 at +20% precipitation, 0 °C. The joint fit removed about
1,800 t of gross detachment and nearly equal deposition across 246
hills with changed EVENT accounting over 46 years. On H165 alone
December 18, 1996 had 441 t each way before the repair and zero
afterward. This matters even when the downstream net change is
small. See [revisions and comparisons](design.md#model-histories)
for the separate H45 correction and the six preceding histories.

The [H180 stress case](enhanced/h180.md) arises only in an
experimental branch of this study. A controlled arithmetic recheck
resolves it. General qualification of that change remains open.
