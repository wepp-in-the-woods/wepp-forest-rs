# Why flow drops at the start of the hour on Blackwood 581

1 January 2027 · Forest-RS `6c29f5d4` and scratch experiments · [Work package](../../package.md) · [Earlier sediment study](sediment.md)

**Keep the current solver pending a coupled soil test.** When the soil update opens pore space, the surface can spend it immediately. On mapped 581 that accounts for most of the repeated drop in direct outflow at the last overland flow element (OFE). Spreading access over the next hour smooths the trace, but applying that rule upstream also changes storm deposition and delivery. Both versions of the rule exceed the few kg/year considered immaterial here.

## One hour with identical water

At 09:00 on 30 June 1980, OFE 8 started with 3.675 mm of mobile water and 4.499 mm of newly available pore space. During the first ten minutes it received 4.545 L/s of direct runon, 0.252 L/s of clean runon and 0.997 L/s locally. The soil took 13.496 L/s, drawing on surface storage. Direct outflow fell to 0.007 L/s, then reached 9.876 L/s in the last ten minutes.

Repeat just that hour with the same initial strips and incoming water, allowing one sixth of the renewed space per step. Soil entry averaged 2.249 L/s in the first step. Direct outflow started at 6.425 L/s and finished at 7.617 L/s. This isolates an uptake effect even with the original return flow. The experiment starts over from the reference state each hour, so it cannot estimate a change in annual export.

The figure shows separate runs that carry their own state forward. Changing all eight elements moved the 09:00 hourly mean direct outflow from 6.261 to 6.249 L/s and hourly sediment from 0.896 to 0.927 kg. Direct outflow excludes local bypass and soil return.

![Soil entry spikes as direct outflow drops on the hour. Spreading access on OFE 8 removes most of the drop. Changing upstream elements removes much of the remaining variation.](pore/june.png)

[Ten-minute trace](pore/june.csv) · [Hourly groups](pore/phase.csv)

## Separating local effects from upstream effects

Select May–July 1980–1983 hours on the original 581 trace where all strips used up their available space, mobile water remained and the soil update opened space again. Exclude midnight because the last soil update of the day defers redistribution until after evaporation. Of 2,200 hours, 430 used all the renewed space in the first step. The other 1,770 had zero direct outflow in that step. Compare the same hours in every run. The gap sums the absolute difference between the first and last ten-minute outflow volumes within each hour. It measures timing, not a water loss.

| Treatment | Zero first steps | Gap, m³ | Mean within-hour range, L/s | May–July export, kg¹ | Change in 46-year mean export, kg/year |
| --- | ---: | ---: | ---: | ---: | ---: |
| Immediate access | 1,770 | 9,758 | 7.40 | 3,714.98 | 0 |
| OFE 8, restart each hour | 0 | 905 | 2.00 | — | — |
| OFE 8 only | 5 | 1,645 | 2.06 | 3,715.13 | +0.28 |
| OFEs 1–7 only | 1,742 | 8,281 | 6.28 | 3,742.45 | +44.35 |
| All OFEs | 9 | 647 | 0.49 | 3,742.55 | +44.63 |
| All OFEs, restricted to exhausted strips and mobile water | 13 | 658 | 0.51 | 3,760.34 | +43.73 |

¹ Export covers all May–July hours of the four years. The first three numeric columns cover only the selected hours.

The isolated replay reduces the gap by 90.7%. With history carried forward, OFE 8 alone accounts for only 12.75 kg of additional delivery over 46 years. Changing the upstream elements alone adds 2,039.89 kg. Changing all elements adds 2,052.76 kg, including 955.75 kg in class 5. Surface runoff rises by 40.73 mm over the full period while lateral flow falls by 39.03 mm and basal drainage falls by 1.26 mm. Choosing the last element for special treatment would make the physics depend on the location of the reporting boundary.

## Two storms and a finer water step

Each row compares complete runs from January 1980. Only the connected surface water step changes between resolutions. Soil exchange and erosion stay hourly. All masses are daily outlet delivery on mapped hillslopes.

| Hillslope and day | Water step | Immediate, kg | Spread, kg | Restricted, kg | Spread minus immediate, kg |
| --- | ---: | ---: | ---: | ---: | ---: |
| 548 · 12 Nov 1981 | 10 min | 723.23 | 863.36 | 858.78 | +140.13 |
| 548 · 12 Nov 1981 | 1 min | 819.90 | 880.51 | 878.17 | +60.61 |
| 350 · 25 Oct 1982 | 10 min | 7,019.17 | 7,268.90 | 7,264.28 | +249.73 |
| 350 · 25 Oct 1982 | 1 min | 6,986.14 | 7,157.42 | 7,146.65 | +171.29 |

On 548 with ten-minute water steps, spreading access changed runoff from 67.54 to 67.90 mm. At 02:00 the outlet delivered 113.05 kg where it had delivered zero. Daily deposition on OFE 7 fell from 323.06 to 236.38 kg. With one-minute steps total deposition was about 230.22 kg under both rules. The remaining delivery difference came almost entirely from detachment.

On 350 the 01:00 hourly peak rose from 0.449 to 0.470 m³/s and delivery in that hour rose from 2,920 to 3,130 kg with ten-minute steps. OFE 10 lost all 125.20 kg of daily deposition and OFE 11 gained 26.91 kg. At one minute the control already had zero deposition. The ordering of total deposition reversed.

Across the ten profiles, spreading access reduced the normalized absolute difference in hourly flow between resolutions on eight. It reduced the sum of absolute daily sediment differences on four and the sum of absolute hourly sediment differences on five. Refining the water step alone leaves the hourly soil boundary intact. These runs measure numerical sensitivity and cannot establish which boundary condition is more accurate.

