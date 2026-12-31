# Cedar Creek · Does faster drainage improve autumn floods?

30 December 2026 · [Interactive hydrographs and water balance](cedar-anisotropy.html) · [Conductivity experiment](../README.md) · [Campaign](../../package.md)

**Carry 30/1 forward as a timing sensitivity. Keep 10/1 as the reference.** Increasing anisotropy in the upper horizons shifts water from early surface runoff toward later lateral flow. Hydrograph shape improves in 20 of 23 autumn weeks and daily error falls in 17. The added lateral flow leaves weekly volume nearly unchanged. Peak misses increase from five to eight. Higher lower-horizon conductivity in 30/3 adds a substantial summer storage and ET penalty and enlarges the autumn volume deficit. Neither comparison warrants a default change.

| Measure | Current 10/1 | 30/1 | 30/3 |
| --- | ---: | ---: | ---: |
| Autumn seven-day volume bias | −27.7% | −27.6% | −35.9% |
| Discharge bias on gauge peak date | −43.5% | −44.7% | −55.0% |
| Three following days, volume bias | −46.9% | −36.5% | −38.6% |
| Autumn daily MAE, m³/s | 2.88 | 2.55 | 2.66 |
| Autumn peak misses within one day | 5 | 8 | 9 |
| All matched days, NSE / KGE | 0.545 / 0.778 | 0.634 / 0.812 | 0.637 / 0.755 |
| July–September volume bias | −4.3% | −8.7% | −7.3% |
| Discharge over observed summer low weeks, m³/s (observed 0.238) | 0.290 | 0.272 | 0.207 |
| September 30 soil water, mm | 286 | 265 | 199 |

## Timing, volume and water pathways

The [mean hydrograph](results/composite.csv) shows why a single efficiency score can mislead. Over the three days before the gauge peak, 30/1 reduces mean delivery from 60.6 to 54.3 mm, closer to the observed 51.6 mm. Over the following three days, lateral input rises from 14.3 to 24.9 mm and surface input falls from 17.9 to 14.5 mm. Routed discharge rises from 36.9 to 44.1 mm, still below 69.5 mm observed. The paired improvement in post-peak bias is 10.4 percentage points (95% year-resampling range 8.0 to 13.6). The weekly volume change is only +0.09 points (−0.73 to +1.10).

Faster drainage also creates space before the next flood. Mean opening pore space is 178, 197 and 267 mm. The 30/3 profiles retain 96 mm during the average week, up from 81 mm in 30/1. Weekly delivery moves closer to the gauge in just two autumn events relative to current. October 1994 illustrates the limit. Increasing anisotropy to 30/3 raises weekly delivery from 31.8 to 38.9 mm against 181.2 mm observed. In November 1999 it reduces delivery from 217.8 to 185.9 mm against 375.3 mm observed.

## Side effects

The [annual budgets](results/annual.csv) show that 30/1 replaces 473 mm/year of surface runoff with 477 mm/year of additional lateral flow. Annual ET and soil recharge fall by just 2.0 and 2.5 mm. Spring recession moves closer to observed, with the median seven-day decline increasing from 36.7% to 40.8% against 50.0%. Mean absolute error on the observed summer low weeks falls from 0.054 to 0.041 m³/s, even though total summer volume bias worsens.

Relative to 10/1, 30/3 lowers mean soil water by 102 mm, ET by 36.9 mm/year, soil recharge by 37.2 mm/year, spring return by 29.8 mm/year and permanent deep loss by 7.4 mm/year. Plant ET accounts for nearly all of the ET change. Annual ET falls every year. Mean snow storage, soil ice and intercepted water change by less than 0.001 mm each. Mean annual discharge increases by 44.6 mm, consistent with reduced ET and permanent deep loss. The observed hydrograph alone cannot validate these internal shifts.

All 1,728 new hillslope histories completed. The re-extracted 10/1 daily tables, events and audit matched the archive byte for byte. Maximum absolute daily basin residuals were 0.0473, 0.0584 and 0.0861 m³. Inputs matched after restoring only the horizon ratios. Daily reported precipitation differed by at most 0.01765 mm on 1 January 1996, with equal full-period totals at reporting precision. Daily porosity capacity is a computed quantity. A preliminary equality check was too strict for it. The greatest difference was 0.000000006 mm on 7 December 1981 during initialization. The comparison checks against the precision of the model’s single-precision porosity and retains exact depth, field-capacity and wilting-point checks.

Review the tradeoff between improved timing and missed peaks before selecting a treatment. Preserve the Blackwood review gate. No production calibration, erosion settings or model code changed.

## What changed

Each ratio is horizontal saturated conductivity divided by vertical saturated conductivity. The 10/1 control uses 10 in upper mineral horizons and 1 below. We first changed 10 to 30, then changed 1 to 3 while keeping the upper horizons at 30. The 30/3 versus 30/1 comparison isolates the lower horizons at that upper setting. There is no 10/3 treatment to estimate an interaction.

All runs use candidate Forest `5c7f9717` and the [R12b setup](../methods.md) with two changes inherited from the Cedar depth investigation. Each horizon bottom is at 75% of the original depth, and 20% of ordinary groundwater withdrawals leave the gauged system. The old 10× zone extends through 225–307.5 mm after scaling. Material interfaces stay in place. The D6 soil grid may mix materials in a cell. The 75% initial saturation setting is independent of this depth change.

