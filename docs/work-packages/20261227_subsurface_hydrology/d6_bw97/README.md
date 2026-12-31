# Blackwood 101 and 561 • January 1, 1997

28 December 2026 UTC · [D6 handoff](../package.md#current-handoff) · [Replay and checks](methods.md) · [Geometry sensitivity](../d6_volumes/README.md)

**The same drainage change moved runoff in opposite directions.** Hill 101 entered the storm with more empty soil storage under D6. Hill 561 filled its shallow profile early, then accepted less water each hour because D6 drained it more slowly. The 95% percolation override had almost no influence on these two flood responses.

These are simulated hillslope exports before channel routing. Both experimental arms use the same weather, hourly Harder–Pomeroy partition, snowpack, thaw correction, Blackwood calibration and original surface geometry. “Inherited” below refers to the soil calculation. Each hill has a single OFE, so neither the lateral receiver rule nor a three-column reconstruction can explain the difference. There are no measured hydrographs at these individual toes.

![Hourly soil intake, surface discharge and lateral water removal by depth. On 101 intake differs sharply in hour seven. On 561 it differs throughout the early storm. D6 shifts withdrawals deeper on both hills.](flood.png)

## A flood volume change can leave the peak intact

| January 1, mm except rates | 101 inherited | 101 D6 | 561 inherited | 561 D6 |
| --- | ---: | ---: | ---: | ---: |
| Opening total soil water | 503.43 | 491.81 | 112.92 | 113.92 |
| Precipitation | 169.92 | 169.92 | 239.64 | 239.64 |
| Rain and snowpack release | 221.78 | 221.78 | 303.89 | 303.89 |
| Net surface supply | 221.09 | 221.09 | 303.69 | 303.69 |
| Accepted infiltration | 178.51 | 188.36 | 116.27 | 111.73 |
| Direct surface export | 42.59 | 32.73 | 187.42 | 191.96 |
| Soil return to surface | 0 | 0 | 0 | 0 |
| Lateral export | 75.05 | 72.64 | 125.16 | 120.40 |
| Total delivery including groundwater | 117.65 | 105.39 | 312.58 | 312.35 |
| Peak hourly runoff, mm/h | 16.72 | 16.76 | 21.90 | 22.21 |
| Rolling five-minute direct peak, mm/h | 20.03 | 20.03 | 27.85 | 27.85 |

[Event totals and peaks](event.csv) · [Hourly water ledger](hourly.csv) · [Autumn through January](daily.csv)

The largest hourly peak of January 1–7 occurred in hour 10 on January 1 in all four source runs. By then a similar volume was entering the soil each hour within each pair. The earlier [refined-grid study](../d6_diagnostic/README.md) found its larger pulse on January 2. Keep that result tied to its geometry. In this comparison the seven-day surface change was −9.01 mm on 101 and +7.83 mm on 561.

## Hill 101 • The difference was already in the top 400 mm

The 970 mm soil profile started October with nearly identical total water. On November 17–21, with the same intake, D6 exported 8.80 mm more lateral water. The inherited model took all of its lateral water from below 600 mm during those five days. D6 was already withdrawing water from the upper layers. By November 30 the D6 profile held 9.96 mm less water. December widened the difference to 11.62 mm.

At midnight on January 1, **4.29 mm** of that difference was in the upper 200 mm and **7.33 mm** in the 200–400 mm layer. Every deeper layer was full in both runs. Exchanging only the 200–400 mm liquid increased D6 runoff by 6.69 mm. Exchanging all water below 400 mm changed nothing.

Both runs accepted all of the first six hours of net input. In hour 7 the top two layers could accept 5.81 mm under inherited drainage and 15.96 mm under D6. They used all that space. Most of the extra water left on the inherited surface in hour 7 reached the toe in hour 8, when runoff was 8.61 versus 0.04 mm. By hour 10 intake was 3.31 versus 3.27 mm. The large difference in total runoff had little effect on the peak.

## Hill 561 • How quickly the soil reopened mattered more

The 380 mm profile had a full 180 mm bottom layer and zero basal drainage. D6 had been drier on December 29. It exported 5.47 mm less lateral water on December 30–31, and started January 1 with 1.00 mm **more** water than the inherited calculation.

Both accepted 27.42 mm in hour 1. In hour 2 the inherited soil accepted 11.53 mm and D6 accepted 9.62 mm. By hours 6–10, lateral drainage reopened about 5.94 versus 5.64 mm of space each hour. Intake tracked that space. Over the day, D6 lost 4.77 mm less through lateral drainage and exported 4.54 mm more on the surface. The total delivery difference was only −0.23 mm. That cancellation could conceal a change in erosion forcing.

The inherited calculation attributed 67.58 mm of lateral demand to the bottom layer, pooled the demand and took **zero** water from that layer. It took 97.93 mm from the upper 100 mm. D6 withdrew 67.58 mm at depth and 17.19 mm from the top. Incoming vertical water replenished the deep withdrawal. This changes where the soil can accept the next hour's water.

[Antecedent layer budgets](antecedent.csv) · [January 1 contact totals](contacts.csv) · [Hourly native layers](layers.csv)

## Exchange experiment

We exchanged the ice-free layer liquid profiles just before January 1 in both directions. The [four combinations](effects.csv) separate the effect of opening liquid from everything retained with each driver, including its storm drainage and other inherited states. Values are surface runoff in mm.

| Hill | Inherited with own liquid | Inherited with D6 liquid | D6 with inherited liquid | D6 with own liquid |
| --- | ---: | ---: | ---: | ---: |
| 101 | 42.59 | 32.16 | 43.32 | 32.73 |
| 561 | 187.42 | 188.36 | 191.05 | 191.96 |

Averaging over both substitution orders gives **−10.51 mm from opening liquid and +0.65 mm from the remaining differences** on 101. On 561 the split is **+0.92 and +3.62 mm**. These controlled substitutions establish numerical sensitivity. They cannot identify which profile is closer to field conditions.

## The switch and the large internal fluxes

At 600 mm on 101, the inherited routine moved 2,419.20 mm down and 2,419.18 mm back up in one day. Only 0.019 mm moved down on net. At 200 mm on 561 it moved 710.82 mm each way. The routine drains donors first, then pushes excess back up through full receivers. Those gross transfers can count the same water repeatedly. D6 constrains percolation by simultaneous receiver capacity and lateral loss. At those contacts it moved 6.33 and 67.58 mm down, respectively, with no upward redistribution. The lateral exits at depth account for the larger net downward movement.

The inherited 95% comparisons selected full conductivity in 131 of 168 interior contact-hours. In 108 the donor was already at or above its storage limit. In the other 23 the unsaturated power law could still transfer all available surplus. [Independent reconstruction](percolation.csv) reproduced all 168 transfers without either override. Bypassing both comparisons on January 1 reproduced every archived output file. Bypassing them from January 1980 changed January 1 surface export by +0.00275 mm on 101 and zero on 561. The [earlier timestep sensitivity](../d5_rule95/README.md) still applies in its tested cases.

## Decision

**Retain compact D6 on the source grid.** Its local lateral withdrawals and receiver limits give a clearer water budget. The flood evidence supports retaining those features. It gives no reason to retune the saturation threshold, snow phase or precipitation. The [paired standard histories](standard.csv) agree on the direction of the January 1 surface changes (−9.99 and +3.36 mm). Absolute runoff remains sensitive to the surface model, especially on 561.

The larger uncertainty for erosion on 561 is the representation of its flatter toe. The [separate eight-volume experiment](../d6_volumes/README.md#where-the-flatter-terrain-sits) changed January 1 runoff from 178.63 to 272.14 mm by varying just the subsurface grade along the profile. That experiment exceeded the runtime budget. Preserve the limitation when interpreting management effects. These results complete the two missing source-hill traces. Production migration, sediment qualification and finer coupling remain on hold.
