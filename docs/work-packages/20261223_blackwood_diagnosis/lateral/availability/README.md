# Blackwood · Hourly percolation and anisotropy

[Calibrated comparison with 260430](calibration.md) · [Original-weather report](availability.html) · [H572 and the prior storm](event.md) · [Reproduction](methods.md) · [Outlet scores](scores.csv) · [Seasonal water](water.csv)

**The hourly rule improves the spring hydrograph and weakens several large winter floods.** Raising anisotropy from 10 to 25 improves the overall daily fit under either vertical rule. The combination has the best full-record NSE and KGE among these four distributed runs. Its spring KGE is essentially tied with 260430. The remaining peak errors matter for sediment. The [production correction](adoption.md) adopts the hourly limit in both Rust modes and retains the original calibration defaults.

The [earlier column experiment](https://github.com/wepp-in-the-woods/wepp-forest-rs/tree/61eb01b8/docs/work-packages/20261223_lateral_hydraulic_gradient) suggested applying the water availability limit after converting conductivity to an hourly transfer depth. Here C applies that change only between layers. D keeps the historical calculation. Both retain the same bottom boundary, lateral rule and donor eligibility. The ratio changes only horizons originally set to 10. The meteorological inputs are the original Blackwood inputs. Every case begins in January 1980.

## Discharge against USGS 10336660

The table uses all 16,071 daily means in 1982–2025 and all 5,368 April–July days. Spring lag is the mean annual difference in discharge-weighted center of timing. Positive means later than observed. The two standard Rust rows provide a check on the original anisotropy experiment.

| History | Daily NSE | Daily KGE | Bias | Spring NSE | Spring KGE | Spring lag, days |
|---|---:|---:|---:|---:|---:|---:|
| Fortran 260430 | 0.5775 | 0.5923 | −27.0% | 0.4889 | 0.6161 | 3.78 |
| Standard 10 | 0.5230 | 0.5629 | −27.7% | 0.3693 | 0.5796 | 6.42 |
| Standard 25 | 0.5351 | 0.5773 | −27.2% | 0.3972 | 0.5976 | 5.87 |
| D10 | 0.5227 | 0.5614 | −27.8% | 0.3623 | 0.5765 | 6.55 |
| D25 | 0.5352 | 0.5760 | −27.2% | 0.3919 | 0.5952 | 5.97 |
| C10 | 0.5223 | 0.5518 | −26.5% | 0.4048 | 0.5918 | 5.78 |
| C25 | 0.5424 | 0.5769 | −25.7% | 0.4442 | 0.6162 | 5.04 |

At fixed ratio 25 the hourly rule reduced spring squared error in [34 of 44 years](water-differences.csv) and moved the spring center closer to the gauge in 33. The [20 largest spring events](floods.csv) improved in seven-day volume bias from −42.08% to −40.44%. Across all months the corresponding bias improved slightly from −61.47% to −60.75%, but peak daily bias deteriorated from −66.00% to −70.37%.

**December 31, 2005 dominates the November–December decline.** The [daily mean](outlet-events.csv) fell from 24.67 to 12.01 m³/s against 37.94 observed. This added 496.30 (m³/s)² to squared error on a day when the [entire season's net increase](differences.csv) was 440.71 across 44 years. The November–December NSE fell from 0.4847 to 0.3717. As a sensitivity check only, excluding that one day reverses the ordering to 0.2628 and 0.2851. Only 10 years improved in those months. On January 1, 1997 the same change reduced daily flow from 28.45 to 15.65 m³/s against 56.63 observed. The instantaneous peak fell from 108.33 to 36.13 m³/s. All days remain in the primary metrics.

## Where the water went

Annual average hillslope depths in mm over the scored period. Total delivery includes baseflow. Soil is mean profile storage. Rain plus melt averages 1,526.75 mm across the four runs. Changing either control can affect actual evaporation, infiltration and later states even with identical meteorological inputs.

| History | Surface | Lateral | Total delivery | ET | Mean soil |
|---|---:|---:|---:|---:|---:|
| D10 | 273.34 | 574.83 | 859.46 | 669.43 | 204.59 |
| D25 | 196.79 | 658.55 | 866.39 | 662.31 | 197.59 |
| C10 | 257.79 | 605.14 | 874.34 | 654.38 | 198.58 |
| C25 | 179.18 | 693.39 | 883.72 | 644.71 | 190.27 |

Increasing anisotropy in the original model shifted 76.55 mm away from surface runoff and added 83.72 mm to lateral delivery. Total delivery rose only 6.93 mm. Changing the vertical rule at ratio 25 added 17.33 mm to total delivery while ET fell 17.60 mm. Most of the annual gain is consistent with water escaping uptake. The [monthly results](months.csv) show a timing change too. At ratio 25 the hourly rule added about 12.24 mm to April–May delivery and removed about 5.03 mm from June–July.

The [pass comparison](sensitivity.csv) shows where H572 generalizes. All 597 hills with edited soils had a different pass when the original model used 25. Under the hourly rule, 589 of those 597 still changed. The [eight unchanged hills](anisotropy-hills.csv) were 18, 37, 79, 105, 219, 408, 572 and 599. Together they occupied about 0.13% of the basin. The four unaffected ratio-1 hills gave identical passes within both pairs.

## Why H572 matters

The lower flow on H572 during May 19 masks a **larger seven-day export**. At ratio 10 the hourly rule cut its May 19 delivery from 14.07 to 8.95 mm, but raised its May 16–22 delivery from 22.48 to 68.53 mm. Across the watershed the same change increased both May 19 delivery (21.24 to 22.63 mm) and seven-day delivery (101.55 to 105.33 mm). At ratio 25 watershed delivery increased from 24.56 to 26.62 mm that day and from 111.38 to 119.94 mm over the week. These are hillslope inputs to routing.

In the [hourly trace](event.md), May 18 supplied 106.17 mm. The original calculation held water near the surface, where the May 19 pulse could fill the second layer and activate the first layer. With the hourly rule the water had already penetrated deeper. Only the inherited profile and inherited vertical rule together produced shallow lateral flow in the fixed-input experiment. The 51.55 mm hour-14 transfer came from switching rules mid-event. The continuously propagated result was 10.45 mm. The actual lateral withdrawal cap never bound at any of the four traced OFEs in 46 years. Both models can balance the same amount of water while putting it in different layers.

## Sediment and next check

From January 1982 through September 29, 1992 the gauge recorded 14,647 t of suspended load. [Simulated exports](sediment.csv) were 661 t in D10, 597 t in D25, 707 t in C10 and 645 t in C25, compared with 3,376 t in 260430. Every distributed case fell below half the observed load in all 36 event windows. The quantities differ in scope. No sediment coefficients were fit.

For flood attribution, trace the December 2005 and January 1997 floods through the same paired histories. Check opening storage, surface delivery, lateral delivery and the recession at fixed channel settings. The hourly comparison demonstrates sensitivity to discretization. The observations do not resolve which vertical profile is correct.
