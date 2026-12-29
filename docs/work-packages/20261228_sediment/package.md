# Peak discharge and sediment delivery in forest watersheds

**28 December 2026 · Blackwood GW7a recalibrated · Hold adoption**

## Lake Tahoe follow-up

[Multiyear storage and flushing hypothesis](tahoe/README.md) · [Source inventories](tahoe/inventory.csv)

At least 971 t of hillslope material delivered in 1980–81 remained in the fitted Blackwood bed at the end of 1992. Across the February–March 1986 flood period the simulated network gained 273 t in bed and suspended storage. Test whether older deposits supply large exports in other Tahoe basins and whether the reported recent increase persists at comparable discharges.

## Blackwood event comparisons

[Event frequency, size and groundwater transmission](../20261228_groundwater/valley/valley.html) · [Evidence and recommendation](../20261228_groundwater/valley/README.md)

Use independently detected episodes as the primary comparison. The earlier fit gives 37 events against 40 observed, yet its five events above 500 t last 33–68 days. Retain daily extremes, seasonal mass and duration alongside event mass. Keep the earlier 36 date windows for diagnosis.

[Interactive streamflow and sediment calibration](fit/fit.html) · [Results and recommendations](fit/README.md) · [Replay and verification](fit/replay.md)

The best daily fit in 23 water histories uses 100 mm of shallow capacity, 30 days of turnover and full local return. On that frozen hydrology, the best of 21 channel settings captures 15 of 36 storm loads within 50–150% of observations. It delivers 4.19 times the observed load outside those storms. Retain the original channel settings for GW8.

## Earlier GW7 recession and flood source analysis

**Boundary revision** · [GW7a](../20261228_groundwater/gw7a/README.md) retains deep seepage in a terminal deep aquifer. The GW7 studies below included return at the gauge. Their sediment mass and routed water remain comparable under fixed inputs, but their combined flow and concentration scores do not apply to GW7a.

[Explore summer recession, flood sediment and bank surveys](recession/recession.html) · [Source accounting and replay](recession/README.md)

The leading 50 mm, 30-day storage case delivered twice the measured flow on the eleven matched summer low weeks. Across 13 February – 11 March 1986 it delivered 83% of gauge water and 35 t of sediment against 5,247 t suspended. Even the entire opening loose bed plus new inputs totaled only 2,425 t. The contemporaneous surveys show bank retreat alongside bed fill. Check the spring storage history and event water and sediment sources before tuning channel coefficients. Preserve the GW8 controls.

## Groundwater capacity and channel area tests

[Interactive storage and channel comparison](storage/storage.html) · [Findings and replay](storage/README.md) · [Experiment design](storage/plan.md)

At 50 mm total storage and ten days, allocation by local hill area sent 26% of shallow inflow to overflow. Using cumulative upstream area sent 79%. The best water score in the local grid still overestimated summer discharge by 37%. Increasing K downstream added just 38 t during storms. The follow-up above examines these limitations.

## First calibration with fresh recharge passes

[Interactive outlet sediment and flow comparison](outlet/outlet.html) · [Findings and replay](outlet/README.md) · [Search protocol](outlet/plan.md)

**Keep the existing R3 settings.** We regenerated all 601 hillslopes and routed 17 histories through the staged GW7 model for 1980–1992. The best setting within the prior erodibility range delivered 3,745 of 13,238 observed storm tonnes and 4,797 of 1,410 tonnes on other days. Increasing supply beyond that range nearly matched the overall mass through compensating errors. The shallow store returned about 95% of gross inflow through overflow even with zero local spring return. Check the storage footprint, flood forcing and sediment sources before further calibration. GW8 remains a separate qualification with its original settings.

## Earlier channel calibration with D10

[Interactive channel delivery calibration](calibration/delivery.html) · [Findings and replay](calibration/README.md) · [Search protocol](calibration/plan.md)

