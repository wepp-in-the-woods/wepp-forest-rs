# Reproduce the Blackwood GW7a calibration

[Findings](README.md) · [Experimental design](plan.md) · [Groundwater build and synthetic checks](../../20261228_groundwater/gw7a/README.md#reproduction)

Use the project Python environment, GNU time and a fresh scratch directory. The original [outlet study](../outlet/README.md#reproduction) supplies Z with the validated generation of 601 HBP 3.0 passes. W holds the staged GW7a executable and the three original watershed controls. Regenerate those with the linked instructions if needed. The exact binary used here has SHA-256 `f882b779d88ec32b09056aaa257b3fd626e9df4dfbd8a4c24e121cfe7967f010`. The replay driver checks this local build and the recharge receipt before launching a watershed.

The experiment uses Forest-RS a800d3e4 plus the GW5–7a patches. Keep the Rule deck with distributed D6, nominal anisotropy 25, mapped survey conductivity where available and 0.10 mm/h otherwise, Kcb 0.95, frost, hourly Harder–Pomeroy at zero offset with single-layer pack and albedo 0.5, Daymet ×1.20 and the mapped widths. Preserve the GW7 channel soil boundary without the artificial restrictive footer. The native reference is wepp_260430 (dac3c950), from [D7a](../../20261227_subsurface_hydrology/d7a/daily.csv) and [the original load table](../outlet/results/daily.csv). Its deck differs, so changes against native combine multiple effects.

Gauge data come from [USGS 10336660](../../20261222_s8_blackwood/package.md). Keep all 3,925 paired dates from 1 January 1982 through 29 September 1992, including estimated discharge. Convert suspended load in short tons to kg at 907.18474 kg per short ton. Use metric tonnes in the report. Compare total simulated export directly with measured suspended load. Unmeasured bedload, rating and flood sampling errors and the 8.12% smaller modeled area limit interpretation. No area scaling or holdout. Every simulation includes 1 January 1980 through 31 December 1992, including warm-up and the period after observations end.

## Streamflow

Run from the repository root. The last two arguments to run.py are concurrent watersheds and threads per watershed. All runs write to scratch. Use the committed results directory when intentionally regenerating the report and the staged sediment selection.

```sh
J=docs/work-packages/20261228_sediment/fit
Z=/workdir/scratch/blackwood-outlet.0LSraUCd
W=/workdir/scratch/forest-gw7a.o4mpt5ef
V=$(mktemp -d /workdir/scratch/blackwood-gw7a-fit.XXXXXXXX)
P=.venv/bin/python
sha256sum --check docs/work-packages/20261228_groundwater/gw01/observations.sha256
"$P" -B "$J/run.py" "$Z" "$W" "$V" grid 12 4
"$P" -B "$J/run.py" "$Z" "$W" "$V" water_refine 8 6
"$P" -B "$J/water.py" "$W" "$V" "$J/results"
"$P" -B "$J/check.py" "$Z" "$W" "$V" "$J/results" water
```

The original completed V is `/workdir/scratch/blackwood-gw7a-fit.YNPAhY7O`. To analyze existing histories, skip the route commands. Use any empty output folder for an independent reduction and compare CSVs to [the saved tables](results/water.csv). The gauge week definitions come from the [previous analysis](../recession/README.md). KGE uses correlation and the ratios of standard deviations and means. NSE uses squared daily deviations from the observed record. Both were computed at full precision before ranking.

The water audit independently sums the passes and compares each reach and date. Check channel soil debit, shallow withdrawal, spring and spill transfers, bounds, deep accumulation, all 144 accepted gauge intervals each day and the full bed and class balances. For the three controls the original [GW7a checks](../../20261228_groundwater/gw7a/results/checks.csv) also apply. The first attempts at the grid and refinement batches were interrupted. Only complete reruns from day one enter the tables.

## Sediment

Continue in the same scratch area. The driver checks that the selected daily winner is the highest ranked candidate, verifies that all water cases have audit records and checks the groundwater file digest. It copies that run deck and changes only the uniform R3 inputs. Each route starts from the beginning. No starting bed or suspended state comes from the calibration period.

```sh
"$P" -B "$J/run.py" "$Z" "$W" "$V" screen 12 4
"$P" -B "$J/run.py" "$Z" "$W" "$V" refine 8 6
"$P" -B "$J/sediment.py" "$W" "$V" "$J/results"
"$P" -B "$J/check.py" "$Z" "$W" "$V" "$J/results" sediment
"$P" -B "$J/timing.py" "$J/results"
"$P" -B "$J/report.py"
```

For offline viewing, the final command needs only the committed CSVs, selection, HTML template, project Python and shared theme. For an independent rerun of both reductions write to the same alternative output folder for both stages. The sediment driver explicitly reads the committed water selection. Compare identical files with `diff -qr` before building the page.

The [R3 trial definitions](sediment.py) use K as a multiplier of 1 × 10⁻⁶ in the existing input units. Write the same K and critical shear to both channel and channel-soil files. Effective settling area is scaled by the settling factor. Above onset, the multiplier additionally includes (onset stress / shear stress) raised to the settling exponent. Store onset as the onset-to-critical ratio. Remobilization share remains 1, and all reaches share one parameter set. No hill, routing or groundwater parameter varies during this stage.

Each [sediment check](results/sediment_checks.csv) requires the same groundwater configuration, reach ledger and channel water hashes as the selected run, identical gauge volume on all 683,856 ten-minute intervals and identical daily peaks. Compare hillslope sediment input by day, the outlet record with class totals and the independent network balance with the daily bed and suspended changes. The [period ledger](results/ledger.csv) uses tonnes. A stock change over disjoint days means the sum of the daily changes on those days.

## Verification and cost

All 43 distinct histories passed the [water](results/water_checks.csv) or [fixed-water sediment](results/sediment_checks.csv) checks. Each spans 4,749 days, 1,495,935 reach-days and 683,856 ten-minute gauge intervals. The 23 water histories include three previously verified controls. The selected history also serves as the original R3 sediment control.

Maximum absolute water residuals were 0.204 m³ per basin day, 2.879 m³ cumulative and 2.19 × 10⁻¹¹ m³ per reach-day. Maximum absolute sediment residuals were 2.334 × 10⁻⁷ kg daily, 2.04 × 10⁻⁹ kg by class and 9.13 × 10⁻⁶ kg cumulative. All sediment variants reproduced the selected groundwater ledger and channel water files byte for byte, along with every gauge interval, daily peak and daily hillslope sediment input. A fresh reduction of the completed histories reproduced all twelve result files byte for byte.

| Completed new routes | Wall seconds per route | Total CPU seconds | Maximum resident MiB per process |
|---|---:|---:|---:|
| 20 water | 169.85–248.60 | 17,074.95 | 374.89 |
| 20 sediment | 161.61–246.99 | 16,541.97 | 367.43 |

The first sediment refinement also received signal 143 and was repeated from the beginning. Timings exclude interrupted attempts and reused controls. The concurrent runs describe calibration cost. GW8 paired runtime qualification remains open.
