# Blackwood · Calibrated discharge against 260430

[Standalone comparison](calibrated.html) · [Scores](calibrated-scores.csv) · [Floods](calibrated-floods.csv) · [Original-weather experiment](README.md)

**At matched ratio 25, Rust gained 0.0734 in daily NSE with almost unchanged KGE.** Daily correlation rose from 0.770 to 0.794, while the ratio of modeled to observed standard deviations fell from 0.985 to 0.900. Reduced variability helped on several large overpredictions and hurt on some observed floods. The strong full-record scores coexist with substantial seasonal errors.

## Same forcing for all four histories

Precipitation ×1.20, rain–snow threshold −1.5 °C, Kcb 0.95. Scores use all 16,071 observed daily means and 528 calendar months from 1982 through 2025 at USGS 10336660. The two ratio-25 histories are new full runs. Ratio 10 refers to the original S8 selections. The ratio change leaves horizons originally at 1 unchanged.

| Model | Daily NSE | Daily KGE | Volume bias | Monthly NSE | Monthly KGE |
|---|---:|---:|---:|---:|---:|
| F25 · 260430 | 0.5462 | 0.7683 | −2.21% | 0.7522 | 0.8191 |
| R25 · Rust with hourly limit | 0.6195 | 0.7699 | −2.42% | 0.7653 | 0.8137 |
| F10 · 260430 archive | 0.5571 | 0.7706 | −2.70% | 0.7538 | 0.8139 |
| R10 · Rust S8 archive | 0.5616 | 0.7586 | −4.59% | 0.7541 | 0.8017 |

Raising anisotropy alone in 260430 reduced daily NSE by 0.0110. R25 also exceeds the original F10 benchmark by 0.0624 NSE, with KGE 0.0007 lower. R10 predates the winter placement change. R25 includes the intervening Rust changes, the interior hourly limit and the new soils. Use the [fixed-ratio comparisons on original weather](README.md) to separate the effect of the hourly rule. No new precipitation or temperature fit was performed.

## Where the gain comes from

Rust had smaller daily squared error than matched 260430 in [31 of 44 years](calibrated-years.csv). The [largest single improvement](calibrated-influence.csv) came on October 24, 2021. Its contribution was 45.3% of the net reduction in squared error. Excluding all of October 2021 leaves daily NSE of 0.6248 for Rust and 0.5828 for 260430. On the remaining dates KGE favors 260430, 0.7788 against 0.7703. The main scores retain October.

| Daily means in m³/s | Gauge | F25 | R25 |
|---|---:|---:|---:|
| January 1, 1997 | 56.63 | 41.38 | 23.75 |
| May 19, 2005 | 16.71 | 15.23 | 11.91 |
| December 31, 2005 | 37.94 | 42.85 | 41.27 |
| October 24, 2021 | 6.65 | 49.12 | 5.93 |

The [seasonal results](calibrated-scores.csv) explain why a small annual bias can be misleading. In April–July Rust had a −23.2% discharge bias against −25.8% for 260430. Their NSE values were 0.6325 and 0.6454. In November–December Rust was 103.7% high and 260430 was 114.7% high. NSE was 0.1987 and −0.1952 respectively. Inspect the [daily differences and volumes](calibrated-differences.csv) before assigning this to any single process.

For the [20 largest observed daily events](calibrated-events.csv), the peak daily bias was −38.0% for R25 and −30.5% for F25. Seven-day volume biases were −26.5% and −18.6%. These are ratios of sums, using a ±1 day peak search and seven-day centered volumes on the same dates. January 1997 remains a priority for diagnosis.

[Modeled sediment export](calibrated-sediment.csv) through September 29, 1992 totaled 927 t for R25 and 5,469 t for F25 against 14,647 t of observed suspended load. R25 fell below half the observation on all 36 windows. F25 fell within ±50% on six. Neither model was calibrated to sediment.

## Checks

