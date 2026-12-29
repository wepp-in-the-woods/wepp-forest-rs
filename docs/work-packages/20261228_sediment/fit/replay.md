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
