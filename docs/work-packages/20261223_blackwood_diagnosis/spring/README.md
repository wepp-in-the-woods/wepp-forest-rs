# April–July at Blackwood Creek

[Open the self-contained comparison](spring.html) · [Failure and correction](repair.md) · [Scored periods](summary.csv) · [Annual results](years.csv) · [Run checks](runs.csv)

**Most of the shift occurs before the distributed switch.** Using all 601 hills, standard Rust accounts for 94.5% of the increase in April–July daily squared error from Fortran 260430 to distributed S7. The outlet center of volume moves 2.64 days later in standard Rust, then a further 0.13 day in distributed Rust. The arithmetic locates a difference between models. It does not establish that any particular Fortran calculation is correct.

## Three routed records

The original Blackwood inputs use unmodified precipitation, temperature and snow settings, Kcb 0.95, hourly soil balance, Forest resistance, corrected channel widths, Manning’s n 0.040 and a 600 s routing interval. All runs span 1980–2025 with 601 hills, 2,335 OFEs, 315 channels and outlet 916. Discharge is daily volume divided by 86,400 seconds. Score every day in 1982–2025 at [USGS 10336660](../../20261222_s8_blackwood/package.md) with no refitting or holdout.

| Outlet measure | Fortran 260430 | Rust standard | Rust distributed |
|---|---:|---:|---:|
| All 16,071 days, NSE | 0.5775 | 0.5230 | 0.5227 |
| All days, KGE | 0.5923 | 0.5629 | 0.5614 |
| All days, volume bias | −27.0% | −27.7% | −27.8% |
| April–July, 5,368 days, NSE | 0.4889 | 0.3693 | 0.3623 |
| April–July, KGE | 0.6161 | 0.5796 | 0.5765 |
| April–July, correlation | 0.780 | 0.711 | 0.708 |
| April–July, volume bias | −30.7% | −29.7% | −29.7% |
| April–July, volume in million m³ | 711.44 | 721.70 | 721.19 |
| Mean seasonal center relative to gauge | +3.78 d | +6.42 d | +6.55 d |

Observed April–July volume totaled 1,026.45 million m³. On each 122-day window compute the discharge-weighted mean day and the first day at half the seasonal total. Average the differences over 44 seasons, giving each year equal weight. Standard Rust centers later than Fortran in 43 seasons and reaches half its volume later in 41. Distributed centers slightly later than standard in all 44. These are seasonal timing statistics, distinct from flood travel time.

The summed difference in squared daily errors is +3,074.03 (m³/s)² for Fortran → standard and +179.33 for standard → distributed in April–July. Omitting 129 USGS estimates and 13 native peak flags leaves 5,226 days and a 94.1% standard share. The 11 highest-volume observed seasons contribute 77.2% of the total difference. Distributed slightly improves on Fortran in the lowest 11. The largest seasonal loss occurred in 2017 and the largest gain in 2000.

For the pooled April–July observations, decompose squared error into the squared mean difference, squared standard deviation difference and twice the product of standard deviations times one minus correlation, all multiplied by the number of days. From Fortran to distributed the three terms change by −150.90, +16.83 and +3,387.44 (m³/s)². Daily timing and shape explain the lower score despite a slightly smaller seasonal volume deficit.

Outside these months both steps improve squared error in aggregate, by 121.72 and 158.12 respectively. On October 24, 2021 the observed mean was 6.65 m³/s against 35.79, 9.94 and 9.19. That single day offsets 842.62 (m³/s)² of error. The full-record net increase is 2,973.52, of which 2,952.32 is already present in standard Rust. Cancellation over the year hides individual flood differences.

## Where the shift first appears

[Monthly water accounting](water-mm.csv) gives mean totals per season in mm over the contributing hillslope area, 26.579 km². Soil and snow stocks are mean closing values. Liquid input is reported rain plus melt (RM) before infiltration. Delivery sums surface, lateral, tile and groundwater baseflow in the daily passes.

