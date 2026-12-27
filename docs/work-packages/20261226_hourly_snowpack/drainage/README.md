# Can earlier lateral drainage explain Cedar’s October flood?

27 December 2026 UTC · [Interactive drainage comparison](drainage.html) · [Design](plan.md) · [Methods and reproduction](methods.md) · [Hourly snowpack](../package.md) · [Kcb sensitivity](../kcb/README.md)

**Requiring saturated soil underneath a donor suppresses early lateral flow. Removing that condition explains only part of Cedar’s October shortfall.** Most of the additional delivery comes from allowing wet layers to drain sideways above unsaturated soil. Giving both directions access to the same water adds much less. A separate numerical problem appears when the experimental calculation lets a full layer request water it immediately returns.

Keep **Cedar Kcb 0.80** for this investigation. Blackwood stays at 0.95 with S12 precipitation ×1.20. The same drainage equations run in both basins. The controls use source soil hydraulics, partial depths, active frost, same-layer lateral transfer and the hourly snow candidate. All comparisons here are experimental.

## What the complete histories show

Distributed results for 44 Cedar and 31 Blackwood hillslopes. All values are mm over the sampled area. Delivery is terminal surface, lateral and groundwater export before channel routing. The [event table](events.csv) includes October 27 separately. The first two columns below cover October 26–27 together.

| Trial | Oct 1994 Cedar lateral | Oct delivery | Nov 25, 1999 Cedar delivery | Jan 1, 1997 Blackwood lateral | Jan delivery |
| --- | ---: | ---: | ---: | ---: | ---: |
| Control | 1.22 | 7.45 | 54.17 | 23.03 | 233.15 |
| Local withdrawal from supported layers | 1.22 | 7.45 | 54.30 | 22.80 | 233.41 |
| Open lateral drainage above unsaturated layers | 5.78 | 12.02 | 48.13 | 22.75 | 232.72 |
| Joint vertical and lateral requests | 6.38 | 12.70 | 47.94 | 11.49 | 231.80 |
| Power function for lateral conductivity | 3.07 | 9.58 | 58.03 | 11.67 | 233.34 |
| Room available below limits joint requests | 6.40 | 12.63 | 47.78 | 22.75 | 232.70 |

**October.** Opening lateral drainage gained 4.57 mm of delivery. Adding simultaneous competition and limiting vertical requests to the space below gained another 0.61 mm. Almost the entire 5.18 mm combined gain came from lateral flow. Even so, the profile gained 251.16 mm from 266.63 mm of liquid input. The October 27 peak day rose from 5.65 to 8.54 mm. [Daily histories](daily.csv) show the timing.

For scale, the [Cedar gauge](../n5/cedar.csv) averaged 1.70 and 22.12 m³/s on October 26 and 27. Integrating the unrounded means over the [20.538606 km² gauge basin](../../20261214_cedar_calibration/package.md) gives 100.18 mm over two days. Even keeping every sampled terminal layer at full conductivity would allow only 24.17 mm of lateral flow under these gradients and lengths. That ceiling applies to one pathway. Contributions from upstream storage, groundwater, surface runoff, the rest of the basin and channels preclude an outlet error estimate from this sample.

**November.** The same Room experiment started with 19.47 mm less full-profile water than Control, including 13.91 mm less at 600–1,400 mm. On the wet day, soil gained 6.27 mm more, lateral delivery increased by 1.33 mm and surface flow fell by 7.71 mm. Total delivery fell 6.39 mm. The observed November flood was already underpredicted in [earlier routed work](../n5/README.md). This response warrants caution.

**Blackwood.** Simply combining the requests removed 11.53 mm of lateral delivery and added 10.19 mm of surface flow on January 1. Total delivery obscures that exchange. The Power experiment has the same problem. Accounting for available space below restored lateral flow to within 0.28 mm of Control and total delivery to within 0.46 mm. Standard hydrology confirmed the event directions for Room. Cedar delivery went from 6.43 to 11.66 mm in October and 57.00 to 50.78 mm in November. Blackwood went from 225.39 to 225.16 mm.

## Why vertical competition can be misleading

In [Cedar hill 1’s contact ledger](faces.csv), 1,215.46 mm moved down across 1,400 mm over the October storm. Redistribution sent 1,213.14 mm back. Net transfer was 2.33 mm. The bottom cell drained 2.29 mm to bedrock. The large gross flux represents repeated internal transfers. It did not create or lose that much water.

