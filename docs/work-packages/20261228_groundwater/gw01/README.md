# Where groundwater enters the channel matters for sediment

28 December 2026 · [Interactive comparison](../return.html) · [Groundwater package](../package.md) · [GW0 and the last OFE](controls.md) · [Methods](methods.md)

**Keep groundwater recharge separate from terminal lateral export.** A stream gauge can record nearly the same discharge while the channel bed experiences very different flows. In Blackwood with direct survey conductivity, moving the existing groundwater supply below the last reach raised total delivery by 0.072% and reduced total sediment export by 35.6%. The sediment deficit during large storms got worse.

The operator wants to locate groundwater return on physical grounds. This experiment supports distinguishing water that travels through a reach from water that emerges below it. It supplies no estimate of a spring fraction or a storage timescale. Keep R3 and the hillslope calibration fixed.

## A controlled comparison

Forest-RS 1.3.3 at `e9065ccf` used archived D6 HBP 2.2 passes. Every history started in January 1980. The local route preserved historical admission after groundwater forwarding. The other routes added half or all of this water once below the terminal channel, uniformly on the original day. No water was withdrawn from a new store. A separate control held the original intake trigger at zero local admission.

Blackwood D10 and D25 use the archived lower boundary and anisotropy 10 and 25. Rule uses D25 with direct survey conductivity and a 0.10 mm/h fallback. Cedar Map retains its mapped override. Comparing routes **within a row** isolates location. Comparing across rows also changes the antecedent wetness, other hill fluxes and the bed history.

### Full history

All volumes are million m³. The gauge receives the routed volume plus the direct gain. The last three columns are modeled total sediment in tonnes. Blackwood ends in 2025 and Cedar in 2003.

| Case | Local gauge | Bypass route | Gain | Bypass gauge | Local t | Half t | Bypass t |
|---|---:|---:|---:|---:|---:|---:|---:|
| D10 | 1,476.55 | 1,462.53 | 14.18 | 1,476.71 | 6,209.11 | 6,197.66 | 6,186.25 |
| D25 | 1,498.10 | 1,484.56 | 13.73 | 1,498.29 | 5,247.86 | 5,236.70 | 5,225.58 |
| Rule | 1,652.01 | 853.30 | 799.90 | 1,653.20 | 4,364.01 | 3,511.21 | 2,809.69 |
| Map | 1,363.75 | 1,126.29 | 237.46 | 1,363.75 | 737.30 | 723.14 | 710.63 |

For Rule, moving 799.90 million m³ leaves only 853.30 million m³ moving through the terminal reach. Gauge delivery rises by 1.19 million m³. Channel losses fall from 3.063 to 1.821 million m³. Changes in locally generated water and final storage account for the rest. Fresh erosion falls from 7,734 to 4,321 t and the ending loose inventory falls from 16,492 to 14,633 t. Both detachment and retention respond to reach hydraulics. The large difference in sediment is compatible with the near match in delivered water.

### Flow observations

Use 16,071 Blackwood days from January 1982 through 2025 and 7,942 Cedar days from January 1982 through 29 September 2003. Values below are m³/s except the dimensionless daily NSE. Seven-day minima can fall on different dates.

| Case | Mean obs | Local | Bypass | Low obs | Local | Bypass | NSE local | NSE bypass |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| D10 | 1.00281 | 1.01720 | 1.01731 | 0.01950 | 0.00048 | 0.00089 | 0.72895 | 0.72897 |
| D25 | 1.00281 | 1.03147 | 1.03160 | 0.01950 | 0.00046 | 0.00082 | 0.71161 | 0.71163 |
| Rule | 1.00281 | 1.13781 | 1.13861 | 0.01950 | 0.00014 | 0.00218 | 0.74432 | 0.74403 |
| Map | 1.80466 | 1.84136 | 1.84136 | 0.13997 | 0.22038 | 0.22018 | 0.56586 | 0.56590 |

