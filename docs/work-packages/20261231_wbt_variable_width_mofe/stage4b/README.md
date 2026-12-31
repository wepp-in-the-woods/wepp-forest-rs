# Cedar Creek · Does flow convergence bring water back to the surface?

[Interactive report](cedar.html) · [Methods and replay](methods.md) · [Study data](data.json) · [Campaign](../package.md)

Stage 4b, 31 December 2026 · Peridot 5879f46 · Forest-RS 393823976 · Experimental WBT terrain · Complete 1980–2003 histories

**Yes, locally.** At the first pronounced constriction on two forested hills, the G2 profile redirected more subsurface water to the surface. The largest basin response came from reduced intake into wetter soil. More water reached the gauge during autumn floods, but most normalized hydrographs moved farther from the observed shape. Keep G2 experimental.

## Where the response starts

Compare hill 698 (WBT 3021) against its equal-width counterpart at 10/1. Both have five bands, the same slopes, the same assigned materials and a 2.99 ha footprint. On the G2 profile, OFE 3 is 52.3 m wide and OFEs 4 and 5 are each 9.7 m wide. The control is 44.7 m wide throughout.

| October 24–30, 1994 | Equal width | G2 |
| --- | ---: | ---: |
| Lateral water entering OFE 4, m³ | 229.9 | 303.0 |
| Mineral return from OFE 4, m³ | 35.1 | 240.1 |
| Lateral water entering OFE 5, m³ | 188.3 | 63.9 |
| Mineral return from OFE 5, m³ | 20.0 | 13.9 |
| Surface water leaving the hill, m³ | 316 | 2,115 |

The volume entering the first narrow band increased while the amount continuing underground fell. A toe-only diagnostic would miss where the water came up. Narrowing both concentrates the incoming volume and limits the saturated volume that can pass through the receiving cross-section. Across the 23 autumn weeks, mean empty pore depth at the toe fell from 39.1 to 1.0 mm. Its receiving area fell from 5,980 to 1,300 m², so local depth and total volume tell different stories.

The same pattern occurred on side hill 682 in October 1994. Return rose from 23 to 107 m³ in OFE 4 and fell from 33 to 13 m³ at the toe. Hill 672 widens overall, yet the last transition narrows from 212 to 65 m. The shape of the whole profile matters.

Surface export on 698 reversed in November 1999, from 6,747 m³ at equal width to 4,423 m³ in G2, even though internal mineral return increased. Released water can infiltrate again. Width also redistributes area among the assigned soils, rock fractions and slopes. These are controlled model comparisons. They do not demonstrate positive pressure head or measured saturation in the field.

## From hills to the gauge

Nearly identical total pore capacity, 919.6 versus 919.1 mm, accompanied very different soil stocks. At 10/1, the mean stock increased from 673 to 756 mm. The basin entered the average autumn flood week with 275 mm of empty space in the rectangle and 172 mm in G2. Gross mineral intake fell by 36.1 mm and mineral return increased by 4.7 mm. Net liquid changed by 0.01 mm. Surface and in-transit storage retained an additional 0.35 mm. Together these terms explain the 40.4 mm greater surface export. Lateral export fell by 15.0 mm. These are [paired accounting terms](results/exchange.csv). They do not assign origin to individual gauge flows.

| 23 autumn floods | Rect 10/1 | G2 10/1 | Rect 25/1 | G2 25/1 | TOPAZ 75% · 30/1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Volume bias | −38.7% | −24.6% | −38.6% | −27.1% | −27.6% |
| Gauge peak-day bias | −54.4% | −39.2% | −55.1% | −42.0% | −44.7% |
| Following three days | −51.7% | −51.2% | −44.1% | −44.1% | −36.5% |
| Missed floods | 8 | 5 | 8 | 5 | 8 |
| Daily MAE, m³/s | 2.99 | 3.03 | 2.80 | 2.73 | 2.55 |
| Shape error, lower is better | 0.226 | 0.267 | 0.191 | 0.219 | 0.195 |

G2 increased seven-day volume in 20 of 23 windows at each ratio. Shape error increased in 19 weeks at 10/1 and 18 at 25/1. Removing the one autumn week with estimated observations retained the direction of the volume change. Across all 100 floods, G2 improved aggregate volume bias at 10/1 from −16.9% to −5.3%, while daily MAE rose from 2.48 to 2.84 m³/s. The corresponding 25/1 changes were −19.0% to −10.2% and 2.22 to 2.46 m³/s. The full series, seasonal and low-week measures are in the report.

