# W06 · Accept the bounded water correction and keep A06 held

Retain the distributed calculation at `71619520`. Keep the existing
unselected default and upwind law. Carry water in f64 through transfers
and mutations, including the last hour after evaporation. Continue using
the existing soil parameterization, geometry, growth and meteorological
inputs and downstream report formats. The trial specializes the shared
driver and water modules once per run. It has one live inventory, no
residual correction and no new runtime choice. The standard runner and
channel code still use the original precision. The [ownership map](ownership.md)
explains the starting problem. [Methods](methods.md) give exact revisions,
execution and evidence definitions.

## Conservation

All 77,802 hill-days passed the local and reconstructed absolute checks.
Each of water, five sediment classes and total sediment passed all
11,124 adjacent weeks including partial weeks, 36 focal windows and 24
unions. [No misses](misses.csv). Worst water relative error was
3.8071 × 10⁻¹³ on deck 1 at fixed 32, year 5/290–296, with
−7.5673 × 10⁻¹² m³ on 19.87681 m³. The target was 10⁻⁷.

| Case and interval | Historical residual m³ | Corrected fixed 32 m³ | Corrected scale m³ |
| --- | ---: | ---: | ---: |
| 1641, 11/066–072 | −0.0001523357 | −9.3481e−14 | 0.49613193 |
| 1641, 16 years | +0.00409311 | −7.1054e−12 | 13777.40 |
| 485, 16 years | −5.51140515 | −5.7821e−9 | 172643.81 |

The original week on 1641 had 168 positive deep withdrawals on OFE 2
with unchanged vectors. [H02](../20261221_hydrology_hardening/precision.md)
showed that widening a single routine left later mutations and midnight
rounding exposed. Reject that partial approach. The paired first-hour
test on 485 reproduced the two errors independently of weather or prior
history. See [pair.csv](pair.csv) and the [donor regression](../../../src/continuous/water_tests.rs).
On 485 the largest absolute union residual across meshes was
5.8254 × 10⁻⁹ m³ at 5 m. Summing rounded daily residuals and taking the
endpoint union need not round identically.

Maximum relative class error was 4.746 × 10⁻¹⁵ for class 2. Maximum
total error was 1.272 × 10⁻¹⁵. Maximum absolute daily discrepancies were
6.733 × 10⁻¹² kg for the bed and 2.274 × 10⁻¹³ kg for class links.
10,329 total-sediment weeks had zero scale. In 489 positive weeks the
sediment bound exceeded the relative target. Measured errors still passed.
[Budgets](budgets.csv) retain signed drift, worst windows, denominators,
bounds and zero counts. [Runtime checks](absolute.csv) cover surface,
soil, surface links, lateral links and the hill.

## Predictions and discontinuities

Compare with 0269870a on the **same mesh**. No wet/dry or critical shear
crossing changed. All 108 focal OFE peak bins matched. [Clocks](clocks.csv)
show 145 peak-hour changes outside the focus dates, including 140 on
485. First intake time changed on 136 OFE-days. For 485 fixed, OFE 2,
2001/338, the parent had an exact tie across hours 20–22 at
11.90575009440374 m³/h. The new maximum at 19 was 11.905700139981628,
only 1.6 × 10⁻¹⁴ above hour 21. Keep the observed differences without
a tie tolerance.

**1143, OFE 3, 2022/129** failed the unchanged detachment onset screen
on every mesh. The prior 3.2 mm precipitation and carried interception
left 1.1641532182693481 × 10⁻¹⁰ m of throughfall in hour 9. Interception
now takes all available supply. On fixed 32 the same 4.919844595406014
× 10⁻⁷ m of opening mobile water infiltrated. The prior remaining film
was 1.1550544621571412 × 10⁻¹⁰ m. The new surface ended empty. Return
water still exported, with total outflow 39.7762523 versus 39.7760279 m³.
Shear stayed below 2 Pa. Detachment changed from 4.106 × 10⁻¹⁴ kg to
zero. Retain the [switch](switches.csv) as a real change under the
frozen criterion. No positive flux was added to preserve onset.

