# R13 · Blackwood reference and climate verification

30 December 2026 · [Campaign](../package.md) · [Methods and commands](methods.md) · [Protection decision](plan.md) · [Private Forest deployment](../r12_refresh/README.md)

**The historical replay reproduces through the outlet. The installed climate generator fails three of twelve Blackwood pairs.** Hold the preset for review. The reference and input checks below support a later comparison. They do not establish that the new soils protect discharge, snow or sediment.

## The historical control

Use [GW8 Rule f100](../../20261228_groundwater/gw8/README.md) from January 1980 through December 2025, including initialization. The 601 hills, 2,335 OFEs and 315 channels retain the historical Daymet text files with precipitation ×1.20, management, Kcb 0.95, initial saturation 0.75, distributed D6, frost, Harder–Pomeroy at zero offset and the hourly single-layer pack. Shallow storage is 100 mm with 30-day turnover and full local return. Cedar's seepage and anisotropy experiments do not enter this reference.

The [hill audit](results/historical.json) found 601 byte-identical HBP files across 10,098,002 hill-days with the refreshed Forest revision 5c7f9717. The largest absolute hill water residual was 7.24 × 10⁻¹⁰ m³. All five water checks passed. Across 523,010,520 hourly pack calls the maximum mass discrepancy was 4.45 × 10⁻¹⁶ m and the maximum energy discrepancy was 5.56 × 10⁻¹⁷ m of melt equivalent. Rebuilding daily recharge by receiving channel gave a maximum difference of 9.10 × 10⁻¹³ m³. Reconstructed sediment input agreed within 7.0 × 10⁻¹⁰ kg per day.

The [fresh WEPPpy receipt](results/publication.json) covered 10,098,002 decoded records identical to the archive. The [new route](results/route.csv) reproduced all 17 watershed Parquet files byte for byte, including the gauge intervals, groundwater stores and sediment budgets. The largest absolute daily basin water residual was 0.244 m³ and the signed sum was −2.63 m³. The maximum daily network sediment residual was 6.31 × 10⁻⁸ kg. The 46-year source residual was 1.61 × 10⁻⁵ kg. The routing run used 319.74 s wall time, 2,315.90 s CPU and 543 MiB peak RSS while other work was running.

[Annual and seasonal accounting](results/reference.csv) gives 123.1 mm/year of hill surface export, 572.8 mm/year of lateral export and 656.3 mm/year of basal drainage. The groundwater store returned 439.9 mm/year through ordinary release and 222.2 mm/year through overflow. It also received channel recharge. Counting bottom drainage and subsequent groundwater return together would double count water. Gauge delivery was 1,351.6 mm/year. The [January 1997 week](results/january.csv) retains the two successive daily means of 55.50 and 35.07 m³/s. The table separates hill inputs from channel outputs. It does not tag the origin of water at the outlet.

The [observation checks](observations.py) reproduced the seven discharge masks, three sets of 50 flood windows, five half-hour panels, 144 grid comparisons and 299 station–proxy years. Suspended sediment spans 3,925 days through 29 September 1992. Keep the 36 original variable-duration storm windows covering 282 days. The seven-day flood windows answer a different question. The native wepp_260430 history remains available in the frozen D7a and sediment tables.

### Signed ET in the archive

The [39 affected dates](results/et_days.csv) include 3,807 OFE-days across 112 hills with negative reported soil evaporation. On 2,303 of those OFE-days reported plant transpiration is also negative. Every affected record matches the GW8 archive. The signed total is −1,491 m³, or −0.056 mm over 46 years. We retained it in the ledger.

The first example is hill 314, OFE 1, 18 February 1980. The archived climate gives Tmax −0.7 °C, Tmin −2.3 °C and dew point −0.4 °C. The reported plant and soil fluxes are −0.01533 and −0.00734 mm. All affected rows have negative vapor pressure deficit under the [EVAPPM equation](../../../../src/continuous/uptake.rs). The wet-canopy branch can add water to interception storage under negative demand. Root extraction is bypassed. Review the weather and the interpretation of signed demand separately. Conservation cannot establish that this represents observed condensation. No new four-hill climate run showed negative ET.

## Which soils change