The control computes lateral drainage after redistribution. Capping its downward transfers by receiving space alone changed terminal October lateral delivery by just 0.00022 mm on [matched hourly stocks](matched.csv). In contrast, Joint used the gross downward request to shorten the time available for lateral drainage. At Blackwood, this reduced matched terminal lateral flow from 23.03 to 11.51 mm. Room restored 22.85 mm. This is a failure of the experimental sharing rule when the receiving constraint is omitted. No production repair follows from it.

Three checks isolate the mechanism.

1. **Closed lower boundary.** In the [analytical recession](benchmark.csv), a full, sealed lower layer cannot accept any net transfer. For a 100 mm upper stock and 2 mm/h maximum lateral flux, exact one-hour lateral loss is 1.9670 mm regardless of vertical conductivity. With a 100 mm/h downward request, Joint gives 1.1765 mm and Room gives 2.0000 mm. Both approach 1.9673 mm at 30-second steps.
2. **Identical hourly stocks.** With the same opening conditions and potential rates, vertical priority gives 6.27 mm of terminal October lateral flow and joint access gives 6.59 mm. Removing the support condition after vertical drainage gives 5.95 mm versus 1.22 mm with support. Applying the soil power exponent gives 2.96 mm with the existing reserve and 3.00 mm with the field-capacity reserve. The response here mainly reflects the conductivity curve.
3. **Carrying stocks between hours.** In the [refinement test](refine.csv), Cedar hill 1 October lateral flow at 30-second steps was 1.00 mm under Control, 6.20 under Open and 6.21 under Room. For Blackwood hill 1 OFE 2, Joint changed from 10.42 mm hourly to 14.04 mm at 15-minute steps. Room gave 14.04 mm at both intervals. This test prescribes incoming water. Only the complete histories recalculate upstream delivery.

## Persistence and limits

The [annual budgets](budgets.csv) and [individual years](years.csv) show little loss of summer uptake in Room. Cedar’s July–September mean fell from 273.78 to 273.51 mm. September deep water fell from 195.66 to 191.59 mm. Mean annual delivery increased by 0.97 mm at Cedar and 0.33 mm at Blackwood. In contrast, unconstrained Joint shifted roughly 128 mm/year out of Blackwood lateral flow and added 120 mm/year to surface flow. Room’s largest daily difference in Blackwood delivery was −1.57 mm on January 2, 1997. Maximum daily area-mean SWE change with Room was below 0.00012 mm in both basins.

Across [50 gauge-centered Cedar validation windows](windows.csv), Room changed seven-day delivery by −0.90 mm on average, ranging from −11.75 to +6.52 mm. One peak day moved. Across Blackwood’s 50 all-season windows the mean change was +0.03 mm, ranging from −1.53 to +0.93 mm. One peak day moved. The October case predates Cedar validation. Its improvement does not generalize to every flood.

**Checks.** All 150 archived control passes matched byte for byte. The [900-history audit](passes.csv) includes 750 experimental histories. All distributed surface, soil, link, lateral and hill identities met their run-specific bounds. Maximum absolute daily discrepancy was below 2.89 × 10⁻¹⁰ m³ and maximum absolute cumulative drift below 2.46 × 10⁻⁷ m³. Reconstructed stock and uptake gaps were below 0.000071 and 0.000059 mm. Annual liquid less ET, terminal delivery and profile storage change left at most 0.068 mm/year including changes in other stores. The [independent event reconstruction](reconstruction.csv) matched 47,232 distributed OFE-hours to within 0.000001 mm for the checked states and fluxes. The [standard precision issue](../donor/README.md#standard-mode-numerical-finding) remains open.

## Next decision

The [spacing follow-up](../spacing/README.md) now covers the uniform slopes and the archived hillslope contributions. Full coupled regrouping remains open.

Keep Open as a simple diagnostic and Room as a comparison for testing the receiving boundary. Set aside unconstrained Joint and Power. Their pathway shifts confound interpretation. No coefficient tuning or user-selectable drainage choices are justified here.

Next test **sensitivity to OFE length**. The lateral rate still divides by OFE length. Compare equivalent slopes at fixed physical routing resolution, with the same incoming water and rooting, then check whether early response is concentrated in shallow or convergent terrain. Keep the wet November storm and Blackwood as checks on compensation. Require independent evidence for hydraulic connectivity and [routed Blackwood qualification](../qualification.md#shared-melt-physics-and-blackwood-protection) before adoption. No production, fire, sediment or channel changes were made.
