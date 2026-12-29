# Blackwood Creek outlet calibration with groundwater return

28 December 2026 · [Interactive comparison](outlet.html) · [Sediment study](../package.md) · [Protocol](plan.md) · [Trial settings](grid.csv)

**Keep the original channel parameters.** Changing channel settings increased export, but none of the 15 settings on the selected water history delivered enough sediment during storms. Raising erodibility until the whole-record mass looked reasonable concealed large errors in opposite directions.

## How much did calibration recover?

All masses are metric tonnes. The first three groundwater cases selected one water history. Fourteen more runs varied channel sediment on that history. Historical rows are context only.

| Run | Joint load error ↓ | Hits / 36 | Storms | Other days | All days | Two 1986 floods |
|---|---:|---:|---:|---:|---:|---:|
| USGS suspended | — | — | 13,238 | 1,410 | 14,647 | 5,228 |
| wepp_260430 | 1.544 | 6 | 1,700 | 3,769 | 5,469 | 272 |
| Earlier D10 K2power4 | 1.162 | 14 | 4,708 | 5,382 | 10,090 | 441 |
| GW7 control | 2.588 | 0 | 403 | 477 | 880 | 31 |
| K2 | 1.911 | 2 | 784 | 961 | 1,745 | 50 |
| **K2settle** | **1.237** | **13** | **3,745** | **4,797** | **8,542** | **210** |
| K2power4 | 1.242 | 18 | 4,549 | 6,887 | 11,436 | 260 |
| K2power8 | 1.239 | 17 | 4,877 | 7,715 | 12,592 | 278 |
| K3.5power4 stress test | 1.212 | 16 | 6,308 | 9,478 | 15,786 | 373 |

**K2settle** ranked first within the prior erodibility range. It doubles channel K to 2 × 10⁻⁶, keeps critical shear at 19 Pa and scales effective settling area to 0.10 at every flow. The settling exponent stays zero and pickup share stays one. It delivered 28.3% of observed storm load and 3.40 times the mass on other days. Daily load NSE was 0.040. K2power4 hit five more windows, at the cost of another 2,090 t outside them. K2power8 delivered the most storm sediment within range. Delaying that response to 35 Pa lowered both storm and intervening mass. Neither moved delivery sufficiently toward floods.

The lowest error including high-supply tests came from K3.5power4. Its total was 7.8% high, with a 6,930 t storm deficit and an 8,068 t surplus on other days. That case required 55,247 t of fresh channel detachment. The very large erodible supply in the input permits such a response. The outlet record cannot establish that it occurred. The best fit was at the upper K boundary in both searches. We cannot infer a global optimum. Differences of a few thousandths between scores give little basis for choosing a settling law.

## Why the fit is unconvincing

- **Timing alone cannot close the gap.** K2settle peaked within a day of observed load in 31 windows. Adding seven days on both sides raised the share of simulated mass within windows from 43.8% to 66.0%. The observed share rose from 90.4% to 94.4%. April–June alone contributed 2,494 t outside the original windows versus 1,051 t measured.
- **Flood response is weak in water and especially in mass per unit water.** Windows 22 and 23 captured the observed peak dates of February 18 and March 8, 1986. K2settle carried 127 and 83 t against 2,374 and 2,854 t. Combined water was 68.3% of observed. Mass per volume was 29.3 versus 498.7 mg/L. The model delivered only 4.0% of the load.
- **Very different source budgets fit almost equally well.** K2settle generated 16,244 t of fresh detachment and added 8,600 t to the bed. K2power4 generated 31,546 t and stored 21,009 t. At reach 821 alone K2settle accumulated 4,057 t with zero pickup. Verify the mapped width and grade there and check [upstream supply](../spatial/README.md) before assigning the discrepancy to that reach.

Prioritize an independent check of channel dimensions, erosion and deposition against survey evidence, and review the two flood hydrographs against the forcing. A further uniform erodibility increase would amplify the excess delivery on other days. Keep these fits specific to Blackwood.


## Why the spring fraction barely changes the result

Over 1980–1992 the 601 hills supplied 204.38 million m³ of recharge. The assumed drainable volume over the 315 reach footprints totals just 44,234 m³, equivalent to 1.66 mm over the hills. Even at zero local spring return, 196.00 million m³ entered the channels as overflow. That is 95.0% of gross shallow inflow including channel recharge. The ten-day turnover applies only to water the store holds. The fitted fraction acts on a small part of the flux.

| Ordinary return to channels | Daily NSE | KGE | Seven-day minimum, m³/s | Storm water, million m³ | Storm load, t |
|---|---:|---:|---:|---:|---:|
| USGS | — | — | 0.0303 | 133.03 | 13,238 |
| 0% | 0.671 | 0.821 | 0.0113 | 120.66 | 403 |
| 50% | 0.669 | 0.821 | 0.0070 | 120.78 | 405 |
| 100% | 0.668 | 0.822 | 0.0000 | 120.92 | 406 |