**1, OFE 1, year 4/006** had the largest daily outlet change. Both
fixed-grid traces began with an empty surface and released about
19.57116 mm of melt. Top-layer ice at the soil trace was 0.519032
versus 0.510390 mm. Hydraulic conductivity was 8.808195 × 10⁻⁹ versus
9.526593 × 10⁻⁹ m/s. The closing infiltration front was
11.17034 versus 11.57029 mm. Entry rose from 1357.1362
to 1405.7281 m³. Outflow fell from 971.2721 to 923.9168 m³ and closing
mobile water from 36.9088 to 35.6721 m³. These three differences offset
to within 0.0002 m³ including the melt difference. The peak fell from
121.824 to 118.271 m³/h. On 20 m, hours 13 and 14 changed from
116.779 and 116.771 to 116.142 and 116.215 m³/h. The peak moved one
hour. The traces show sensitivity to winter state and conductivity.
They do not establish which hydrograph is more accurate.

On that fixed day detachment changed from 50.195 to 47.918 kg and
export from 49.083 to 46.818 kg. Period export was 1170.0402 versus
1168.3843 kg. The largest daily deposition change was on 1143 fixed,
OFE 5, 2020/036, from 42.0363 to 41.5980 kg. [Daily extrema and terminal
sums](differences.csv) also cover retained, returned and in-flight water
and each class. [Native WAT](native.csv) differences persist, including
0 versus 59.595078 mm on 1617 OFE 1, 2002/025. The independent budgets
support conservation only. They cannot validate absolute predictions.

**Consumers.** All 13 cut dates and operation keys on 1 matched.
Fixed-grid harvested mass changed from 2.2552673 to 2.2558169 kg/m².
Both P11 histories matched operation counts, species and calendar keys.
Maximum changes in total dissolved, attached and lateral exports by
species were 3.685e−9, 1.766e−10 and 2.688e−7 kg. Maximum candidate
species residual was 1.214e−14 kg, local 5.593e−15 kg and across links
1.017e−19 kg. [Chemistry](chemistry.csv) and [harvest](harvest.csv)
retain both values. Clean and observed consumer bytes matched in all
48 pairs. Unselected products matched the parent on all eight decks.

## Cost and next action

Full-consumer median paired wall ratios against native hourly Forest
and incremental ratios against the matching selected parent follow.
Only the five development rows contribute.

| Deck | Fixed / native | 5 m / native | 20 m / native | Fixed / parent | 5 m / parent | 20 m / parent |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 2.60 | 2.34 | 1.03 | 1.021 | 1.007 | 1.029 |
| 925 | 1.47 | 0.62 | 0.36 | 1.002 | 1.088 | 1.015 |
| 1641 | 3.21 | 1.00 | 0.94 | 1.027 | 1.018 | 0.999 |
| 1617 | 52.53 | 2.55 | 2.52 | 0.997 | 0.995 | 0.984 |
| 1660 | 59.04 | 2.86 | 2.96 | 1.022 | 0.978 | 0.997 |
| Median | 3.21 | 2.34 | 1.03 | 1.021 | 1.007 | 0.999 |
| p95 | 59.04 | 2.86 | 2.96 | 1.027 | 1.088 | 1.029 |
| Worst pair | 60.33 | 2.99 | 2.97 | 1.036 | 1.099 | 1.031 |
| Pooled | 7.67 | 1.40 | 0.95 | 1.005 | 1.011 | 1.007 |

All 252 timing runs completed. Peak scored RSS in KiB was 79,756 →
88,936 on fixed, 34,672 → 34,768 at 5 m and 34,520 → 34,428 at 20 m.
The fixed memory increase is acceptable. The fixed P11 common-work
median was still 45.19× native without the Rust WQ table. [Scores](scores.csv)
also compare unselected Rust. The 2× goal and 4× limit remain unmet on
fixed. No mesh follows from a timing result.

Carry this water calculation into [2A.3](../20261221_spatial_convergence/package.md) for spatial convergence and mesh
selection. Keep the [H08 spatial concerns](../20261221_hydrology_hardening/decision.md#conditions-for-reconsideration)
and the 1143 onset change visible. Reserve broader optimization for
**2A.4**. Keep A06, wider histories and default adoption held.