[Storm hours](pore/storms.csv) · [OFE detachment, deposition and outgoing mass](pore/elements.csv) · [Four-year comparisons](pore/refinement.csv) · [Storm and seasonal totals at both resolutions](pore/windows.csv)

## Continuous histories, 1980–2025

All changes below use ten-minute water steps and hourly erosion. Each geometry uses its own immediate-access baseline. G2 is the mapped geometry. Restricted access spreads the renewed fraction only when every strip ended the prior hour with zero unused space and the element still held mobile water.

| Hillslope | G2 runoff change, spread | G2 delivery change, spread kg/year | G2 restricted kg/year | Rectangle spread kg/year | Rectangle restricted kg/year |
| --- | ---: | ---: | ---: | ---: | ---: |
| 547 | +0.0047% | +30.64 | +27.39 | +3.32 | +1.12 |
| 548 | +0.0007% | +73.49 | +49.45 | +7.63 | +8.44 |
| 549 | +0.0022% | +18.56 | +12.28 | +60.75 | +53.42 |
| 350 | +0.1210% | +156.43 | +122.69 | +27.98 | +19.42 |
| 581 | +0.2428% | +44.63 | +43.73 | +15.54 | +9.94 |

Spreading access changed the hour of the annual peak in 23 of 460 profile-years. The restricted rule changed 21. The largest daily delivery change for the general rule occurred on mapped 350 on 4 February 1996, from 4,974.73 to 6,170.32 kg. The largest annual change was +1,623.79 kg on mapped 350 in 2017.

[Changes by profile and class](pore/changes.csv) · [Period totals](pore/periods.csv) · [Calendar years](pore/annual.csv) · [Largest absolute daily and hourly differences and cumulative changes](pore/daily.csv)

## Method and checks

The [driver](../../../../../src/continuous/driver.rs) posts entry to the soil, settles D6 transfers and closes the footprint. It reports free storage in the top two layers after accounting for ice and mineral fraction. The [connected surface](../../../../../src/continuous/hourly/connected.rs) gives each strip that depth immediately. In the experiment, let `C` be the starting free depth, `I` actual mean entry, `B` mineral bypass and `R` the returned free depth, all in metres over the OFE.

- Estimate leftover space as `L = max(C − I − B, 0)`. The net increase is `N = max(R − L, 0)`. This includes the effects of competing transfers.
- Start each strip at `R − N` and add equal portions of `N` during the following hour, including idle steps. Carry unused space between steps. At midnight use the actual opening space immediately.
- Keep the existing infiltration limits, wave routing, return schedule, hourly Gilley width and erosion. The rule makes no assumption about future drainage. It delays access to space already present, which can send additional water downstream.

The scratch checks reconciled released capacity and unused strip storage within 1e−13 m, required nonnegative space and checked the isolated surface balance within 1e−12 m. The reference trace matched the earlier `08d80fcc` direct flow and mobile water to floating precision. The observer preserved all ten output files. Independent daily gross erosion accounting included days without export. All 32 long histories passed five water balance checks. The five class totals from pass records agreed with the daily class exports. The largest absolute daily residual of detachment minus deposition minus export was 2.19e−11 kg or less. Those checks cover these histories. The earlier 2012 allocation failure on 549 still needs its original reproducer.

[Balance checks](pore/checks.csv) · [Individual timings](pore/times.csv)

Each timing pair used the same release inputs and reports, one worker per profile on a dual Xeon E5-2697 v2 host. The ten controls ran on CPUs 0–9 and ten candidates on 12–21. The first comparison also ran the two 581 attribution cases on separate cores. Wall and CPU seconds sum five runs per geometry. Memory is maximum RSS per worker. These are single observations with extra validation in the candidates. Neither experiment demonstrated a speed gain.

| Pair and geometry | Wall s, control → trial | CPU s, control → trial | Peak MiB, control → trial |
| --- | ---: | ---: | ---: |
| Spread G2 | 142.78 → 151.55 | 142.67 → 151.26 | 99.42 → 100.49 |
| Spread rectangle | 81.33 → 84.60 | 81.06 → 84.25 | 79.46 → 79.51 |
| Restricted G2 | 144.21 → 152.15 | 143.96 → 151.89 | 99.41 → 100.73 |
| Restricted rectangle | 83.93 → 85.16 | 83.80 → 85.05 | 79.45 → 79.31 |

## Reproduction and next test

The [coupled storm replays](exchange.md) completed the proposed test and compared the cost of four exchange schedules.

The local archive `/home/workdir/scratch/blackwood-pore.6cyayiXl/pore.tar.gz` contains the decks, input hashes, earlier trace, scratch patches, analysis and evidence. From a fresh extraction on the study host run `bash reproduce.sh /home/workdir/wepp-forest-rs`. The scripts rebuild from `6c29f5d4` and compare the numerical tables with the archived results. In the tables, `base`, `control` and `immediate` are the reference, `full` and `all` spread access everywhere, `gated` is restricted, `up` changes upstream elements and `last` changes only OFE 8. The `isolated` rows reset every hour. The hourly flow field in the differences table sums rates across hours. Multiply by 3,600 s to recover volume.

Next, use the three dated events as a diagnostic reference. Start from matching soil and surface stocks. Exchange water with the soil during the hour as drainage actually opens space, reconcile every transfer once and retain hourly erosion and reporting. Compare hourly runon, peak time, detachment, deposition and delivery against both timing rules. This tests whether the lag introduced by spreading last hour's renewed space explains the storm changes. Keep the watershed and H roadmap on hold.