**Keep D10 unchanged.** With fixed hydrology, doubling channel erodibility and setting the high-flow settling exponent to 4 raised storm delivery from 562 to 4,708 t against 13,238 t suspended. Outside those windows the model delivered 5,382 t against 1,410 t. Fresh channel detachment increased nineteenfold. All 22 histories balanced. Check the source of that extra sediment before adopting any fit.

[Groundwater implementation sequence](../20261228_groundwater/package.md) · [Groundwater design for review](../../requirements/groundwater.md) · [HBP 3.0 producer and consumer contract](../../requirements/hbp-recharge.md) · [Watershed performance gate](../../requirements/groundwater.md#watershed-runtime-budget) · [Where baseflow enters the network](groundwater/README.md). During the 36 storm windows, total first admission divided by terminal flow was 0.25% in D10 and 27.75% in Rule. Separate return location from flow generation and the dry-channel intake decision before revising sediment parameters.

[Did spatial resolution change?](spatial/README.md) The two decks use identical channel geometry. The native routine resolves ten segments and interval R3 uses one section. Over 1982–1991 D10 supplied more hillslope sediment than native. Its channels were a net sink, while native channels were a net source. Most of the gap was already present above 821.

[Interactive Blackwood events](blackwood.html) · [Peak dates and loads](results/peaks.csv) · [Peak statistics](results/peak_summary.csv) · [Sediment budgets](results/budget.csv) · [Balance checks](results/audit.csv) · [Hydrology handoff](../20261227_subsurface_hydrology/package.md#current-handoff)

## Do lower peaks explain Blackwood’s low sediment export?

D10 produced higher routed peaks than wepp_260430 in **26 of 36 events**. It exported less sediment in **all 36**. In those 26 windows alone, D10 exported 506 t, wepp_260430 exported 1,397 t and USGS reported 9,288 t suspended. Lower outlet peaks cannot explain the general pattern. The duration of high flow, local shear, particle sizes and sediment supply still matter.

| Blackwood outlet statistic, m³/s | USGS | wepp_260430 | D10 | D25 | D25 survey rule |
|---|---:|---:|---:|---:|---:|
| Median of 36 routed peaks | — | 5.15 | 7.26 | 6.36 | 4.62 |
| Mean of 36 routed peaks | — | 17.71 | 13.31 | 11.06 | 8.53 |
| Mean with October 1982 omitted | — | 11.07 | 12.18 | 10.22 | 7.78 |
| Mean of 36 maximum daily means | 6.84 | 5.20 | 5.87 | 6.05 | 5.22 |
| Mean absolute error of maximum daily means | — | 2.93 | 2.72 | 2.72 | 3.01 |
| Mean absolute error of peaks in eight windows with a measured annual maximum | — | 6.83 | 6.36 | 6.22 | 7.87 |

The median of the 36 individual D10/native peak ratios is 1.79. The two routed maxima occurred on the same date only 13 times. A window may cover several storms. Both models overshot the entire observed water-year maximum of 19.45 m³/s on **25 October 1982**. The native peak of 250.30 m³/s and D10 peak of 52.63 m³/s dominate the mean comparison. Keep this window in the baseline. The omission above shows its influence. None of the [known native peak flags](../20261223_blackwood_diagnosis/lateral/availability/peak-flags-F25.csv) overlaps these windows. Both series pass the [600 s consistency check](../20261222_s8_blackwood/paired.md#fortran-outlet-peak-warning) on the 282 selected days. This check cannot validate the hydrograph shape.

**February and March 1986 tell different stories.** In window 22, D10 peaked at 61.99 m³/s versus 50.56 for native and exported 90.29 t versus 173.17. In window 23, USGS recorded 46.44 m³/s on March 8. D10 peaked at 24.75 on March 7 and native at 56.49 on March 10. On March 8 itself their reported maxima were 21.41 and 32.82. Neither captured the observed crest on its date. Window 26 is a useful control. D10 reproduced 99.2% of the measured water volume and a maximum daily mean of 8.60 versus 8.83 m³/s, yet exported just 32.02 t against 625.14 t suspended.

## How much sediment could the model deliver?

[Window scores](results/scores.csv) · [Event budgets](results/events.csv) · [Calendar totals](results/years.csv) · [Reach storage](results/storage.csv)

| Blackwood sediment, metric tonnes | All 3,925 days | 36 windows | Other days |
|---|---:|---:|---:|
| USGS suspended load | 14,647.4 | 13,237.6 | 1,409.7 |
| Historical wepp_260430 total export | 5,468.6 | 1,700.0 | 3,768.6 |
| D10 total export | 979.0 | 562.4 | 416.5 |
| Previous distributed P10 | 917.4 | 523.2 | 394.1 |
| Standard S10 | 928.0 | 528.8 | 399.2 |
| D25 | 893.9 | 486.9 | 407.0 |
| D25 survey rule | 837.4 | 365.8 | 471.6 |

D10 delivered 90.4% of observed water and 4.25% of suspended load in the events. Its mass per volume was 4.68 versus 99.51 mg/L, each computed from summed mass and water. These are bulk ratios. In the 14 windows with at least as much modeled water as measured, D10 delivered 119.4% of measured water and 12.1% of reported mass. Only June 3–5, 1984 fell within the inherited 50–150% load band. The other 35 fell below it.

Across the continuous record, **2,716.26 t** arrived from hillslopes and **1,400.79 t** came from fresh channel detachment. Loose bed storage rose by 3,138.10 t and suspended stock declined by 0.012 t. Export was 978.96 t. The network opened in January 1982 with 3,301.56 t of loose bed and 0.012 t suspended. Even emptying both stores and exporting every tonne of new input gives **7,418.62 t, or 50.6%** of measured suspended load. This bound holds only with the same fresh inputs. [R3 pickup consumes erosion allowance](../../usersum/channel-parameterization.md), so changing pickup can also change fresh detachment. Gross remobilization recycles grains. Adding it to new sources would double count mass.

Reach 821 gained 770.78 t, 24.6% of net network accumulation. It had the largest gain in both February and March 1986. The outlet reach gained only 0.33 t across the record. The ten largest gains together account for 1,858 of 3,412 t of positive reach changes. Other reaches lost 274 t. These are changes between endpoint inventories. They cannot identify the original source of stored grains.

## Cedar is a sensitivity check

Use the [D7b control and contrasts](../20261227_subsurface_hydrology/d7b/factorial/README.md) for the 21 complete calendar years 1982–2002. Control A exported 637 t. Holding the bedrock multiplier at 0.125, increasing the anisotropy ratio from 10 (C) to 25 (G) reduced water volume just 0.021% but reduced hillslope supply from 1,030 to 652 t and outlet mass from 736 to 534 t (−27.4%). The D7 archive supplies gauge discharge at USGS 14139700. Sediment skill remains unscored. Keep A and its original map multiplier 0.25. All three use 0.12/day recession, Kcb 0.80 and gridMET ×1.00. The two seven-day entries in the budget center on the listed dates.

## Study design and checks

- Use the [D7a histories](../20261227_subsurface_hydrology/d7a/methods.md) and [D7b rule](../20261227_subsurface_hydrology/d7b/methods.md). D10 was selected on discharge. D10 and D25 use distributed D6, anisotropy 10 or 25 where active, hourly Harder–Pomeroy with snowpack, frost and the archived bottom boundary. Rule applies direct survey conductivity and a 0.10 mm/h fallback to D25. S10 uses standard hydrology. These and Cedar use Forest-RS ae3db413. P10 uses dc39d2d6 with the shared refreezing repair. [Historical F](../20261223_blackwood_diagnosis/calibrated/methods.md) is wepp_260430 dac3c950, threshold snow, ratio 25. Blackwood retains Daymet ×1.20, Kcb 0.95 and 0.04/day recession. Multiple settings differ between F and D10. No attribution to one code change follows.
- Follow all histories from January 1980 through December 2025 for Blackwood (601 hills, 315 reaches, outlet 916) or December 2003 for Cedar (864 hills, 371 reaches, outlet 1235). Check every channel file for erodibility 1e−6 and critical shear 19 Pa at Blackwood or 140 Pa at Cedar. Compare the stored water hashes and daily discharge to D7. Cross-check the watershed event file against channel water, reported peak and sediment budgets.
- Use [USGS 10336660](../20261222_s8_blackwood/package.md) daily means and suspended load 80155 (907.18474 kg per short ton), January 1, 1982 through September 29, 1992 inclusive. Preserve zeros and estimated flows. Use the [existing windows](../20261214_blackwood_negative_sediment/windows.csv) unchanged. Compare modeled **total** export with observed **suspended** load. Observations exclude bedload and carry sampling uncertainty. The [modeled area](../20261222_s8_blackwood/paired.md) is 8.12% smaller than the gauge area. Apply no correction. Do not fill later missing loads with zeros.
- Within each window take each model’s largest reported outlet peak and, separately, the maximum of daily volume divided by 86,400 seconds. The [annual peak series](../20261222_s8_blackwood/peaks.csv) supplies instantaneous observations in eight windows only. Use recorded dates since times are unavailable for these years. Blank cells indicate no matching observation. Neither the date nor the magnitude of a maximum daily mean substitutes for an instantaneous measurement.
- For each of 36,219,708 Rust reach-days check closing loose mass against opening mass plus deposition minus release. Sum the observed changes in modeled bed inventories independently of the network budget. Check hillslope input plus fresh detachment minus outlet export against bed and suspension changes. The largest absolute daily network difference was 1.45 × 10⁻⁷ kg. The largest absolute accumulated difference was 2.51 × 10⁻⁵ kg. The class error comes from the solver. Independent source tracking, class closure and remaining substrate still need verification. Mass conservation alone cannot qualify sediment behavior.

## Reproduction

Use the [project environment](../../python.md) from the repository root. These commands read local archives without executing a model. The [audit](results/audit.csv) includes SHA-256 digests. The [native daily file](../20261227_subsurface_hydrology/d7a/scores.py) is pinned separately. The standalone report rebuilds from the committed CSV alone.

```sh
study=docs/work-packages/20261228_sediment
blackwood=/workdir/scratch/forest-d7a.ice44
boundary=/workdir/scratch/forest-d7b-83519a07
cedar=/workdir/scratch/cedar-d7b-152c3893
native=/workdir/blackwood-three-TOsLHmyQ/260430/daily.csv
out=$(mktemp -d)
.venv/bin/python -B "$study/baseline.py" "$blackwood" "$boundary" "$cedar" "$out"
.venv/bin/python -B "$study/peaks.py" "$blackwood" "$boundary" "$native" "$out"
diff -rq "$study/results" "$out"
.venv/bin/python -B "$study/report.py"
```

## Follow-up on groundwater and sediment sources

[GW1 results and source traces](../20261228_groundwater/gw01/README.md) · [Interactive comparison](../20261228_groundwater/return.html)

The 739 and 759 traces distinguish pickup, new erosion, settling and rejection on accepted intervals. Restoring spatially varying slopes changed local exchange more than equal subdivision in the selected D10 cases. K2power4 changed both incoming loads and preceding stocks. Neither experiment identifies the actual source mix at the gauge. GW1 also checked the October 1982 flood against the water-year maximum and examined a finer elevation grid at 821.

Retain the original R3 parameters and geometry. Seek independent channel grade and sediment source evidence before revising them. Keep the [deferred recovery study](../../backlog/20261222-sediment-recovery.md) separate.
