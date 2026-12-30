# R12a · Cedar Creek water pathways and sediment flushing

30 December 2026 · [Explore the hydrographs and sediment events](cedar-hydraulics.html) · [Methods and replay](methods.md) · [Earlier comparison](../r12/README.md) · [Campaign](../package.md)

**Counting half the mapped rubble as exposed rock increased the export of previously stored sediment in 289 of 296 date-matched episodes. The additional mass across those episodes was only 1.03 tonnes.** The model does release deposits from earlier years. Those deposits provided a small fraction of the simulated load at the Cedar outlet.

## Water first

The continental soil build C uses a uniform bottom conductivity of 0.10 mm/h. H restores the historical Cedar map, averaging 0.0592 mm/h. It retains the new profiles and fractional exposure. The same 1980–2003 gridMET weather drove all 864 hills. We evaluated the 22 years after initialization.

| Mean response | C · Uniform | H · Mapped |
| --- | ---: | ---: |
| Surface export, mm/year | 1,030 | 1,165 |
| Lateral export, mm/year | 1,229 | 1,378 |
| Groundwater recharge, mm/year | 767 | 476 |
| Soil water on 30 September, mm | 343 | 400 |
| Soil water on 30 November, mm | 695 | 730 |

On all [623 hills with a less conductive boundary](results/groups.csv), less water entered groundwater and more remained in the soil at the end of September. Those hills cover 79% of Cedar. The remaining 241 hills showed the opposite response. Their September soil water fell by 30 mm on average. A common conductivity can therefore misrepresent both groups even if annual discharge looks reasonable.

Annual delivery changed by only 7.4 mm, from 3,037 to 3,029 mm. The largest daily outlet increase occurred on 31 October 1994, when volume rose from 375,793 to 709,443 m³. The full-period water residual was −3.11 m³ over 1.378 billion m³ delivered. The largest absolute daily residual was 0.053 m³.

| Gauge comparison | C · Uniform | H · Mapped |
| --- | ---: | ---: |
| Daily NSE / KGE | 0.568 / 0.733 | 0.587 / 0.770 |
| July–September bias | +50.9% | +29.7% |
| Mean summer low week, observed 0.238 m³/s | 0.526 | 0.434 |
| Volume bias across all 100 flood weeks | −21.0% | −16.8% |
| Volume bias across 23 autumn flood weeks | −46.3% | −39.0% |
| Autumn bias for 22 weeks without estimates | −50.3% | −42.4% |
| Autumn peak-day bias | −62.1% | −55.1% |
| Missed autumn floods | 13 | 8 |

H increased weekly delivery in 22 of 23 autumn windows. It recovered the earlier D0 result (−39.7%) but left a substantial deficit. The day of the largest simulated flow within one day of the observed peak remained unchanged for every flood. On 25 November 1999, H reached 15.52 m³/s against 12.51 in C and 42.76 observed.

The original H deck stopped on an erosion calculation on hill 24. We restored earlier erosion inputs on that hill only and independently checked its water outputs over the full 24 years with a second erosion setting. See the [exception and exact failure](methods.md#water-experiment). We exclude H from the sediment interpretation.

## What the channel delivered

Use F → E to isolate the erosion lookup at identical discharge. Use E → C to test adding half of mapped rubble to exposure. All three runs use the same channel parameters. The table covers 1982–2003. An episode groups consecutive days above 1.8304 tonnes per day, the historical simulation’s 99th percentile.

| Outlet and channel measures | F · Earlier erosion | E · Outcrop only | C · Half rubble |
| --- | ---: | ---: | ---: |
| Hillslope input to channels, t | 472 | 18,274 | 18,024 |
| Gross pickup from channel beds, t | 1,293 | 1,597 | 1,665 |
| Net increase in channel bed storage, t | 887 | 13,228 | 13,006 |
| Outlet export on all days, t | 506 | 5,714 | 5,703 |
| Episodes | 36 | 301 | 305 |
| Episode export, t | 203 | 5,023 | 4,999 |
| From the bed at episode opening, t | 8.51 | 27.82 | 28.87 |
| Opening bed share | 4.18% | 0.55% | 0.58% |
| Episodes exporting at least 100 kg from the opening bed | 21 | 44 | 49 |
| Episodes exporting at least 1 t from the opening bed | 1 | 7 | 7 |

In E and C, 585 days exceeded the threshold in both simulations. C added eight days and lost two. When consecutive dates from either run are grouped together, 300 episodes overlap, five occur only in C and one only in E. Among episodes with identical first and last dates, C increased the opening bed contribution in 289 and reduced it in seven. Across all dates the extra 67.7 tonnes of gross pickup coincided with 10.8 tonnes **less** export. Pickup can involve repeated movement and redeposition of the same material.

The largest C episode ran **5–9 February 1996**. Of 146.96 tonnes at the outlet, 2.60 tonnes were on the bed at the start. Separately, 1.85 tonnes had been on the bed two water years earlier. These labels can overlap. Some reaches lost sediment during every C episode, but the combined bed gained mass in every episode. An outlet peak alone gives no measure of local scour.

Over all days in C, 18.83 tonnes of outlet sediment had been on a channel bed two water years earlier, including 17.27 tonnes of hillslope origin. That is 0.33% of all outlet export. The diagnostic misses material deposited and removed between snapshots and has no two-year label before October 1982. It measures prior presence on the bed, with no assumption of continuous residence.

## Decision

Use H as the next Cedar hydraulic reference. Compare a uniform 0.0592 mm/h boundary with the same map to isolate the role of spatial variation at equal mean conductivity. Keep sediment settings fixed. Then check the supply from hills before fitting channel delivery. The erosion lookup alone increased outlet export 11.3-fold. A compensating change in channel retention could mask that sensitivity.

There are no matched Cedar sediment measurements in this archive. A useful test in the Tahoe basins would combine measured discharge with the frequency and magnitude of sediment events, loads between events, and independent evidence of bed accumulation and depletion across years. Separate the delivery of newly eroded sediment from release of earlier deposits. Compare quieter years and flood years before calibrating channel erosion or settling.

## Evidence

[Discharge](results/discharge.csv) · [Monthly means](results/season.csv) · [Daily histories](results/daily.csv.gz) · [Annual budgets](results/annual.csv) · [Flood windows](results/floods.csv) · [Window scores](results/windows.csv) · [Low weeks](results/low.csv) · [Hill totals](results/hills.csv) · [Episode tracers](results/episodes.csv) · [Daily sediment tracers](results/sediment.csv.gz) · [Load statistics](results/loads.csv) · [Checksums](evidence.sha256)
