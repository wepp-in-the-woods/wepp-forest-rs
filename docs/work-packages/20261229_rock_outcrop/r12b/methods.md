# How to reproduce the Cedar mean conductivity experiment

30 December 2026 · [Interactive comparison](cedar-boundary.html) · [Findings](README.md) · [Campaign](../package.md)

## Controlled histories

The [R12a experiment](../r12a/methods.md) changed two things at once. Reinstating the project's lower boundary changed both average conductivity and the differences between hills. Here we run a single new history U, with the map replaced by its watershed mean. We keep the existing R12 C and R12a H histories intact.

| Code | Conductivity at the bottom of each OFE | Origin |
| --- | --- | --- |
| C | Uniform 0.10 mm/h | [Continental soil recipe](../r12/README.md) |
| U | Uniform 0.059167984260658064 mm/h | New comparison |
| H | One value per hill, 0.000025–0.125 mm/h | [Cedar project override](../r12a/README.md) |

The individual H values come from the project's bedrock raster with the project's 0.25 multiplier. The [D7b study](../../20261227_subsurface_hydrology/d7b/README.md#cedar-creek) traces the previous assignments. For hill area A and prescribed bottom conductivity K, U uses Σ(A K) / ΣA over all hills. It uses the model areas before rounding the map for display. The 192,583 original 10 m hill pixels support the [map](../r0/results/pixels.csv.gz). The modeled hills cover 19,258,143.32 m². The analysis uses modeled areas for all depth conversions.

[Preparation](prepare.py) starts with the R12 deck checks and verifies the H soils against the original mapped recipe, including the documented hill 24 override. It changes only bottom conductivity on the 1,904 overland flow elements (OFEs). [Independent checks](cohort.py) compare every prepared U and H soil object, hash management, weather, slope, control and support files, match OFE order, calendar dates and areas, and reconcile hillslope volume with basin depth. See [deck identities](results/decks.csv).

All runs used candidate Forest `5c7f9717`, distributed D6 hydrology, eight soil intervals per hour, the historical gridMET forcing ×1.00, unchanged vegetation with Kcb 0.80, frost, hourly Harder–Pomeroy at zero offset, and the single-layer snowpack with albedo 0.50. The initial soil saturation fraction is 0.75. All 371 reaches use the archived network with 100 mm shallow storage, 30-day turnover, full local return, next-day overflow and zero deep loss. The [router](../r12/route.py) checks the original network input hashes. No sediment parameters were fitted. H and U share the [hill 24 erosion exception](../r12a/methods.md#water-experiment). C retains its original erosion settings there. Previous erosion-only checks reproduced its hydraulic outputs under the tested alternatives. Treat the new comparison as a water experiment.

## What equal conductivity means

The [hillslope calculation](../../../../src/continuous/driver.rs) computes drainage over the mineral part of each OFE. The [bottom boundary](../../../../src/continuous/soil.rs) uses thickness-weighted resistances for the last soil cell and the 10 m restrictive layer. With positive conductivities, the contact conductivity is

```text
Kcontact = (zsoil + zbed) / (zsoil / Ksoil + zbed / Kbed).
```

The lower contact limits vertical flux. The rate also depends on mobile water, a 24-hour drainage time for the bottom cell, frost and the [simultaneous lateral loss](../../../../src/continuous/d6.rs). Recharge enters groundwater and can return later through springs. Direct and lateral water enter the channel network. Internal OFE transfers never count as extra stream delivery.

Of the modeled area, 17,394,863 m² have mineral soil. The input K averaged over that area is 0.060790 mm/h for H. For the [nominal depth calculation](results/weights.csv) multiply each OFE's prescribed K by its mineral area and by the mean 8,765.45 hours per evaluation year. Divide the sum by total modeled area. The result is 481.30 mm/year for H and 468.45 for U. The difference of 12.84 mm/year is a geometric diagnostic under a continuous unit gradient. It is neither a model correction nor an upper bound on actual percolation. We compare the actual recharge directly. This experiment retains the correlation between rock cover, weather, terrain, soil properties and the conductivity map. It cannot isolate placement from spatial variability alone.

The [group totals](results/groups.csv) split the 431 hills below the basin mean from the 433 above it. Group means use the group's area. Contributions to the difference divide the corresponding volume by the whole watershed area. Their sum recovers H minus U. Autumn delivery is the sum of terminal surface and lateral export over all 23 selected weeks. [Event contributions](results/contributors.csv) also retain the stock at the end of the day before each window began. These are simulated sources at the foot of hillslopes. They are not individually traced through channel routing.

## Observation and uncertainty checks

We initialize on 1 January 1980 and simulate continuously through 31 December 2003. The 22 annual budgets cover 1982–2003 inclusive. The gauge comparison uses [USGS 14139700](../r0/results/daily.csv) from 1 January 1982 through 29 September 2003. There are 7,942 daily means, including 304 estimated. We repeat discharge scoring without estimates. Monthly means use only the common dates. Low weeks use the model on the dates of each year's lowest observed consecutive seven-day mean in July–September.

The [low-week table](results/low.csv) includes observed and simulated mean discharge (obs and sim in m³/s), simulated mean snow water equivalent (swe in mm), and water fluxes in mm/day over the modeled area. The dry subset requires zero modeled precipitation and zero snow water equivalent throughout the week. The same eight weeks qualify in every run. None of the 22 selected weeks includes an estimated gauge value. Comparing spring input with gauge volume is a diagnostic of supply. It provides no direct source attribution after routing.

The [archived scoring rules](../r4/observations.py) select the 50 largest nonoverlapping observed weeks in each of 1982–1994 and 1995–2003. October and November account for 23 of those 100 peaks. One autumn window contains estimated observations. A peak-day comparison uses daily mean discharge on the gauge peak date. A miss means the largest daily simulation within one day of the observed peak is below half the observed daily peak. Recession covers the three subsequent days. Divide the difference in summed volumes by the corresponding sum of observations for signed bias. Differences in percent bias are reported in percentage points.

[Paired comparisons](compare.py) count improvements in absolute volume error and daily hydrograph mean absolute error separately. Deleting each peak year in turn checks whether any single year determines the sign. [Year resampling](uncertainty.py) uses the D7b convention of 10,000 calendar-year draws with replacement and seed 20261226. All three models share the same draws. The final observation year remains partial and each flood stays with its center year. We recompute volume ratios from totals and report the 2.5th and 97.5th percentiles of the paired changes. These descriptive ranges do not propagate measurement error, temporal dependence across years or uncertainty in the hydrogeology. No independent validation basin is involved.

[Full history changes](results/changes.csv) include the day of greatest absolute change and the signed difference for each quantity. Totals are given for fluxes in mm. Q is daily mean m³/s. Storage, snow water equivalent and porosity capacity are stocks in mm. [Daily water](results/daily.csv.gz) uses the same units. The [winter arrivals](results/arrivals.csv) identify any change in daily rain allocation between H and U despite identical climate inputs. We verify these against basin differences. The [existing audit](../r12/score.py) checks all hill passes, recharge projection and channel, aquifer, water and sediment balances. We independently verify changes in shallow storage plus queued overflow using the daily inputs and withdrawals.

## Execution and closure

The new U run used 42 hillslope workers and 10 routing threads. The [network receipt](results/run.json) records wall seconds, user seconds, system seconds and peak KiB in that order. Routing took 244.28 s elapsed, 1,772.14 CPU seconds and 771,604 KiB peak resident memory. The [audit](results/audit.csv) covers 8,766 days and 3,252,186 reach-days. The largest absolute daily network water residual was 0.0532 m³. The signed cumulative residual was −3.39 m³ on 1.378 billion m³ of gauge discharge. Deep loss was zero.

The identical climate files produced a small difference in how winter processing assigned precipitation to dates. The 48 affected OFE-days span 19 hills. The largest absolute watershed difference was 0.01571 mm on 1 January 1996. The full-history totals agree at reported basin precision. The [affected records](results/arrivals.csv) include the previous day’s reported frozen water (frozwt, mm).

## Commands

From the repository root, use the [project Python environment](../../../python.md). The standalone report can be rebuilt from the published tables and the R0 grid without running the model.

```bash
export K=docs/work-packages/20261229_rock_outcrop PY="$PWD/.venv/bin/python"
export J="$K/r12" H="$K/r12a" B="$K/r12b"
(cd "$B" && sha256sum --quiet -c evidence.sha256)
"$PY" -B "$B/report.py"
```

A full run requires the archived Cedar projects, the private R11 image and the pinned R12 binaries on the Forest development host. Start with an empty scratch directory. The R12 scripts use their original C slot inside this directory only. The output tables label the new experiment U. No existing project receives new model outputs.

```bash
set -eu
for folder in "$K/r0" "$J" "$H"; do (cd "$folder" && sha256sum --quiet -c evidence.sha256); done
export PREV=/workdir/scratch/r12.c8efe272
export MAP=/workdir/scratch/cedar-hydraulic.78de7532
export D=/workdir/scratch/cedar-r4.VOLm1xJg
export G=/workdir/scratch/forest-gw8.cUfVUdSA/formal/full
export L=/workdir/scratch/r11.a33d709e
export X="$(mktemp -d /workdir/scratch/r12b.XXXXXXXX)"
export E="$X/retry" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
bash "$B/run.sh"
"$PY" -B "$B/cohort.py"
"$PY" -B "$B/compare.py"
"$PY" -B "$B/report.py"
```

[Browser checks](browser.py) accept a Playwright-compatible Chromium path, the standalone file and the report URL under the site prefix. They check the map and its keyboard alternative, exported hills and flood data, observation subsets, sliders and local links at desktop and mobile widths.