Blackwood low flow remains too low. Under Rule the observed minimum ended on 2 October 2010 and the gauge-only minimum on 1 November 1988. Cedar low flow remains too high. The largest evaluated daily change under Rule was −0.01546 m³/s on 21 January 2012. At Cedar it was −0.00384 m³/s on 26 October 1994. Similar fit scores cannot establish where groundwater emerged. [Annual](results/annual.csv), [seasonal and period](results/periods.csv) and [largest daily differences](results/changes.csv) retain the signed changes and dates.

### Storm delivery

Daily suspended loads from USGS 10336660 cover 3,925 days through 29 September 1992. The 36 windows include 282 days. Historical wepp_260430 at `dac3c950` uses different snow and hillslope settings. All model totals include bedload. The modeled basin is 8.12% smaller than the gauge basin. We applied no area correction and retained estimated days. The comparison band is descriptive, with no known measurement-error bound for individual loads.

| Case | Storm local | Half | Bypass | Other local | Half | Bypass |
|---|---:|---:|---:|---:|---:|---:|
| D10 | 562.45 | 561.93 | 561.41 | 416.51 | 414.49 | 412.47 |
| D25 | 486.94 | 486.42 | 485.91 | 406.96 | 405.04 | 403.13 |
| Rule | 365.81 | 318.38 | 275.65 | 471.62 | 337.00 | 229.56 |

USGS recorded **13,237.64 t during storms and 1,409.74 t between them**. The historical model delivered 1,700.02 and 3,768.61 t respectively. Moving all groundwater below the network cut Rule export by 24.6% during storms and 51.3% between them. Under Rule, the 217 days in the first week following a window lost 50.15 t of export (119.49 to 69.34 t). The two large 1986 floods delivered 27.66 t locally and 22.49 t with full bypass, against 5,227.76 t suspended. Reducing the background transport does not supply the missing storm sediment.

Full bypass changed the ranks of 26 of 36 Rule storms by up to four places. Two D10 windows traded places and the D25 order was unchanged. Window 9 remained the largest simulated load in every route. No observed-load deficit changed sign and no event entered or left the comparison band. Only one D10 window and no D25 or Rule windows fell inside it.

[Window totals and peaks](results/events.csv) · [Ranking and band crossings](results/rank.csv)

**October 1982 check.** The USGS maximum over all of water year 1983 was [19.45 m³/s on 29 May](../../20261222_s8_blackwood/peaks.csv). The daily mean in window 7 peaked at 5.47 m³/s on 26 October. D10 reached 52.63 m³/s and wepp_260430 reached 250.30 m³/s on 25 October. Both exceed even the annual bound. Neither produced the measured 135.25 t suspended (15.03 and 20.39 t respectively). We have no instantaneous observation for that event. In March 1986 the opposite problem matters. Rule reached only 9.63 m³/s against 46.44 m³/s observed. Even without local groundwater the combined peak remained 9.63 m³/s. These storms require different explanations.

## Intake at zero

[WSHIRS](../../../../src/continuous/channel_water.rs) activates with warm rain, melt or any positive groundwater admission. With the branch off, arriving runon is offered to the soil and only rejected water returns. With it on, potential transmission loss limits intake. The [90 dry-reach cases](dry.csv) hold the 36 m² soil, weather and runon fixed while decreasing local admission and forcing both branch decisions.

With 1 m³ of runon and 1.04517 m³ of opening space, zero admission leaves no water to route. At 10⁻¹² m³ admission, 0.444325 m³ reaches routing. Forcing the branch on at exactly zero gives the same result to reported precision. This finite jump is numerical. For Rule the 46-year change attributable to switching is just −0.0575 t against −1,554.27 t from relocating water with the trigger held. The small aggregate effect leaves a real risk for dry reaches.

## Sediment sources

