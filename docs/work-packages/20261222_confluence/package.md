# Distributed tributaries at a confluence

**Passed · 22 December 2026.** Keep the existing 2 m hillslope model,
MC4 routing and R3 sediment calculations. Both networks transferred
water and all five classes in the correct ten-minute intervals. The 36
watershed products were byte-identical with one and eight workers.
Production code and model defaults stayed unchanged.

[Full histories](totals.csv) · [Selected dates](events.csv) ·
[Largest daily differences](largest.csv) · [Reproduction](methods.md)

| Tributaries in head order | 485 + 459 | 1143 + 925 |
|---|---:|---:|
| Calendar | 2000–2015 | 2020–2025 |
| Days | 5,844 | 2,192 |
| Midnights with flow from both heads | 3,324 | 1,662 |
| Baseflow admitted at heads, m³ | 0 | 2,392.31 |
| Baseflow admitted at junction, m³ | 12,149.63 | 0 |
| Water at outlet, m³ | 260,867.53 | 444,770.30 |
| Hillslope sediment, kg | 0.00243 | 3,208,779.72 |
| Fresh channel erosion, kg | 12.91 | 98.72 |
| Sediment at outlet, kg | 4.15 | 1,347,329.09 |
| Final loose bed, kg | 8.76 | 1,861,549.35 |

## What happened at the junction

- **Groundwater entered once.** The smaller drainage areas were 0.586 and
  0.499 ha. The combined reach exceeded the 1 ha threshold at 1.147 ha
  and received both daily contributions. The larger pair admitted each
  contribution at its headwater. All three inlet volumes matched the
  reconstructed rates in all 1,157,184 ten-minute intervals
  across the two histories.
- **Midnight transfers stayed continuous.** On 2023/344 the larger network
  closed with 159.476 m³ of water and 5,657.777 kg in suspension.
  Both tributaries were flowing. Their shared endpoints carried into
  2023/345 at 0.062979 and 0.005218 m³/s. Water storage, bed mass and
  suspension carried across every date exactly by reach, origin and class.
- **The largest load stayed accounted for.** On 2025/352 the hillslopes
  exported 187.60 tonnes. The two upstream channels delivered 80.753 and
  0.110 tonnes to the junction. The outlet exported 80.401 tonnes.
  The balance includes channel erosion and changes in the loose bed and
  suspension. The smaller network illustrates why fresh channel erosion
  matters even when very little soil leaves the hillslopes.
- **Rounding stayed small.** The largest difference from adding the two
  upstream rates in single precision was 5.59 mL in one ten-minute
  interval. Over the full histories the larger absolute water residual
  was 0.130 L and the larger sediment residual was 7.01 × 10⁻⁸ kg.
  No accepted flow, water storage or reported sediment stock went negative.

These are controlled networks. Each hill retained its own weather.
Three identical Grand Lake channels used the first hill's climate.
The junction had no local hill. The example's 900 m erodible depth
left ample substrate. This verifies numerical transfer under those
conditions. Field accuracy and exhaustion remain outside this check.

## Next action

Run one intact small watershed with side inflow and multiple junctions.
The [Kamloops case](../20261212_watershed_validation/networks.csv)
(`edde-ca-20261014`) has 53 hillslopes, 21 channels and one full year.
Verify its current inputs and hourly eligibility first. Follow the
distributed hillslopes through pass generation, routing and published
outlet reports with the original network. Keep optimization, the full
archive, A06, H2637 and P181 deferred.