The [water screen](results/water.csv) selected zero ordinary spring return by 0.00067 over 50% in the mean of NSE and KGE. KGE alone slightly favors 100%. The seven-day minima are all low. Even at zero local return only 0.76 million m³ of scored storm water entered below the network. The result identifies little about the actual location of springs. Qualify the [shallow storage footprint and spill](results/stores.csv) independently before interpreting this fraction or transferring the fit.

Compared with the [archived Rule case](../results/budget.csv), storm volume rose from 109.08 to 120.66 million m³. The modeled mass per volume hardly changed, from 3.35 to 3.34 mg/L against 99.51 observed. These are ratios of sums. Both cases received 711.19 t from the hills during the windows. The comparison includes groundwater storage, routing and the channel soil footer together.

## Is there enough sediment?

The original GW7 channel settings deliver 880 t over the record. During scoring 898 t came from hills and 1,825 t from new channel detachment. Net loose bed storage increased 1,843 t. The initial loose bed held 1,367 t. Even exporting the entire opening inventory and all new inputs would supply just **4,090 t**, or 27.9% of measured suspended mass. This upper bound holds only at fixed sources. Changes to settling or pickup can change how much fresh material erodes. Repeated pickup of the same grains cannot be added to the source budget.

## What the comparison measures

This is a separate Blackwood calibration pilot. [GW8](../../20261228_groundwater/package.md#gw8) still needs its paired full histories, original R3 parameters and performance checks. No setting from this fit enters that comparison.

The target is [USGS 10336660](../../20261222_s8_blackwood/package.md) daily suspended load, parameter 80155, converted from US short tons to kilograms at 907.18474 kg per short ton. Daily mean discharge includes estimated flows. The model exports total sediment, including material the suspended-load measurement can miss. The modeled contributing area is 8.12% smaller than the gauge area. Neither discrepancy has been scaled away. Sampling uncertainty, particularly during floods, and the missing bedload fraction constrain interpretation.

Keep all 3,925 dates from January 1, 1982 through September 29, 1992. The [36 pre-existing windows](../../20261214_blackwood_negative_sediment/windows.csv) span 282 days. A day outside these windows can still be wet. The 3,643 other days include snowmelt, missed storms and any lagged delivery. Score all dates in sample. The first two years establish antecedent water and sediment stocks. Continue to the end of 1992 to close the final annual block. Later years have no additional scored loads and cannot influence this history.

## Which parts of the model changed?

We regenerated 601 hillslopes and routed 315 reaches with the [GW7 staged executable](../../20261228_groundwater/gw7/README.md), Forest-RS a800d3e4 plus the GW5, GW6 and GW7 patches. The [Blackwood Rule deck](../../20261227_subsurface_hydrology/d7b/methods.md) uses distributed D6, nominal anisotropy 25, survey restriction conductivity where mapped and 0.10 mm/h elsewhere, Daymet precipitation ×1.20, Kcb 0.95, frost, hourly Harder–Pomeroy with no temperature offset and the single-layer pack. The recharge run uses the mapped channel widths and disables the synthetic restrictive footer on channel soils. The historical D10 (ae3db413) and wepp_260430 (dac3c950) comparisons have different hydrology. Only contrasts against the selected GW7 control isolate sediment settings.

The hill passes carry bottom drainage to the receiving reach. The shallow store can feed channel flow through local springs and delayed overflow. The remaining ordinary withdrawal recharges a regional store. Regional discharge joins below the terminal reach. It adds to gauge water without generating upstream shear. Select the local fraction on daily combined gauge flow alone. See the [recession derivation and limitations](plan.md#water-first). The assumed shallow capacity and turnover come from the GW6 test, without a site estimate. The regional recession uses the same summers as the evaluation. This experiment cannot identify groundwater properties.

[MC4 and R3](../../../usersum/channel-parameterization.md) advance one 600 s water interval and two 300 s sediment updates. In [grid.csv](grid.csv), K multiplies the original channel erodibility of 10⁻⁶. C in Pa sets the fresh and loose thresholds. Above H in Pa the effective settling area is multiplied by (H / shear) raised to the specified power. H is entered as a ratio to C. The settling factor scales area at every flow. The pickup share stays at one. Change K and C together in both channel and soil records for all reaches. Preserve the original geometry, roughness and large erodible supply.

The [previous objective](../calibration/plan.md) averages the mean absolute log mass ratio across individual windows, the absolute log ratio for their combined mass and the absolute log ratio on all other days. Lower is better. Report the number of windows within 50–150% of measured mass separately. Daily peak lag refers to the day of maximum load within each window. It does not measure instantaneous timing. The [wider-window diagnostic](results/timing.csv) counts overlapping dates once.

## Reproduction

Use the [project Python environment](../../../python.md) from the repository root. The lightweight check needs only committed data.

```sh
S=docs/work-packages/20261228_sediment
O=$S/outlet
G=docs/work-packages/20261228_groundwater
P=.venv/bin/python
sha256sum --check "$G/gw01/observations.sha256"
check=$(mktemp -d)
for study in "$S/calibration" "$O"; do
    "$P" -B "$S/calibration/metrics.py" "$study/results" "$check"
    for table in scores events timing; do
        cmp "$study/results/$table.csv" "$check/$table.csv"
    done
done
"$P" -B "$O/report.py"
```

The manual rerun needs the private Rule input archive, GNU time, a fresh scratch directory and the exact [GW7 binary pair](../../20261228_groundwater/gw7/evidence.json). The [GW7 build script](../../20261228_groundwater/gw7/replay.sh) records the patch order. The harness checks the executable hash before simulation. Preserve the archived decks. These paths identify the local run.

```sh
B=/workdir/scratch/forest-d7b-83519a07/blackwood
E=/workdir/scratch/forest-gw7.NlLtB1IY/pair/wepp_forest_rs_261228
Z=$(mktemp -d /workdir/scratch/blackwood-outlet.XXXXXXXX)
"$P" -B "$O/hills.py" "$B" "${E}_hill" "$Z"
"$P" -B "$O/routes.py" "$B" "$E" "$Z" 3 12 local0 local50 local100
"$P" -B "$O/routes.py" "$B" "$E" "$Z" 6 7 K2power4 K2settle C50 C50early C100early C50mixed
"$P" -B "$O/routes.py" "$B" "$E" "$Z" 2 5 K3.5power4 K4C50mixed
"$P" -B "$O/routes.py" "$B" "$E" "$Z" 6 5 K2 K1power4 K2power2 K2power8 H35power8 C65mixed
"$P" -B "$O/reduce.py" "$Z" "$Z/results"
diff -rq "$O/results" "$Z/results"
```

The two integers control concurrent watersheds and workers per watershed. The batches above can run sequentially. In this study the two stress tests overlapped the end of the first sediment batch and the start of refinement. The scratch run used `/workdir/scratch/blackwood-outlet.0LSraUCd`. [Generation hashes](results/generation.json) bind the input manifest, hill decks, recharge projections and passes.

## Evidence

- [Daily flows in m³/s](results/flows.csv) and [loads in kg](results/daily.csv) use calendar dates. F denotes wepp_260430. D10fit is the earlier D10 K2power4 result. The three local cases use the original channel settings. Every named treatment uses local0 water.
- [Scores](results/scores.csv), [individual storms](results/events.csv), [annual totals](results/annual.csv) and [calendar month totals](results/months.csv) retain all comparisons. The [protocol](plan.md#refinement-after-the-1986-floods) identifies the two high-supply tests. The fit uses full model runs and no post hoc mass multiplier.
- [Network budgets](results/budgets.csv) and [selected reaches](results/beds.csv) report metric tonnes. Bed changes in the storm and other subsets sum the daily changes. Reach export can include material reported upstream. Never sum those exports to obtain watershed load.
- [Checks and file hashes](results/audit.csv) cover all 4,749 days per watershed including warmup. Reconstruct the recharge arriving at each reach from the original three hill slots. Check each of the 601 assignments exactly once. Reconcile channel recharge with the sum of single-precision channel soil depths. Check daily shallow and aquifer stock continuity and withdrawal, pending spill, regional gain and gauge sums. Compare the interval integral to routed daily water at its reported single precision. Check all 144 gauge intervals per day, five classes, reach bed changes and network sources and sinks.

Across 17 complete routes the maximum absolute daily network sediment residual was 2.02 × 10⁻⁷ kg. The maximum absolute cumulative residual was 6.88 × 10⁻⁶ kg. No positive sediment interval lacked gauge water. Daily gauge water, peaks and the channel water file matched the selected control exactly throughout calibration. Hill sediment inputs matched across all runs. Over 13 years the three basin water residuals ranged from −2.30 to −1.64 m³. The largest absolute daily residual was 0.160 m³.

Hill generation took 763.56 s elapsed and 4,872.15 s CPU with 619 MiB peak RSS for 16 workers. Individual watershed runs took 73.58–169.17 s elapsed. Combined CPU was 11,899 s and the largest individual peak RSS was 513 MiB. These were concurrent research runs with varying worker counts. They cannot establish the paired release runtime budget.