We used the historical gridMET weather without precipitation scaling, Kcb 0.80, distributed D6, eight soil sweeps per hour, frost, hourly Harder–Pomeroy with zero offset and a single-layer pack at albedo 0.50. All profiles retain survey exposure including half the rubble, unchanged mineral properties apart from the ratios, and the uniform 0.059167984260658064 mm/h lower boundary. The whole basin covers 19,258,143.32 m². The network retains 100 mm shallow capacity, a 30-day turnover and next-day overflow. Each case inherits [hill 24’s erosion settings](../../r12a/methods.md#water-experiment). This is a hydraulic comparison. Keep the sediment calibration separate.

## How to read the results

The [daily scoring code](../../r4/observations.py) rebuilds the previously selected gauge windows from the [Cedar archive](../../r0/results/daily.csv). Each full history covers 1 January 1980 through 31 December 2003. After two years of initialization there are 7,942 matched daily means through 29 September 2003, including 304 estimated values. The 50 highest eligible daily means per period (1982–1994 and 1995–2003) define nonoverlapping seven-day windows. The autumn group contains eight October and fifteen November peaks. All seven gauge days around 28 November 1995 were estimated. Its exclusion gives the 22-week unflagged comparison. All dates and scores are exploratory.

* [Event hydrographs](results/weeks.csv) report daily discharge in m³/s and daily basin depths in mm. The [event table](results/events.csv) uses m³ for obs7, sim7, obs3 and sim3. The three-day values start the day after the observed peak. Surface and lateral water are terminal hillslope exports. The channel network can store, lose and release water. These inputs do not trace individual parcels to the gauge.
* [Group statistics](results/groups.csv) use sums for volume bias. Same-day bias uses simulated discharge on the observed peak date. The timing test selects the largest simulation within one day of that date. The daily error averages absolute differences across the full week. Shape error is half the sum of absolute differences between each hydrograph’s seven daily fractions of total volume. [Paired ranges](results/paired.csv) resample 22 calendar years with replacement 10,000 times using seed 20261226. Each event belongs to its peak year. Results quantify variation across sampled years. They omit gauge, climate and soil uncertainty.
* [Process differences](results/effects.csv) and [individual windows](results/process_windows.csv) separate summed fluxes, mean daily closing stocks and changes from the previous day’s closing stock. Years or windows have equal weight in each average. Annual results cover calendar years 1982–2003. Seasonal results use 20 complete water years ending 1983–2002. Summer low weeks are the observed minimum rolling seven-day mean in July–September each year. Storage includes soil ice. Plant ET combines uptake and evaporation of intercepted plant water in [water_use](../../../../../src/continuous/uptake.rs). The reported plant term cannot isolate root uptake. Residue evaporation appears separately.
* [Scores](results/scores.csv) use identical gauge dates. The spring decline is one minus the median modeled end-to-start daily flow ratio over 191 overlapping seven-day intervals of continuously declining observed March–May flow. [Daily differences](results/differences.csv) use the full 8,766-day simulation. Flux totals use mm. Stock changes and daily discharge retain their original units. The signed channel routing term is gauge volume less surface, lateral, spring and overflow delivery. The [audit](results/audit.csv) checks the native water, channel, groundwater and sediment ledgers separately.

## Reproduction

Run from the repository root using the [project Python environment](../../../../python.md) with the analysis group. The report builds from the included tables without a model run. The browser check uses Playwright and the path to a Chromium executable in `chrome`.

```sh
A=docs/work-packages/20261229_rock_outcrop/r12b/anisotropy
PY="$PWD/.venv/bin/python"
"$PY" -B "$A/render.py"
(cd "$A" && sha256sum -c --quiet evidence.sha256)
"$PY" -B "$A/browser.py"
```

The complete experimental outputs are at `/workdir/scratch/cedar-anis-basin.45e406fc` on the Forest host. Analysis from those full histories uses the following commands. The tables retain 12 significant digits. The report stores up to nine decimal places.

```sh
export STUDY=/workdir/scratch/cedar-anis-basin.45e406fc
"$PY" -B "$A/compare.py"
"$PY" -B "$A/effects.py"
"$PY" -B "$A/render.py"
```

For new model runs use a fresh study directory and the archived 75% control. The host must have its R11 image, project inputs, local 20% network and pinned R12 executable. The control directory contains its original `hill_data.py`, `pairs.py`, `finish.sh` and checksum manifest. Check them before using the archive. The R12 converter runs locally with networking disabled. Only complete, validated hill sets enter the network. The original runs overlapped network processing of 30/1 with the hills of 30/3. The following sequential commands reproduce the same science.

```sh
set -eu
export CONTROL=/workdir/scratch/cedar-75.45e406fc
(cd "$CONTROL" && sha256sum -c --quiet evidence.sha256)
export STUDY="$(mktemp -d /workdir/scratch/cedar-anis-basin.XXXXXXXX)"
export K=docs/work-packages/20261229_rock_outcrop
export J="$K/r12" B="$K/r12b" OLD="$CONTROL"
export D=/workdir/scratch/cedar-r4.VOLm1xJg
export G=/workdir/scratch/forest-gw8.cUfVUdSA/formal/full
export L=/workdir/scratch/r11.a33d709e Z=/workdir/scratch/cedar-seep.45e406fc
export PY OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
for case_id in 10_1 30_1 30_3; do
  export X="$STUDY/$case_id" E="$STUDY/$case_id/retry"
  mkdir "$X"
  if test "$case_id" != 10_1; then
    workers=42
    if test "$case_id" = 30_3; then workers=38; fi
    "$PY" -B "$A/stage.py"
    "$PY" -Bu "$J/paired.py" "$workers" C >"$X/hills.log"
    bash "$CONTROL/finish.sh"
  fi
  "$PY" -B "$A/extract.py" hills
  "$PY" -B "$A/extract.py" network
done
"$PY" -B "$A/compare.py"
"$PY" -B "$A/effects.py"
"$PY" -B "$A/render.py"
```