- **October 1994.** At 10/1 the local response on 698 did not extend to the full basin. G2 still had 494 mm of empty soil space at the start of the week. The gauge reached 22.12 m³/s against 2.71 for the rectangle and 2.88 for G2. G2 weekly delivery actually fell from 0.656 to 0.632 million m³ versus 3.490 million observed. On October 31, one day outside the scored week, G2 reached 11.46 m³/s versus 11.10 observed. The modeled soil had wetted considerably and the new liquid pulse was larger, so this comparison cannot isolate antecedent wetness alone.
- **November 1999.** G2 entered the week with 148 mm of empty space. Observed mean discharge on November 25 was 42.76 m³/s. G2 increased the modeled value from 16.61 to 25.27 m³/s. Volume increased from 3.184 to 4.423 million m³ against 7.227 million observed. G2 delivered 1.123 million m³ in the following three days against 2.444 million observed.

The WBT comparison changes median profile length from 77.8 to 347.0 m, OFE count from 1,878 to 3,178 and the number of hills with multiple mineral soil assignments from 259 to 453. Even widening side hills produced more surface water. Only the six equal-width controls hold G2 lengths and band assignments fixed. The archive is a useful historical benchmark with different soil depth, terrain, network and solver revision.

## Sediment, cost and decision

| 1982–2003 annual means and 24-year execution | Rect 10/1 | G2 10/1 | Rect 25/1 | G2 25/1 |
| --- | ---: | ---: | ---: | ---: |
| Gauge delivery, mm/year | 2,929 | 2,919 | 2,930 | 2,919 |
| Hill sediment, t/year | 931 | 4,337 | 546 | 2,747 |
| Outlet sediment, t/year | 492 | 2,174 | 294 | 1,380 |
| Hills summed CPU hours | 10.53 | 27.61 | 8.62 | 23.09 |
| Hills summed wall hours | 10.63 | 27.90 | 8.71 | 23.33 |
| Largest hill RSS, MiB | 85 | 108 | 82 | 106 |
| Network wall seconds | 275 | 313 | 269 | 302 |
| Network CPU seconds | 2,164 | 2,414 | 2,111 | 2,339 |
| Network RSS, MiB | 4,606 | 7,512 | 4,231 | 7,777 |

The source ledger traces the extra outlet sediment to hillslope material. Channel-origin export declined in both comparisons. This is an important sensitivity, with no measured sediment series in the study. Seven original histories stopped on sediment checks. All four treatments on those six hills use the same earlier erosion settings. The [exception audit](methods.md#erosion-exceptions-and-transfer-audit) verified all water transfers and documents the separate peak-reporting differences. The results cannot qualify the original erosion settings.

All 3,372 selected histories including diagnostic controls passed their internal balances. The largest daily basin water discrepancy was 0.091 m³ or less. The largest daily network sediment discrepancy was below 2.3 × 10⁻⁸ kg. The wet hill 482 used 349 versus 625 CPU seconds at 10/1. The [cost table](results/performance.csv) includes the diagnostic build, shared host and fixed 10-thread network routing. Concurrent hill times are summed worker times. The original uninstrumented hill 1 comparison took 64.1 versus 186.4 wall seconds.

**Stop for operator review.** Keep the existing geometry available. Before considering adoption, test whether the increase in sediment and weaker recession recur at Blackwood. Retain width controls and the original soil depth. A basin-wide equal-width G2 control would be the cleanest way to separate the influence of length and segmentation from width. No further study, calibration or default change is authorized by this report.

## Evidence

- [Hills and controls](results/hills.csv) · [Geometry groups](results/groups.csv) · [Water exchanges](results/exchange.csv) · [Paired effects](results/interactions.csv)
- [Gauge series](results/gauge.csv) · [Events](results/events.csv) · [Flood scores](results/floods.csv) · [Daily scores](results/scores.csv) · [Low weeks](results/low_weeks.csv)
- [Annual balances](results/annual.csv) · [Seasonal series](results/monthly.csv) · [Ledger checks](results/audits.csv) · [Run hashes](results/manifest.csv) · [Erosion comparisons](results/retries.csv)
