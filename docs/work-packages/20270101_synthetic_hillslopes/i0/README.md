# I0 · Synthetic hillslope inputs and pilot results

1 January 2027 · Forest-RS `1872d074` · Synthetic calendar year 1980 · [Study plan](../package.md) · [Design](../design.md)

**Use the six planned storms and controls for the four reports.** All 128 profiles completed all six weather histories. A 60 mm storm after four wet days produced soil return on the forested slope with shallow soil downhill. That met the pilot criterion for keeping the original wet sequence. We kept the runs with zero runoff and zero sediment.

## Where the water went

The rectangular forest slope drops 90 m over 300 m. Each of its six sections spans 50 m and covers half a hectare. The first two have 900 mm of soil, the middle two have 600 mm and the final two have 300 mm.

At 06:00 on 7 January, the six soil columns together had 4,706 m³ of space for water. Only 37 m³ remained in the last column. A single total conceals that contrast.

| Distance downhill (m) | Water in soil at 06:00 (m³) | Available space (m³) |
| --- | ---: | ---: |
| 0–50 | 352.84 | 1,378.51 |
| 50–100 | 361.03 | 1,370.32 |
| 100–150 | 263.52 | 890.71 |
| 150–200 | 302.22 | 852.01 |
| 200–250 | 399.76 | 177.36 |
| 250–300 | 540.08 | 37.04 |

Rain continued from 06:00 to 18:00. During 16:00–17:00 the fifth section received 32.91 m³ through the soil from upslope. It returned 5.12 m³ to the surface. The sixth section received that water over the next hour, along with 24.91 m³ of direct runoff from the fifth section during 17:00–18:00.

| Forest case, 7–13 January | Soil return across all sections (m³) | Surface water leaving the toe (m³) |
| --- | ---: | ---: |
| Shallow downhill, 60 mm over 12 h | 128.45 | 378.57 |
| Same opening conditions, storm omitted | 0 | 0 |
| Uniform 600 mm soil, 60 mm over 12 h | 0 | 0 |
| One 600 mm column, 60 mm over 12 h | 0 | 0 |

Soil return measures water the soil releases back to the surface. The next section can absorb it. The outlet total already includes any return that reaches the toe. Adding the columns would count some water twice. The omission pair measures how much the storm changes outflow. It cannot identify the age of the water.

## Freeze the report examples

Use the [original reading order](../story.md). Keep these cases visible even if another pair shows a larger contrast. Values below cover 7–13 January and refer to the hillslope outlet. The letters F, B and R stand for intact forest, burned forest and exposed rock in downhill order.

| Report | Cases in the [input manifest](manifest.json) | Pilot check |
| --- | --- | --- |
| I1 · Width | `straight-equal-BBB-C2` and `straight-inward-BBB-C2` | The one-hour storm produced 547.80 and 551.37 m³ of surface discharge volume, with 6,486 and 7,457 kg of sediment. Repeat with identical soil update schedules before attributing a difference to width. |
| I2 · Soil | `straight-single-F`, `straight-equal-FFF` and `straight-equal-shallow` under C3 and C5 | Use the zero-response controls and the fifth-to-sixth section transfer above. |
| I3 · Cover | `straight-equal-RBF` and `straight-equal-RBB` under C4, then C6 | With intact forest below the burn, C4 delivered 5,104 kg with no decrease in load between stations. C6 delivered 4,714 kg and showed 1,498 kg of decreases along the slope. Keep the local sediment sources in the comparison. |
| I4 · Simplification | `convex-map-map-F`, `convex-map-distance-F` and `convex-map-area-F` under C4, then C6 | Continue through the common soil, common cover, redistributed rock and single-column controls. Use the matching concave series as a check. |

The simulations use the production algorithm. Variable widths can trigger more frequent soil updates. A single section also changes surface and erosion timing. I0 establishes that the inputs and transfers work. The reports still need the timing controls and independent reviews in the [study plan](../package.md).

## Exactly what went into the runs

