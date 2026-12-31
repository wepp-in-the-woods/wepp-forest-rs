# D7a1 · Groundwater beneath Blackwood Creek

28 December 2026 · Forest-RS `ae3db413` · [Interactive groundwater report](groundwater.html) · [Study design and sources](plan.md) · [Reproduction](methods.md) · [Package](../package.md)

## What controls the split?

With the archived D25 soils, groundwater supplies less than one percent of delivery. Raising the effective bed conductivity to 0.115 mm/h gives **463.6 mm/year of groundwater, or 34.7% of delivery**. The late-summer median comes much closer to the gauge at the published release rate of 0.04/day. Winter flow is still high and spring flow is still low.

### Annual delivery during 1989–2005

| Case at 0.04/day | Total mm | Surface | Lateral | Groundwater | Groundwater mm | Million m³ |
|---|---:|---:|---:|---:|---:|---:|
| Brooks et al. | 1,062 | 12.8% | 47.3% | 39.9% | 423.7 | 12.08 or 13.18 |
| wepp_260430 | 1,195.7 | 24.2% | 74.8% | 1.0% | 11.9 | 0.32 |
| D6, archived D25 | 1,262.6 | 22.5% | 76.7% | 0.9% | 11.2 | 0.30 |
| D6, uniform 0.115 mm/h | 1,335.9 | 14.2% | 51.1% | 34.7% | 463.6 | 12.32 |
| D6, survey K before reduction | 1,373.5 | 10.8% | 44.3% | 44.9% | 616.9 | 16.40 |

