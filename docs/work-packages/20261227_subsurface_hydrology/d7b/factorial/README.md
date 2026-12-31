# Cedar Creek D7b · Eight drainage calibrations

28 December 2026 UTC · Experimental Forest-RS `ae3db413` · [Interactive comparison](cedar.html) · [Scientific references](cedar.html#references) · [Study design](plan.md) · [Methods and replay](methods.md) · [Package](../../package.md)

**D7b closed. Retain the current model and Cedar control A.** C and G document the tradeoff between [flood response and daily fit](cedar.html#conclusions). Every paired test favored reducing the multiplier on the existing bedrock conductivity map from 0.25 to 0.125. The other two choices have different implications. Increasing anisotropy shifts hundreds of mm per year between surface and subsurface routes. Slowing groundwater release changes daily skill very little. None of the eight runs explains Cedar's rapid October 1994 response.

## All 7,942 gauge days

USGS 14139700, 1 January 1982 through 29 September 2003. Each history starts on 1 January 1980, uses distributed D6 with hourly Harder–Pomeroy, single-layer hourly pack and frost, Kcb 0.80 and archived gridMET precipitation ×1.00. The [previous soil study](../README.md) established that Cedar's spatial map overrides the producer fallback. Keep that map in every run.

| Run | Data key | Map × | Ratio | Release / day | NSE | KGE | Mean | Volume bias |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| A · control | map | 0.25 | 10 | 0.12 | 0.5659 | 0.7507 | 0.6583 | +2.03% |
| B | map04 | 0.25 | 10 | 0.04 | 0.5651 | 0.7501 | 0.6576 | +2.04% |
| C | half | 0.125 | 10 | 0.12 | 0.5838 | **0.7833** | 0.6835 | +1.84% |
| D | half04 | 0.125 | 10 | 0.04 | 0.5836 | 0.7832 | 0.6834 | +1.84% |
| E | fast | 0.25 | 25 | 0.12 | 0.5977 | 0.7285 | 0.6631 | +2.03% |
| F | fast04 | 0.25 | 25 | 0.04 | 0.5968 | 0.7278 | 0.6623 | +2.04% |
| G | both | 0.125 | 25 | 0.12 | **0.6285** | 0.7723 | **0.7004** | +1.83% |
| H | both04 | 0.125 | 25 | 0.04 | 0.6284 | 0.7722 | 0.7003 | +1.83% |

[All fit measures](results/fit.csv) · [Daily hydrographs](results/daily.csv) · [Paired uncertainty](results/uncertainty.csv) · [Individual effects](results/effects.csv)

G's equal-weight NSE/KGE gain over A is 0.0421. The paired year bootstrap gives a 95% interval of +0.0307 to +0.0554. C gains 0.0252 with an interval of +0.0089 to +0.0415. Excluding 304 estimated days leaves the same ordering among these three. G improves the mean score over A in both historical periods, from 0.608 to 0.649 in 1982–94 and from 0.707 to 0.752 afterward. The second period still has +5.68% volume bias. The nominally stronger daily case G exceeds H by only 0.00015. This screen cannot locate an optimum between or outside the tested levels.

## What the scores hide

| Diagnostic | Observed | A | C | G |
|---|---:|---:|---:|---:|
| 27 October 1994 daily mean, m³/s | 22.12 | 1.65 | 2.17 | 2.04 |
| 25 November 1999 daily mean, m³/s | 42.76 | 12.88 | 17.70 | 16.64 |
| November mean, m³/s | 2.98 | 1.86 | 2.07 | 2.09 |
| April mean, m³/s | 2.34 | 3.07 | 3.07 | 3.08 |
| Median after 284 dry weeks, m³/s | 0.272 | 0.499 | 0.394 | 0.378 |
| Aggregate nearby peak bias, 100 floods | — | −18.3% | −11.3% | −22.8% |
| Seven-day volume bias, 100 floods | — | −19.3% | −14.4% | −17.2% |
| Nearby peaks below half observed | — | 26 | 19 | 22 |
| Mean absolute nearby lag, days | — | 0.39 | 0.38 | 0.34 |

[Storm water balances](results/storms.csv) · [Gauge windows](results/events.csv) · [Peak and recession statistics](results/floods.csv) · [Seasonal reviews](results/screens.csv)

**Why G wins on NSE.** Compared with C, G raises correlation from 0.786 to 0.799 but compresses the simulated standard deviation from 97% to 90% of observed. The [sum of squared errors](results/squared.csv) on the 100 observed peak dates rises from 4,407 to 4,802 (m³/s)². Over the other 7,842 days it falls from 13,343 to 11,039. That larger reduction explains G's NSE advantage. G also improves the three-day recession volume bias from −26.6% to −17.0%. C more closely reproduces aggregate nearby peaks, including the 23 October–November events where C remains 36% low and G 43% low.

Relative to A, C triggered eight peak and two weekly volume reviews. G triggered 13 peak and six recession reviews. Both improved dry-week flows but deepened the August–October volume deficit in each historical period. Both increased excess November–March volume in the later period. All three still deliver too much in April–July. The centroid and half-volume timing changes stayed inside the two-day review limit. [Period budgets](results/budget.csv) · [Monthly cycle](results/cycle.csv)

## How the soil response differs

Complete years 1982–2002, over 19.258 km² of hillslopes. Totals are delivery to the network before channel exchange. Discharge comparisons use the measured m³/s without rescaling the gauge's larger catchment.

| Amount, mm/year unless indicated | A | C | G |
|---|---:|---:|---:|
| Precipitation | 3,684.5 | 3,684.5 | 3,684.5 |
| ET | 688.7 | 691.7 | 691.3 |
| Surface | 1,059.3 | 1,205.3 | 797.3 |
| Lateral | 1,431.4 | 1,533.0 | 1,940.6 |
| Groundwater | 514.3 | 260.7 | 260.5 |
| Delivery | 3,005.0 | 2,999.0 | 2,998.4 |
| Groundwater share | 17.1% | 8.7% | 8.7% |
| Mean September soil water, mm | 446.6 | 504.8 | 483.8 |

**Bedrock conductivity.** Across four matched pairs, halving the multiplier raises September soil storage by 58 mm and reduces annual groundwater by 253 mm on average. The extra water goes mostly to surface and lateral runoff. C enters the October 1994 week 69 mm wetter than A. Yet its soil still takes up 272 of the 308 mm of liquid supplied. In November 1999, C begins 66 mm wetter and takes up 40 mm less than A during the week. Surface runoff increases by almost the same amount. Opening wetness explains part of the November response. A larger opening stock alone does little for October.

**Anisotropy.** Raising the ratio from 10 to 25 increases annual lateral flow by 362 mm at the original map multiplier and by 408 mm at the lower multiplier. Surface flow falls almost one for one. At the reduced conductivity, C and G deliver nearly identical November 1999 weekly volumes. G sends about 24 mm more laterally and 23 mm less over the surface. That distinction matters for interpreting runoff generation and potential erosion. Sediment remains unqualified.

**Groundwater recession.** The control's January–May recharge averages 1.4442 mm/day, very near its realized maximum of 1.4444. In C the corresponding values are 0.72217 and 0.72221. Such steady input gives release timing little leverage. Slowing release raises mean control groundwater storage from 10.3 to 33.8 mm but changes the mean fit score by less than 0.001 in every pair. Retain 0.12/day for subsequent comparisons. [Daily recharge variability](results/recharge.csv)

## Confidence and limitations

The [input audit](decks.py) checked all eight decks. The experiment used the archived control, 2,570 new full hillslope histories, 22 identical isotropic reuses, four slow-release reservoir replays and seven new network routes. Direct 0.04 checks on 24 hill histories matched soil water, recharge, snow water, surface and lateral fluxes exactly. Maximum daily release discrepancy was 1.42 × 10⁻⁶ m³. Independent convolution reproduced each basin release series. [Verification](results/verification.csv) · [Balances and CPU costs](results/closure.csv)

All local solver checks passed. The largest daily hill residual was 7.71 × 10⁻¹⁰ m³. The maximum absolute cumulative channel solver residual across histories was 7.06 m³. The land reconstruction leaves up to 2.78 mm over 24 years and lacks some surface and frost stores. Identical forcing still allows small shifts in daily reporting across winter boundaries. The largest precipitation difference was 0.0825 mm on 31 December 1995 in C, with less than 10⁻⁷ mm difference over the history. [Daily differences](results/differences.csv)

## Conclusions and discussion

Keep distributed D6 and hourly Harder–Pomeroy with the single-layer pack. Retain Cedar’s project map at ×0.25, anisotropy 10 on the applicable layers and groundwater release 0.12/day. The eight runs assessed sensitivity within Cedar. Neither their fit scores nor the water balance checks establish the true groundwater fraction, runoff mechanism or sediment response.

The [two storm windows](cedar.html#conclusions) show why a single autumn explanation is premature. In C the weekly net soil gain was 272 of 308 mm supplied in October 1994 and 168 of 352 mm in November 1999. The wetter November profile generated much more modeled surface runoff. Local saturation can coexist with storage deeper in the profile. Daily totals cannot distinguish saturation excess, infiltration limits and fast subsurface delivery in the observed floods. The [terrain study](../regolith/README.md) also shows that the assumed averaging scale changes inferred drainage capacity substantially.

Allow time for broader use of the current model across climates and watersheds. Assess seasonal storage, low flows, flood volumes, peak timing and magnitude alongside daily fit and runtime. Reconsider additional processes in a separate campaign only if consequential errors recur and observations can distinguish their causes. Further Cedar calibration and instrumented storm replays are deferred.