- Each profile spans 30,000 m². The [section table](profiles.csv) gives lengths, widths, gradients, elevations, cover, exposed area fraction, prepared depth, water capacity and starting stocks. The slope files use azimuth 180° and a 1,000 m divide. The shared-width format omits elevations. We reconstructed them from the same gradient integral. The nine shapes cross uniform, flattening and steepening gradients with equal, narrowing and widening widths.
- Each climate file covers 366 days. We set the daily high and low to 20 and 10 °C, dew point to 7 °C, solar radiation to 180 langleys/day and wind to 2 m/s from 170°. The synthetic station lies at 45° N, 120° W and 1,000 m. Rain starts at 06:00. C1 and C2 start dry. C3–C6 receive 50 mm over 12 hours each day on 2–5 January. The [storm table](../design.md#i0-construct-the-hillsides-and-weather) specifies the 7 January rates. C1–C4 supply 1,800 m³ each, C5 supplies zero and C6 supplies 3,000 m³. The weather files contain no later storms.
- We used the 50–230 mm horizon from Blackwood 548, soil source 1652106, as the material throughout each synthetic mineral profile. That removes the texture change when depth changes. It retains 65% sand, 6% clay, 70.76% coarse fragments by dry mass, vertical saturated conductivity of 270 mm/h and a horizontal-to-vertical ratio of 25. The restrictive contact uses 0.0018 mm/h and 10 m thickness. The free-drainage controls disable that contact. We set the initial saturation parameter to 0.75 and recorded actual layer storage after preparation. The model accounts for coarse fragments and water below the wilting point.
- The [source extract](inputs.json) records file hashes and parameters. Management comes from WEPPpy `414a40c1bf706765b7b05f401ace33e1ba1c81aa`, under `wepppy/wepp/management/data/UnDisturbed`. We reused the plant and initial conditions from `Old_Forest.man`, `High_Severity_Fire.man` and `Bare_Slope.man` in a one-year perennial rotation. Forest and fire use the sand loam rows of `wepppy/nodb/mods/disturbed/data/extended_land_soil_lookup.csv`. Their surface conductivity inputs are 60 and 15 mm/h, respectively. The crop coefficient is 0.95 and the readily available water fraction is 0.8. The soil file for fully exposed rock has no mineral column. The rock-placement controls hold forest vegetation constant across the slope, including canopy over rock. Full outcrop and fragments in mineral soil have different effects.
- The area-preserving convex rectangle retains 1.4 ha of rock, 1 ha of burned ground and 0.6 ha of forest. Assigning the remaining mineral area a uniform depth of 487.5 mm changes prepared total capacity by less than 0.00005 m³. The [opening table](opening.csv) reports the actual stocks for each case, including differences after identical weather on different geometries.

## Evidence and limits

All 36 [rectangle pairs](parity.csv) agreed on parsed dimensions, gradients, water and sediment traces and all ten ordinary files. These pairs span three gradients, two covers and six weather histories. The [diagnostic build](observe.py) also reproduced all 7,680 [ordinary output files](hashes.csv) byte for byte across the full matrix.

We checked geometry and storm volumes against the decoded files. For each profile, C3–C6 matched through 6 January, during the six hours before the storm and in soil water and available space at 06:00. C1 and C2 passed the same comparison. The daily records showed no snow storage, ice or irrigation. Rain plus melt equaled precipitation.

All five [water balances](ledgers.csv) passed the model's own numerical bounds across each full year. The largest absolute whole-hillslope residual was 5.01 × 10⁻¹² m³ or less. For 1–14 January we independently checked every hourly boundary. Direct and rock runoff cross in the same hour. Completed soil return crosses in the next, including at midnight. The largest absolute surface transfer discrepancy was 2.28 × 10⁻¹³ m³ or less.

The [case checks](checks.csv) give seven-day volumes, closing stocks and sediment masses. The gain and loss fields sum increases and decreases in moving load between calculation points. Opposite changes within one interval can cancel. For 1–14 January, the largest daily difference between gain minus loss and outlet delivery was below 7.28 × 10⁻¹² kg. We checked all five outlet particle classes for nonnegative masses and agreement with daily delivery over all 366 days. The [checker](check.py) uses 10⁻⁸ absolute plus 10⁻⁹ relative tolerance for these mass and hourly transfer checks. It allows single-precision rounding in reported volumes. Internal station profiles and hydraulic explanations belong to the next stages.

## Reproduction

From the repository root, use the [project Python environment](../../../python.md), cached Cargo dependencies and GNU time. Choose a new scratch directory.

```sh
study=docs/work-packages/20270101_synthetic_hillslopes/i0
bash "$study/replay.sh" "$(mktemp -d)/pilot"
```

The [replay script](replay.sh) builds the pinned source in scratch, copies the production binary, adds the observer and rebuilds. The [input generator](cases.py) and [runner](pilot.py) write input hashes before launching the cases. The runner uses eight concurrent processes with one worker per history and requests Parquet tables and a hillslope pass. The replay compares inputs, file hashes, physical results, stocks and balance records. It records timing separately.

On the dual Xeon E5-2697 v2 host the production histories used 185.28 CPU seconds and 189.80 summed process wall seconds. The largest worker used 18.97 MiB. See the [per-run timings](timing.csv). These short histories include startup. They do not establish watershed cost.