| Mean seasonal depth, mm | Fortran | Standard | Distributed |
|---|---:|---:|---:|
| March 31 soil | 235.46 | 228.09 | 228.87 |
| March 31 snow water | 690.05 | 723.84 | 723.84 |
| April–May liquid input | 572.01 | 565.95 | 565.95 |
| April–May soil gain | 99.83 | 116.70 | 116.94 |
| April–May delivery | 295.61 | 272.38 | 270.93 |
| June–July liquid input | 330.41 | 371.17 | 371.17 |
| June–July delivery | 313.27 | 345.20 | 346.23 |
| July 31 snow water | 0.97 | 2.22 | 2.22 |

Standard Rust supplies 23.23 mm less than Fortran by the end of May. Liquid supply falls by just 6.06 mm while soil storage increases by an extra 16.87 mm. In June and July, standard Rust receives 40.76 mm more liquid and delivers 31.93 mm more. Across the two Rust runs the mean absolute difference in daily basin liquid input is only 0.000038 mm. Against Fortran, the standard Rust difference is 0.779 mm. These comparisons identify changes in entering stocks and the timing of liquid availability. We made no changes to either model’s snow routines or calibration.

Before routing, the average seasonal center of liquid input shifts by +1.58 days and hillslope delivery by +2.57 days from Fortran to standard. Enabling distributed hydrology adds less than 0.001 day to liquid timing and +0.12 day to delivery. A direct check on the error accounting uses a daily weight of (new discharge + old discharge − twice observed discharge) / 86,400. Multiply by the change in hillslope delivery in m³ to express it in the same units as outlet squared error. This accounts for 3,033.78 of 3,074.03 for the first comparison and 174.22 of 179.33 for the second. The residual includes storage, exchanges, timing and reporting precision downstream. This additive identity cannot assign causality to a routing routine.

## Events and recession

| Date | Observed | Fortran | Standard | Distributed |
|---|---:|---:|---:|---:|
| 1996-05-17 | 13.054 | 20.730 | 18.313 | 18.149 |
| 2005-05-19 | 16.707 | 8.613 | 6.865 | 6.322 |
| 2017-07-09 | 2.093 | 5.262 | 8.409 | 8.440 |
| 2017-07-14, estimated | 1.232 | 1.707 | 5.694 | 5.717 |
| 2023-05-22 | 13.054 | 5.612 | 3.738 | 3.683 |

Daily means in m³/s. July 14, 2017 is the largest April–July daily discharge difference between Fortran and either Rust mode. On July 9, a day with zero precipitation, liquid supply was 15.49, 26.37 and 26.37 mm. A large difference was already present at the input to the water balance.

May 19, 2005 has the largest increase in squared error and the largest daily discharge difference between Rust modes during April–July. Both receive 51.31 mm of liquid. Standard and distributed soil gains are 26.94 and 28.15 mm. Surface delivery drops from 13.76 to 12.02 mm, lateral delivery from 9.21 to 9.19 mm. The accounting remainder also changes by 0.55 mm. This day merits a paired trace. In contrast, both Rust modes reduce the May 17, 1996 overprediction.

On 1,889 days with zero reported liquid across every hill and all three models, distributed improves summed squared error by 17.64 relative to Fortran. The [recession check](recessions.csv) takes the first seven days of each qualifying spell within April–July, resetting at April 1. There are 61 such weeks across 41 years. Median discharge on the preceding day is 0.943 m³/s observed versus 0.368, 0.442 and 0.447 modeled. Median ratios of day seven to the preceding day are 0.631 observed versus 0.737, 0.659 and 0.656. Total volume is 29.45 million m³ observed against 11.17, 12.78 and 13.03 modeled. The models enter these spells low. Selection uses simulated liquid supply, so the weeks do not independently identify a recession law.

**Next check before S9.** Trace May 19, 2005 from entering soil water and liquid delivery through infiltration, surface and lateral transfer. Separate earlier state differences from a single routine response with identical inputs. Keep snow changes, new sediment laws and recalibration outside this check.

## Replay verification

