# R2 · Exposed rock and the fate of lateral water

29 December 2026 · [Interactive report](transfers.html) · [Rock outcrop campaign](../package.md) · [R1 spatial assignment](../r1/README.md) · [R0 observations](../r0/README.md#control-histories)

**Decision for review.** Carry fractional exposure as the primary geology for R3. Let the remaining soil receive lateral water (D0). Keep full interception at the selected contacts (D1) as a sensitivity. A map-unit percentage tells us little about the depth or position of a barrier. Using it to force lateral flow to the surface can even reduce autumn flood delivery. Keep C as a soil-free endpoint and M as the soil substitution control. Hold vegetation fixed.

## Results

Each history starts on 1 January 1980 and runs through 31 December 2003. Use 1982–2003 for mean years. Sum the same 23 nonoverlapping October and November weeks as R0. Each week spans three days on either side of an observed daily peak at USGS 14139700. Seven days across the weeks have estimated observations. The October 1994 and November 1999 weeks contain none.

The [68 transition hills](results/groups.csv) cover 240.85 ha or 12.51% of modeled Cedar. Values below are millimeters over those hills weighted by area. Delivery is surface plus lateral export at the last overland flow element (OFE). Groundwater recharge is separate. A denotes the historical assignment from R1. B assigns the leading survey map unit to each OFE using the earlier hydraulic rules. All comparisons below start from B.

| Run | Annual surface | Annual lateral | Annual recharge | Annual ET | Pore capacity | September soil water | 23-week delivery | Change from B |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| B · Spatial | 1,514.71 | 1,181.68 | 331.26 | 687.82 | 999.27 | 509.50 | 2,819.39 | 0 |
| C · Whole rock | 1,554.55 | 1,178.14 | 309.34 | 673.44 | 968.07 | 489.99 | 2,871.64 | +52.24 |
| M · Proxy soil | 1,479.58 | 1,217.02 | 331.07 | 687.85 | 1,019.07 | 523.18 | 2,780.47 | −38.93 |
| D0 · Fractional | 1,712.94 | 1,072.98 | 285.25 | 644.16 | 873.89 | 450.36 | 3,142.31 | +322.92 |
| D1 · Intercept | 1,806.38 | 980.27 | 284.58 | 644.22 | 873.89 | 409.16 | 2,829.92 | +10.52 |

**Annual delivery obscures a seasonal difference.** D1 gains 93.44 mm/year of surface runoff over D0 while losing 92.70 mm/year of lateral flow. The sum changes by just 0.74 mm/year. Both cases have the same capacity. D1 begins the flood weeks with 33.37 mm less soil water on average. Summed over the weeks, soil storage rises 2,053.25 mm in D1 and 1,742.01 mm in D0. That extra 311.24 mm stored accounts for nearly the 312.39 mm reduction in flood delivery. Gross intake includes water that infiltrates after an earlier release. Adding it to precipitation would count internal transfers twice.

D0 increases cumulative delivery on all 68 hills and in 22 weeks relative to B. D1 increases delivery on 30 hills and decreases it on 38. D1 falls below D0 in 20 weeks and on all 68 hills over the combined weeks. Group the [entry list](../r1/results/contacts.csv) by hill and flag any terminal contact. The area-weighted D1 minus D0 difference is −467.94 mm for those 13 hills and −268.00 mm for the other 55. Terrain, material and area vary between the groups. Giving hills equal weight changes the respective D0 and D1 increments from +322.92 and +10.52 to +307.48 and +0.72 mm. The 64 majority hills give +311.90 and +13.83 mm by area. The four plurality hills give +403.53 and −13.68 mm. The 33 zero-exposure controls reuse identical inputs. Hill 1 remains a separate diagnostic.

| Week | Observed outlet | Routed GW8 | B | C | M | D0 | D1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 24–30 Oct 1994 | 181.24 | 25.02 | 19.37 | 28.85 | 18.59 | 45.44 | 47.65 |
| 22–28 Nov 1999 | 375.28 | 137.16 | 203.65 | 207.56 | 200.22 | 232.57 | 195.80 |

The first two columns are basin depths from [R0](../r0/results/events.csv). The other five are unrouted depths on the 68 hills. Spread their cumulative D0 and D1 changes over the full 19,258,143.32 m² basin and the differences become +40.39 and +1.32 mm before routing. The prior signed outlet deficit is about 1,882 mm. This comparison gives scale only. The remaining hills, groundwater delay and stream network have yet to be evaluated. No gauge improvement can be inferred from this subset.

### How contact location changes the result

On hill 149 the receiver is the final OFE. All 1,126.57 m³ diverted during November 1999 entered the channel boundary in that week. Yet D1 starts 39.56 mm drier and delivers only 125.47 mm overall against 162.06 mm in D0. Counting the diverted volume as an addition to the baseline would reverse the inference. On hill 793, OFE 2 has three downstream neighbors. Of 460.11 m³ diverted, 115.56 reached the toe, 333.83 infiltrated, 7.21 remained on the surface and 3.51 were in transit. Over the next week another 5.18 m³ reached the toe. In October 1994 the entire 116.54 m³ on 793 infiltrated by day 14. Even on hill 790 with two selected contacts, delivery fractions differed between weeks (21.1% and 61.5% at day seven). These are modeled pathways. No field observations locate individual rock patches.

[Tagged releases](results/pulses.csv) distinguish local rock runoff, intercepted lateral flow and ordinary soil return in C, D0 and D1. Hill 396 is a plurality example without a C treatment. Tags start at OFE toes during the first seven days. Trace for 14 days, mix through the existing mobile and retained surface-water exchanges, and stop at first intake. Count terminal releases immediately. Include releases still queued across midnight and retained water. A subsequent release starts a new transfer. The largest absolute per-OFE closure residual is 4.17 × 10⁻¹² m³. Roundoff can give a tiny signed queue residual.

[Fixed-opening exchanges](results/forks.csv) replay all 168 hours of each week for five D0 receivers, one receiver at a time. Admit the actual inflow or omit it while holding the same starting profile and local intake. For the resurfacing alternative credit the omitted volume in full to surface return. Sum the immediate changes in closing liquid, basal and lateral export before redistribution and ET. These reset every hour. For example, admitting 460.11 m³ at hill 793 adds 458.37 m³ to the sum of hourly closing stocks and 1.74 m³ to lateral departure. Maximum hourly discrepancy is 2.07 × 10⁻¹¹ m³. Only the continuous histories propagate earlier changes to later intake.

### What remains uncertain

- M alone lowers annual hill sediment from 24.68 to 14.20 tonnes with a 0.21 mm change in annual delivery. C yields 11.59, D0 12.15 and D1 15.14 tonnes. Different material properties, where water enters the surface and the amount of erodible area all matter. Compare armor at fixed geology in R3. Preserve the separate proxy control.
- D0 lowers September storage by 59.13 mm and annual ET by 43.66 mm against B. D1 lowers September storage by 100.33 mm. Qualify summer consequences alongside floods before choosing a mechanism. The assumption that all local net water on exposed rock reaches the toe excludes fracture leakage, local detention and infiltration between rock patches.
- All daily canopy cover and closing SWE values matched B. [Daily liquid differences](results/release.csv) include 35 unequal floating-point records. Twenty differ by 6.91–12.05 mm in ten paired shifts around 31 December 1995 on hills 752, 769, 792 and 796. At 769 OFE 2, D1 has residual soil ice and releases 33.147 then 14.753 mm against B’s 45.2 then 2.7 mm. The winter storm clock can carry rain across midnight when frost activates winter processing. The shifts cancel by 1 January and none overlaps a selected week. The input weather and snow equations remain unchanged.


## Scratch method and controls

Use the [R1 cohort](../r1/results/ofes.csv) and [entry list](../r1/results/contacts.csv) without reselection. Keep the GW8 Map hillslope generator at `babcf255` with gridMET ×1.00, distributed D6, eight soil intervals per hour, hourly Harder–Pomeroy with zero offset, the hourly pack, albedo 0.5, frost on soil, Kcb 0.80, initial saturation 0.75, existing anisotropy and OFE bottom K. The archived GW8 router was `831319f3`. The research executable runs the existing hourly hillslope and sediment calculation with [scratch changes](solver.patch). No production files or calibration settings changed.

1. **C** removes the invented 1,520 mm soil over the surface R horizon wherever map unit 61829 leads (14 OFEs on nine hills). That unit is only 55% rock by survey composition. A fully exposed OFE tests the boundary condition. It has no active mineral cell, storage, root withdrawal or soil frost. The sweep diverts incoming lateral volume before depth overlap. The old profile remains as a compatibility object for the deck reader, vegetation and descriptive output. Its layer fields do not represent actual mineral volume.
2. **M** replaces those 14 profiles with the project's Aschoff profile from 61825 while retaining basal K and management. Aschoff at 4% is the largest named soil series in [61829](../r0/results/components.csv). The 30% rubble component has no independently identified substitute. Applying a neighboring Aschoff profile to the entire remainder is an explicit approximation. It also changes hydraulic, optical and erosion properties together.
3. **D0** uses mineral share `f = 1 − mapped_rock` from the pixel-weighted survey mixture on each OFE. This affects 259 OFEs across the cohort. The mineral area is `f A`. Convert the soil intake depth on the full footprint to mineral depth by dividing by `f`. Multiply soil stocks, uptake and drainage depths by `f` exactly once on return. Receiving cells credit donor volumes over the receiving mineral area. The original K-based soil layers and their basal conductivities stay in force wherever soil remains.
4. **D1** keeps D0 geometry and diverts all lateral inflow at the 71 selected receiving OFEs. Local soil can still drain. Elsewhere the usual depth overlap remains. C and D1 credit a diverted volume once, at hour close, through the existing return path. The next OFE can accept it during the next hour, including across midnight. A terminal release goes directly to the hill outlet. There is no additional pond or blocked stock.
5. Vegetation and interception span the full footprint. After interception, the mineral share uses the original surface wave with footprint-scaled conductivity, suction, depression depth and available room. The rock share of local liquid bypasses the wave as clean return water. Incoming surface water travels on the common wave and can infiltrate on remaining soil. This shortcut mixes surface arrivals at OFE scale. No new routing domain resolves individual rock patches.
6. Scale interrill and rill erodibility by mineral share. A zero rill coefficient failed parameter validation on hill 793, OFE 3, day one, minute 60. For zero soil use the existing no-rill branch in erosion parameter evaluation only. No thermal freezing is imposed. Incoming sediment may pass or deposit. Each interval checks sources and five classes against deposited plus surviving material. HBP 3.0 keeps basal recharge separate, with no hill groundwater routing. **Do not route the scratch passes.** The ordinary layer metadata lacks fractional and empty-soil semantics. Use the volume ledgers here.

### Checks and operating cost

- [Analytical plane](plane.rs) first. The exact one-hour loss is 4(1 − exp(−0.4)) m³ from 200 m², split 3:1. The donor loses 0.989040 m³ laterally and 0.329680 vertically. Test full credit on 50 and 37.5 m², interception, and zero cells. Add 10 mm on 50 m² for the terminal rock pulse of 1.489040 m³. A 100 m² receiver admits 0, 0.5 or all of it with zero, 5 or 50 mm of available space. This last test prescribes frozen and thawed room. The coupled histories exercise actual frost. The first four [plane rows](results/plane.csv) give lateral, basal, credited and diverted volumes. The last three give supply, intake and remaining volumes.
- [Checks](results/checks.csv) cover 510 arm–hill pairs. Exact soil and fraction inputs within each hill permit 253 reuses. Every B pass matches the R1 HBP digest. The 11 extra [tracer](trace.patch) histories match their untagged HBP, daily OFE and terminal binaries byte for byte. The peak daily hill residual was 4.18 × 10⁻¹⁰ m³, with maximum absolute cumulative drift 1.19 × 10⁻⁷ m³. Peak mineral residual excluding rock supply was 5.09 × 10⁻¹¹ m³. During the detailed weeks the largest cell discrepancy was 2.15 × 10⁻¹² m³ and lateral receipt error at most 2.85 × 10⁻¹⁴ m³. HBP surface/lateral rounding reached 0.0000272 mm. Basal volume matched exactly. Maximum daily completed sediment discrepancy was 1.14 × 10⁻¹² kg. Full-history net pending mass was within 1.02 × 10⁻¹¹ kg.
- Early C trials recovered mineral withdrawal by subtracting interception. At hill 143, OFE 5, day 189 of 1980 this left 1.06 × 10⁻¹⁵ m³ on a soil-free day. The final patch asserts the interception identity and sets its mineral withdrawal to zero. All nine C histories and three corresponding tracer histories used this correction. It affects only the empty-soil ledger. Other arms ran the identical positive-soil path before that edit. The [binary hashes](builds.sha256) distinguish both builds.
- [Per-process costs](results/cost.csv) were recorded during concurrent diagnostic runs. Across the same 68 hills B, D0 and D1 totaled 8,407, 9,297 and 12,252 CPU seconds, respectively. Summed wall seconds were 8,735, 9,652 and 12,691. Maximum worker RSS was 57.8, 51.1 and 55.3 MiB. On wet hill 790, wall / CPU seconds were 268 / 253, 219 / 205 and 379 / 357. Diagnostics include source and cell checks. The observed D1 cost warrants a matched production benchmark before adoption. These sums are worker time, not campaign elapsed time.

## Reading the data

- [Cases](results/cases.csv) record areas (m²), input hashes and exclusions by run. [Means](results/means.csv) give annual fluxes, September total soil water, mean SWE, mean soil ice, days with soil ice over 22 years, mineral fraction and mean surface thaw storage (`ponded`). Capacity uses R1 profile saturation depths scaled by mineral area, with the archived 61825 capacity on the proxy. [Groups](results/groups.csv) include pooled and equal-hill contrasts. [Extremes](results/extremes.csv) give the largest absolute daily differences and full 1980–2003 totals in m³ or kg, including initialization.
- [Weeks](results/events.csv.gz) and [daily details](results/days.csv.gz) give water in mm over whole hills and sediment in kg. Peak is maximum daily surface export. [OFE budgets](results/ofes.csv.gz) use mm over each OFE. `rock` is local release, `cut` diverted lateral, `pore` ordinary soil return. `generated` adds these to gross surface excess. `reinfil` measures moving water taken up by the wave regardless of origin. `start` or `opening` is the soil stock entering drainage after the day's frost update. Closing stock includes wilting-point water and ice. The native external balance also includes snow, plant carry, frost, surface stores and transfers.
- [Hourly OFEs](results/hours.csv.gz) give meters over the full OFE on the four traced hills. `net` is local post-interception supply and `returned` is the return portion of surface arrivals. [Cells](results/cells.csv.gz) use meters over the mineral share. Zero-based `h` and `layer` index model hours and soil cells. `rain` is accepted mineral intake, `credit` lateral receipt and `percolation` the flux to the next cell or base. Stocks bracket the eight drainage steps before closing adjustments. Report ledgers multiply depths by their respective areas and display m³. Computations use full precision before rounding tables to 12 significant digits and embedded cell volumes to eight decimal places.

## Reproduction

From the repository root use the [project Python](../../../python.md). The recorded environment used Python 3.12.3, pandas 3.1.2, NumPy 2.6.0, Rust 1.92.0 and Playwright 1.66.1. The report embeds its data, styling and code. A modern browser with gzip stream support can open the downloaded file offline.

```sh
D=docs/work-packages/20261229_rock_outcrop/r2
PY=$PWD/.venv/bin/python
R=$(mktemp -d /workdir/scratch/cedar-r2.XXXXXXXX)
uv pip install --python "$PY" --target "$R/lib" numpy==2.6.0 rasterio==1.5.2 playwright==1.66.1
export PYTHONPATH="$R/lib"
for path in "$D"/../{r0,r1}/results "$D/results"; do
  (cd "$path" && sha256sum --quiet -c outputs.sha256)
done
(cd "$D" && sha256sum --quiet -c evidence.sha256)
"$PY" -B "$D/report.py" "$D/results" "$R/transfers.html"
cmp "$D/transfers.html" "$R/transfers.html"
```

For a manual full replay use the original archives with [R1 inputs](../r1/results/history.sha256). Use fresh directories. Verify staged cases before starting the long runs. The original trials used up to 39 primary workers and separate proxy and tracing batches. The combined command below schedules each unique input once. Worker count only controls subprocess concurrency.

```sh
I=/workdir/scratch/forest-gw8.cUfVUdSA
C=/wc1/runs/wa/warming-championship
mkdir "$R"/{code,experiment,traces,results}
"$PY" -B "$D/../r1/replay.py" "$I" "$C" "$R/r1" stage
cmp "$R/r1/results/history.sha256" "$D/../r1/results/history.sha256"
"$PY" -B "$D/run.py" "$R/experiment" stage "$R/r1/decks" "$C"
cmp "$D/results/cases.csv" "$R/experiment/results/cases.csv"
git archive babcf255 Cargo.toml Cargo.lock src third_party examples | tar -x -C "$R/code"
patch -d "$R/code" -p1 < "$D/solver.patch"
bash "$D/plane.sh" "$R/code" > "$R/results/plane.csv"
cmp "$D/results/plane.csv" "$R/results/plane.csv"
(cd "$R/code" && cargo build --release --locked)
cp "$R/code/target/release/wepp-forest-rs" "$R/experiment/solver"
"$PY" -B "$D/run.py" "$R/experiment" 39
patch -d "$R/code" -p1 < "$D/trace.patch"
(cd "$R/code" && cargo build --release --locked)
cp "$R/code/target/release/wepp-forest-rs" "$R/traces/solver"
"$PY" -B "$D/tagged.py" "$R/traces"
"$PY" -B "$D/summarize.py" "$R" "$R/results"
"$PY" -B "$D/timing.py" "$R/experiment" "$R/results"
(cd "$R/results" && sha256sum --quiet -c "$OLDPWD/$D/results/outputs.sha256")
```

The output manifest excludes machine-dependent costs. A second reduction reproduced all 15 tables including the recorded costs. The [browser check](browser.py) takes a Chromium executable, the standalone HTML path and optionally the local Pages URL. It exercises keyboard selection, plots, cross-links, controls and downloads at 1,300 and 390 pixels. Stop for review before R3.