The private worker reproduced [RS5](../../20261229_rock_soil_builder/rs5/README.md) from the 34 survey units in both processing orders. The revised [OFE inventory](results/profiles.csv) assigns exposed rock plus half the rubble fraction to 12.48% of modeled area. The mineral profile depth changes on 669 OFEs covering 27.33% of area. Mean depth increases from 749 to 762 mm. Multiplying by the remaining mineral fraction gives 697 mm of mineral thickness per unit of total area. This geometric measure does not account for porosity or water retention.

| Hill | OFEs | Revised exposed area | Archived depth (mm) | Revised mineral depth (mm) |
| ---: | ---: | ---: | ---: | ---: |
| 381 | 2 | 39.17% | 300 | 300 |
| 591 | 3 | 12.43% | 380 | 380–610 |
| 581 | 5 | 8.70% | 580 | 380–610 |
| 549 | 8 | 20.70% | 250 | 380–610 |

These use the archived plane areas. On hill 549 the raster weighting alone gives 64.56% exposure. [RS5 explains the mismatch](../../20261229_rock_soil_builder/rs5/README.md). None of these four hills changes the three erosion coefficients. The basin comparison needs the [39 other OFEs](results/erosion.csv) across 31 hills where the coefficients do change. They cover 30.86 ha, or 1.16% of area. Eight retain the mineral coefficients without a Disturbed replacement.

**Preserve the source horizon's ratio when splitting it.** On hill 2, OFE 1, a 510 mm horizon has ratio 1. The artificial break at 200 mm must inherit 1. An upper-zone preparation override would assign 25. The historical files have 550 isotropic layers ending at the split. The new mapping has 635. We changed only the source ratios of 10 to the calibrated 25 in scratch. Forest resolved identical depths and ratios for the two proposed erosion cases.

## The climate matrix

The [generator receipts](results/weather.csv) cover both observed profiles at each hill. Daymet and gridMET start in 1980. PRISM starts in 1981. Each pair ends in 2025. WEPPpy d84c01172 used CLIGEN-RS b63800b2 in the private image. The two profiles use smoothed daily air in Parquet v2 and bounded hourly air in v3. Both supply daily RH extrema for MELODIST H4. The hourly donor changes temperature timing. It supplies no precipitation.

| Daily source | Pairs passing installed generator | Paired days across hills | Source humidity |
| --- | ---: | ---: | --- |
| Daymet | 1/4 | 67,208 | Constant daily VP, 20,122 days with a saturation cap |
| gridMET | 4/4 | 67,208 | Supplied RH extrema |
| PRISM | 4/4 | 65,744 | VPD endpoints, 26 days using mean dew point |

A paired day counts once per hill. Daymet includes 48 masked calendar placeholders. Shared daily weather, storm shape, humidity, station and masks matched exactly in all 12 pairs, including three diagnostic pairs. The 4,803,840 reconstructed hourly values reproduced both daily extrema on every day. The unchanged Forest executable [consumed 24 histories](results/acceptance.csv) with the archived soils, covering 400,320 hill-days. The maximum absolute daily hill residual was 1.43 × 10⁻¹⁰ m³.

### Why three Daymet pairs failed

The first failure in each is 7 June 1980, line 174, field 9. Hill 549 has 1,066.729 langleys/day. CLIGEN prints `****` in the four-character solar field and rejects that text when publishing the typed companion. Setting `output.quality: false` still fails because [text projection](https://github.com/rogerlew/cligen-rs/blob/b63800b2508e8d12de19f2d2cb5185458393a43f/crates/cligen/src/runspec/climate.rs#L412-L427) always parses the rendered file. There are 66 overflows on 549, 69 on 581 and 17 on 591.

The [scratch diagnostic](diagnostic.sh) widened only that field. All six affected files then retained exact input solar values. On 381 the [two unaffected Parquet files](results/width.json) remained byte-identical. The installed build is unchanged. Resolve text-reader compatibility in CLIGEN and repeat the three pairs with an approved pin. Avoid clipping radiation or silently substituting generated solar energy. Check Daymet solar units at the application boundary as well. This test used source shortwave times daylight divided by 41,840 J/m² per langley.

## Decision required

Agree the [erosion control and limits](plan.md) before comparing the revised histories. Then route the two revised cases on the frozen historical forcing, review water, snow, floods and sediment against observations, and cross the same four hills with the climate pairs. Keep the three experimental pairs separate until the producer issue is resolved. R15 and wider deployment remain on hold.