All 601 distributed pass files matched S8 byte for byte. All 14 daily water quantities in the hillslope comparison matched the earlier distributed record. Outlet volume, peak and exported sediment matched S8 exactly on all 16,802 days. The [two ledgers](runs.csv) show maximum absolute daily water residuals of 0.8123 m³ for standard and 0.5986 m³ for distributed. The maximum absolute sediment residual was below 2.27 × 10⁻⁹ kg in both runs. These checks establish reproducibility and numerical closure. The [historical 260430 warnings](../../20261222_s8_blackwood/paired.md#fortran-outlet-peak-warning) still apply.

## Reproduction

Use the [S8 control archives](../../20261222_s8_blackwood/calibration/design.md#reproduction) on forest. The native history is from WEPP Forest `dac3c950`, including its [documented limitations](../../20261222_s8_blackwood/paired.md#fortran-outlet-peak-warning). Its daily pass fields use five significant digits in text, and most WAT depths have two decimal places. Use the [H386 finding](../../20261222_s8_blackwood/calibration/january.md) when interpreting native events. The two Rust routes use the same release build of `535a3bf2`. The standard controls omit the opt-in line, leaving distributed hydrology false. Both keep the same watershed deck. No pass from another solver replaces a failed hill.

The [outlet record](outlet.csv) contains the scored discharge series in m³/s. F, S and D stand for Fortran, standard and distributed. Each gap is the difference in squared error in that order, with `gap` covering both steps. The full histories including warm-up, HBP files, Parquet reports and routing logs remain on forest under `/home/workdir/blackwood-s7-11-wJBQjzfU/rerun/calibration/spring/full/{standard,distributed}`. The adjacent CSVs give daily volume, instantaneous peak and sediment mass. The distributed batch was interrupted after 115 completed passes. We retained the 115 passes with verified digests and reran the remaining 486 from January 1980. The commands below reproduce both complete histories in a fresh directory.

```bash
sp=docs/work-packages/20261223_blackwood_diagnosis/spring
base=/home/workdir/blackwood-s7-11-wJBQjzfU/rerun
cal="$base/calibration"
w=$(mktemp -d "$cal/spring.XXXXXXXX")
mkdir "$w/full" "$w/results"
p=.venv/bin/python
cargo build --release --locked
cp target/release/wepp-forest-rs "$w/full/model"
"$p" -B "$sp/standard.py" "$cal" /workdir/wepppy/wepp_runner/bin/wepp_forest_rs_261222_hill "$w/standard" --workers 24
"$p" -B "$sp/replay.py" "$cal/final/p100_t0" "$w/full" standard --workers 32 --threads 14
"$p" -B "$sp/replay.py" "$cal/final/p100_t0" "$w/full" distributed --workers 36 --threads 16
"$p" -B "$sp/audit.py" "$w" "$w/results"
"$p" -B "$sp/extract.py" "$base" "$w/cache" --workers 10
"$p" -B "$sp/study.py" "$w" "$w/results" --workers 10
"$p" -B "$sp/report.py" "$w/results"
```

[Audit](audit.py) checks the 3,015 staged inputs per route, every pass digest, outlet calendar, sediment export against the daily ledger and the full distributed series against S8. [Extraction](extract.py) matches OFE number, calendar year and Julian day over 16,802 days. [Analysis](study.py) rechecks the distributed water variables against the earlier S7 record, reads the standard run and scores the three series. [Hillslope contributions](hills.csv) use common endpoint weights for the overall Fortran to distributed comparison. The separate pair weights in `standard_pass_sse` and `distributed_pass_sse` use each step's own endpoints.

Daily water accounting in the generated `daily.csv` uses m³ for stocks and m³/day for fluxes. Multiply local depths by each OFE's own reported area. At the toe, WAT surface depth refers to total contributing area and lateral depth to the last OFE. Soil gain uses successive closing stocks, including March 31. The remainder `other` is liquid less soil gain, evapotranspiration, deep percolation and WAT surface and lateral flow. It includes untracked stores and reporting effects. Keep it distinct from infiltration and from the PASS minus WAT difference. The viewer exports selected days and the full outlet record directly from the HTML. The depth series are displayed from embedded values rounded to six decimal places.