The [new native route](peak-flags-F25.csv) had eight days flagged for a peak and volume inconsistency, including two zero-volume days. All eight fall within the [15 days flagged in the archived pair](calibrated-flags.csv). Neither Rust history had a flag. Omitting all 15 days gives R25 and F25 daily NSE of 0.6198 and 0.5465, and KGE of 0.7701 and 0.7685. The primary fit is insensitive to this screen. Use the daily volume series for scoring.

The [Rust outlet audit](audit-P25.csv) covers all 16,802 simulated days. Native event volumes agreed with the channel water file on every day. The [output hashes](calibrated-runs.csv), [Rust passes](passes-P25.csv) and [native passes](passes-F25.sha256) identify the histories. In the original experiment I checked the daily scores independently with Python's standard library. The [offline browser test](code/calbrowser.py) verifies the displayed metrics against the score file, chart selections, keyboard navigation and daily download.

## How to reproduce the matched runs

The [S8 calibration design](../../../20261222_s8_blackwood/calibration/design.md) defines the forcing, observation window and earlier grid. Use the [same environments and archive](methods.md) as for the original-weather comparison. Run from the repository root on forest. The following launches only the calibrated pair, including 46 years of daily output for each model.

```sh
root=$(git rev-parse --show-toplevel)
src=$root/docs/work-packages/20261223_blackwood_diagnosis/lateral/availability/code
cal=/home/workdir/blackwood-s7-11-wJBQjzfU/rerun/calibration
scratch=$(mktemp -d /home/workdir/blackwood-calibrated-XXXXXXXX)
echo "$scratch"
cp -R "$src" "$scratch/code"
cd "$scratch"
bash code/build.sh "$root"
bash code/compare.sh "$root" "$cal"
```

[calibrated.sh](code/calibrated.sh) uses the same Rust executable as C25 and the archived `final/p120_t15` inputs. It changes the fourth column only on the 6,901 eligible soil horizons and verifies the result against each original-weather ratio-25 soil. [native25.py](code/native25.py) calls the archived 260430 hillslope and watershed executables through the existing `native/hydro.py` harness. It redirects staging to F25 and verifies every original input digest before substituting the same soils. The archive provides `native/audit.py` for the event and channel water checks. No source is changed in either checkout by this replay.

The original archive multiplies positive CLIGEN depths by 1.20 and writes six decimal places. RST is the rain–snow threshold. Air temperatures are unchanged. The snow settings are −1.5, 100 and 250 in both models. [matched.py](code/matched.py) calls the S8 input check on both pairs. This compares 3,615 files per pair byte for byte and verifies the model-specific snow settings and all 40 Kcb values. The [paired hashes](calibrated-inputs.csv) cover 601 hills, 2,335 OFEs and the corrected-width 315-channel watershed. Both routes use a 600 s interval. All four runs start January 1, 1980. Neither forcing nor model parameters were selected again.

[compare.py](code/compare.py) reads outlet 916. The completed native run must agree between the event and channel water files. The historical Fortran output prints volume to 0.01 m³. Rust uses Parquet values. The primary score uses daily volume divided by 86,400 s. Monthly scores use unweighted monthly means. NSE compares squared error with squared deviations around the observed mean. The original KGE uses correlation, the ratio of standard deviations and the ratio of means. The script checks the original daily file hashes and reproduces both archived daily and monthly scores. The peak screen follows the [historical warning](../../../20261222_s8_blackwood/paired.md#fortran-outlet-peak-warning). Its sensitivity test removes the union of flagged days from all four series. Neither those flags nor estimated flow codes exclude days from the main scores.

The recorded runs are in `/home/workdir/blackwood-hourly-SEHELZS5` under F25 and P25. The [daily CSV](calibrated-daily.csv) provides gauge means, simulated means, peak flags and gauge estimates. The modeled area is 8.12% smaller than the gauge drainage area. The scores are in-sample and cannot independently establish the correct precipitation adjustment.