[Brooks et al. (2016), Table 4](https://research.fs.usda.gov/download/treesearch/50802.pdf#page=9) gives modeled streamflow fractions. Section 3.1.5 describes an outlet reservoir applied after simulation. Here the three components sum terminal hillslope exports before the channel network. Groundwater enters the network and shares the routing and losses. The observed discharge does not identify the split.

The paper gives 1,620 mm/year of precipitation. This D25 weather history gives 1,862.8. Groundwater represents 26.2% of precipitation in the study and 24.9% in the uniform case. Our total yield is higher. At 1,335.9 mm/year, matching 39.9% would require about 533 mm/year of groundwater. The two published volumes above use the paper’s two different drainage areas. Our volumes use 26.5791 km² of modeled hillslopes. See [contributing areas](plan.md#depth-and-contributing-area). All gauge comparisons use unchanged m³/s.

Across 1980–2025, the native run averaged 277.06 mm/year surface, 878.68 lateral and 11.90 groundwater. D25 averaged 264.21, 948.64 and 11.23 respectively. The deficit predates the D6 drainage calculation. With uniform 0.115 mm/h at 0.04/day these means became 171.96, 667.77 and 462.21. The survey case gave 135.83, 593.97 and 610.72. See the [annual records](years.csv).

## Restrictive-layer calibration

[All 28 source soils](soils.csv) and all 2,335 OFE footers agree between native and D25. WEPPpy converts µm/s to mm/h and then divides mapped restrictive-horizon conductivity by 1,000 as a bedrock proxy. The second operation is a modeling assumption. Five-decimal formatting closes 739 lithic profiles that have positive survey conductivity. A multiplier on the written values would leave 31.3% of the area sealed. The [producer history and resistance equation](plan.md#producer-evidence) explain the distinction between horizon measurements and effective bed conductivity.

For the [36 sampled hills](panel.csv), baseflow rose from 414 to 458 to 548 mm/year as uniform conductivity rose from 0.10 to 0.115 to 0.15 mm/h. Linear interpolation gives about 0.103 mm/h for the published depth and 0.141 for its share. On the nested 12 hills those estimates are 0.108 and 0.148. These are sensitivity estimates. The 601-hill uniform experiment used 0.115. Increasing conductivity from 1 to 3.6 mm/h on the panel added only 34 mm/year, as limited mobile water and competing flow paths constrained the response.

Keeping the written zeros sealed lowered the 36-hill uniform result by 77 mm/year. In the full uniform run the originally sealed class contributed 78.6 mm/year to basin recharge. The larger changes came from two paralithic classes, which together supplied an extra 315.9 mm/year. See [recharge and ET by original bed conductivity](by_soil.csv). The class totals include water received from neighboring OFEs.

### Would using the original survey conductivity be enough?

The survey experiment retained the spatial pattern of the four restrictive-horizon classes and the 0.01 mm/h fallback. The apparent 39.93% match on 36 hills did not survive expansion. The share was 31.58% on 12 hills and 44.91% over the entire basin. The full result overshot the published amount by 193.2 mm/year. The two paralithic classes cover 55.7% of the area and supplied 599.8 of 622.7 mm/year of recharge. ET fell from 608.7 to 491.6 mm/year. The original K values describe horizons. They do not establish hydraulic connection through ten meters of rock. Removing the reduction across the board would be a substantial new assumption.

The added recharge in the uniform case also has a cost. Over 1989–2005, compared with D25, the uniform restriction reduced lateral flow by 285.0 mm/year, surface flow by 94.1 and ET by 77.5. Recharge rose by 453.9. About 2.8 mm/year more accumulated in soil and interception storage. The groundwater reservoir accumulated 1.6 mm/year in this window. The corresponding 73.2 mm/year rise in total delivery worsened the existing water surplus.

## Release and stream timing

The groundwater coefficient acts on the opening store plus that day’s drainage. With zero deep seepage, integrated release equals recharge minus the change in groundwater storage. A larger coefficient sends more water to the channel on the recharge day and leaves less for later. [Replaying 91 rates](sweep.csv) at uniform conductivity moves the 1989–2005 groundwater depth from 461.4 to 464.2 mm/year across the whole 0.01–0.10/day range. Over the full record, August–October groundwater release changes from 90.8 to 25.9 mm/year. Changing recession alone cannot recover the missing hundreds of millimeters in the archived run.

The [gauge comparison](results.csv) uses every daily mean for USGS 10336660 in 1980–2025. All histories start empty in groundwater on January 1, 1980. The literature window inherits the first nine years. D25 fixes distributed D6, anisotropy 25, Kcb 0.95, Harder–Pomeroy with hourly pack, frost, archived Daymet forcing with monthly adjustments, precipitation ×1.20 and zero deep seepage. The [earlier calibration](../d7a/README.md) includes the other model revisions and the separate daily PRISM study.

| Uniform K 0.115, b per day | Mean lag, days | Daily NSE | KGE | Mean score | Jan–Jul center error, days | Dry median m³/s | Seven-day retention |
|---|---:|---:|---:|---:|---:|---:|---:|
| Gauge | — | — | — | — | 0.0 | 0.0555 | 88.2% |
| D25 control, archived K | 24.0 | 0.7187 | 0.8582 | 0.7885 | −16.5 | 0.0079 | 76.9% |
| 0.010 | 99.0 | 0.7747 | 0.8243 | 0.7995 | −9.6 | 0.3005 | 93.3% |
| 0.020 | 49.0 | 0.7801 | 0.8363 | 0.8082 | −10.7 | 0.1763 | 87.1% |
| 0.031 | 31.3 | 0.7785 | 0.8413 | 0.8099 | −12.2 | 0.0977 | 80.9% |
| 0.040 | 24.0 | 0.7761 | 0.8429 | 0.8095 | −13.1 | 0.0623 | 76.3% |
| 0.100 | 9.0 | 0.7648 | 0.8437 | 0.8043 | −15.4 | 0.0111 | 64.2% |

**Retain 0.040/day as the working reference.** On the uniform soil experiment, 0.031/day gave the best mean of daily NSE and original KGE among the five routed rates. Its advantage over 0.040 was 0.00036. It persisted when omitting any single year and fell to 0.00021 when excluding the January 1997 flood week. Removing 2,021 estimated days reversed the ranking, with 0.82183 at 0.040 versus 0.82118 at 0.031. The shorter 1989–2005 window favored 0.020. The [date sensitivity](sensitivity.csv) and small margins leave little evidence for changing the recession coefficient. The search establishes no continuous optimum or unique pair.

The 1,604 [dry weeks](observed.csv) overlap. They use unflagged gauge data within August or September and no modeled D25 liquid input over the interval. At uniform conductivity and 0.04/day the median closing discharge improved from 0.0079 to 0.0623 m³/s against 0.0555 observed. Yet median seven-day retention was 76.3% against 88.2%. The total August–October flow was 65.3 mm against 33.5 observed. October alone accounted for 21.5 mm of that excess, with 20.5 mm lateral delivery. The low-flow median and the seasonal surplus answer different questions.

Slowing release to 0.020/day comes closest to the observed weekly retention but overstates dry-week discharge more than threefold. At 0.040 the full-period flow bias rises from +2.1% to +8.6%. November–March delivery at the gauge increases from 460 to 488 mm/year against 292 observed. April–July increases from 723 to 750 against 874 observed. Slower release cannot remove the annual excess. The [monthly record](monthly.csv) distinguishes pre-routing releases from outlet discharge.

### Flood check

With uniform conductivity and 0.04/day, the mean absolute error on the 50 daily peaks increased from 3.43 to 3.52 m³/s, while the seven-day volume error fell from 0.95 to 0.88 million m³. For the [January 1997 flood](storms.csv), the uniform 0.04/day run delivered 9.76 million m³ over 48 hours against 9.71 observed. Its half-hour peak reached 160.4 m³/s against 82.5 observed, 3.5 hours early. On April 7, 2018 the same change in bed conductivity shifted the peak from 40.5 to 19.6 m³/s against 32.2 observed. Timing changed from 8 hours early to 16.5 hours late. Check the [five half-hour windows](half.csv) separately from the [50 daily floods](floods.csv).

## Decision and verification

Use **0.115 mm/h and 0.040/day as a comparison case**. The survey case at 0.040 produced a daily score of 0.7638 and +11.8% discharge bias over 1980–2025. That is a weaker fit and a larger surplus than either D25 or the uniform case. Keep the archived controls available. Neither experiment justifies a production change to the soil producer or the model.

Before adopting a conductivity, constrain the bedrock and ET assumptions independently. Start with the two paralithic classes, check their mapped extent and effective vertical connection, and compare the modeled ET reduction with independent basin ET evidence. Reconcile winter excess and spring deficit with the [D7a weather and snow evidence](../d7a/README.md) before reconsidering precipitation. Fitting a slower release to dry-week retention alone would aggravate the late-season surplus.

All 601 [uniform](checks.csv) and 601 [survey](survey_checks.csv) histories passed the internal surface, soil, link, lateral and hillslope checks. The [36 independent release tests](verification.csv) at three other rates reproduced daily groundwater volumes within 0.054 liters per hill and left surface and lateral volumes unchanged. The four alternative release rates in the uniform experiment use the same recharge histories and a diagnostic pass reader. All six new cases reran the full 315-reach channel network.

Across D25 and the six new routes, the [balance audit](closure.csv) found maximum daily groundwater and channel admission differences of 1.60 × 10⁻⁶ and 6.31 × 10⁻⁸ mm respectively. The largest cumulative signed reservoir discrepancy was 0.000152 mm over 46 years. The inferred hillslope remainder ranged from 0.32 to 1.49 mm for the record. Absolute signed channel water residuals stayed below 9 m³ per history. Unmet demand is reported separately and varied substantially with release timing. The [reduction checks](verify.py) reproduced 48 daily scores within 5.6 × 10⁻¹¹ and reconciled the half-hour integrations, soil-class recharge and release calculations.

D7a is closed. D7a1 is ready for operator review. Cedar, sediment qualification and further fitting remain on hold.