At Blackwood reaches 739 and 759, the selected 1986 windows show repeated movement of deposits. R3 computes a linear bare-bed erosion allowance and nonlinear pickup demand. Loose material can use up the opportunity for fresh erosion. Pickup can exceed the linear allowance because its driving stress has a different exponent. Counting gross pickup as new sediment would overstate the source.

**Window 26, D10 at 759.** Of 17.708 t deposited, 15.364 t was pickup that settled again, 2.337 t came from arrivals and 0.0073 t from fresh settling. Pickup returned 17.708 t to motion. Fresh erosion was 0.0114 t against 15.279 t of bare-bed allowance. Net export was 4.400 t, of which 4.195 t originated on hillslopes. Capacity rejection was negligible and the substrate reserve was far from exhausted. The [five-class balances](results/grains.csv) track hillslope and channel origins separately. The largest source or class reconciliation difference over 1,045,440 traced records was below 2 × 10⁻⁹ kg.

**Opening stocks matter.** Rule at 739 entered window 22 with 110.64 t loose and exported 32.02 t. Bypass entered with 96.66 t and exported 30.03 t. Resetting each interval to the reference bed, suspension and substrate use raised the bypass sum to 30.30 t. Restoring reference arrivals too raised it to 30.85 t. The remaining difference includes local discharge and retention. These [conditional replays](results/sources.csv) cannot be used as continuous budgets.

**Separate calibration check.** K2power4 doubles erodibility and sets the settling exponent to four. At 759 in window 26 it exported 43.96 t. Even with D10 openings and incoming grains it exported 34.94 t, with 30.54 t fresh erosion. The strong response persists at fixed incoming load. This is a reason to avoid using the setting to correct a basin-wide deficit.

**Spatial support.** For window 26, ten equal-grade sections changed the D10 export at 759 from 4.4002 to 4.4006 t. Applying the actual slope profile raised it to 5.3064 t. At 739 it moved from 38.841 to 37.990 t with local slopes. Subdivision alone explains little here. These [matched hydraulic tests](results/sections.csv) reset each interval, so they do not establish whole-history convergence.

**Reach 821.** Re-extracting the [original 30 m grid](../../20261228_sediment/spatial/terrain.csv) reproduced a 0.317 m rise to the next pixel and a conditioned fall of just 0.00043 m. A [finer USGS grid](results/finer.csv) falls 1.102 m between the same centers. The cross-section minima within 30 m fall only 0.343 m and rise again farther downstream. The sample line matters. Neither terrain product establishes a surveyed bed grade. Keep the current geometry pending independent evidence.

## Balances and next decisions

Across the 16 full routes, [checks](results/checks.csv) cover 76,520,304 reach-days. Maximum absolute daily network sediment residual was 1.55e-07 kg, maximum reported class error 9.9e-10 kg and maximum cumulative network error 2.51e-05 kg. The largest daily change in implied common hill supply was 0.532 m³. Independent [annual water balances](results/water.csv) closed within 0.774 m³ and 0.0182 parts per million across all 648 route-years. The local controls reproduced their archived budgets and checked output fields. Both pilots reproduced full daily histories through 1992. [Methods](methods.md) record a separate end-of-calendar discrepancy outside the shorter source windows.

1. Carry the [terminal split](controls.md#what-happens-in-the-last-ofe) into the GW2 fixture. Check the actual HBP 3.0 writer in GW5. D6 already competes restrictive-layer drainage with lateral loss in the last cell. Preserve the retained liquid and count bottom recharge once across all OFEs.
2. Before interpreting spring-fraction contrasts in GW6, resolve intake for dry reaches receiving runon at zero spring flow. Use matched opening states and continuity tests. Avoid any fitted activation cutoff.
3. Constrain release timing and location with recession, spring and gaining-reach evidence. Reassess the channel footer independently. Reserve South Fork Bull Run for transfer assessment. No Cedar sediment observations or new groundwater storage model were evaluated here.
