# Soil storage, return and surface outflow

**1 January 2027** · [Read the report](../soil.html) · [Study](../package.md) · [Independent review](review.md) · [Inputs](../i0/manifest.json)

A uniform 600 mm profile gave zero surface outflow during the wet 12-hour storm and the following recession on the rectangle. Keeping six sections and putting the shallow soil downhill produced 378.57 m³ of outflow. The storm filled the last section first. The first soil return of the week occurred one section uphill. Earlier rain had already produced flow before the comparison week.

## Reconstruct the storm

Use the [four worked histories](hourly.csv) and [daily budgets](daily.csv). Choose the production schedule, uniform 30% gradient and 100 m width. The six columns cover 5,000 m² apiece. The [profile table](../i0/profiles.csv) locates them. Section 5 ends at 250 m, section 6 at 300 m. Hour 16 denotes 16:00–17:00 local model time. The comparison week runs from midnight on 7 January through the end of 13 January 1980. The 06:00 opening measurements precede rain on the 7th.

| Water pathway on 7 January | How to check the report |
| --- | --- |
| Before rain | In the 900, 600 and 300 mm depth sequence, section 6 held 540.08 m³ with 37.04 m³ of space. It had 730.67 m³ of space in uniform soil. |
| 06–08 | Infiltration in section 6 totaled 32.694 m³. Lateral and bottom drainage together exceeded lateral inflow by 8.317 m³. Soil storage rose 24.377 m³. |
| 08–09 | Surface input minus infiltration and direct runoff gave 25.000 − 12.661 − 7.427 = 4.912 m³ of additional surface storage. The soil received 23.303 m³ laterally, lost 27.694 m³ laterally and lost about 0.009 m³ through the bottom. |
| 16–17 | Section 5 started with 8.598 m³ of space. Infiltration filled it. Lateral inflow of 32.906 m³ minus lateral outflow of 27.779 m³ and bottom drainage of 0.009 m³ left 5.117 m³ of soil return at full precision. The section also sent 11.286 m³ of direct runoff downhill during this hour. |
| 17–18 | Section 6 received 24.908 m³ of direct runoff and 5.117 m³ of prior return. Add 25.000 m³ at the ground and subtract 0.225 m³ of infiltration and 1.757 m³ of additional surface storage. The outlet passed 53.043 m³. |
| 23–24 | The outlet combined 8.077 m³ of direct runoff with 12.959 m³ of local return. Section 5 released 20.452 m³ as return. The next section received it from midnight to 01:00 on 8 January. |

The [hourly table](hourly.csv) gives space before and after each hour. Its change is the opposite of the change in soil water here. Before the daily plant and evaporation updates, the difference between infiltration plus lateral inflow and the sum of lateral outflow, return and storage increase gives bottom drainage. No tile flow occurs. Values in the report round independently.

The model moves water downhill through the layers during the same hour. Excess moves upward from the deeper layers. In `src/continuous/soil.rs`, `surface_return` releases the excess when the top layer exceeds its available limit by more than 0.001 mm. The model refreshes infiltration space from the top two layers as soil updates complete. Space across the whole profile can exceed what the surface can accept. For internal surface links, `send_return` in `src/continuous/d6.rs` spreads local return across the following hour. The outlet includes local return in the hour it forms. These schedules account for the difference between upstream release and downstream receipt.

### Why the recession rises near midnight

In `src/continuous/driver.rs`, the last exchange waits for the daily evaporation calculation. In `src/continuous/uptake.rs`, the model credits unevaporated litter water to the top layer. The [scratch observer](observe.py) measures soil water on either side of this operation, before checking return. In each lower section, 13.119699 m³ of litter interception minus 0.034955 m³ of evaporation added 13.084744 m³. Section 6 then returned 12.958780 m³. The model applies plant use later. The daily net evapotranspiration field includes interception, carry and water uptake. Its signed value of −9.990309 m³ per lower section differs from the earlier credit.

The final-hour rise reflects the model’s daily timing. It cannot establish a field travel time. Surface water left the outlet through 11:00–12:00 on 8 January. The 378.57 m³ weekly outflow includes 135.34 m³ after rain stopped. The worked slope ended the week with 1,207.11 m³ in soil and zero surface or transit stock.

## Inputs and controls

The [case generator](run.py) selects 44 profiles from the [pilot](../i0/README.md) and five [weather histories](../design.md#i0-construct-the-hillsides-and-weather). C1 and C2 deliver 60 mm over 12 hours and one hour respectively after dry weather. C3 and C4 repeat those storms after 50 mm each day on 2–5 January. C5 repeats the wet lead-in and omits the storm. The histories start on 1 January and run through 31 December. The runs use intact forest, no exposed rock, no snow input and no irrigation.

- Nine shapes cross three gradients with three widths. Each has six uniform 600 mm sections (FFF), shallower soil downhill (shallow) and the reversed sequence (deep). The three single columns use constant width. Two additional rectangular controls on a straight slope disable the restrictive bottom under uniform and shallower-downhill soils.
- Twelve further profiles use the depth averaged by area on slopes that narrow or widen. Weight the depths by section area and divide by 30,000 m². The resulting 520 and 680 mm controls match the respective integrated pore capacities within 0.000082 m³. The largest production difference in available space at 06:00 reached 382.42 m³ on the widening straight slope with shallow soil downhill after wetting. Matching pore capacity does not match opening water.
- The [layer file](layers.csv) gives thickness, wilting fraction, upper limit, vertical and lateral conductivity and fragment fraction after preparation. The material extends a sandy loam horizon from Blackwood 548 throughout the column. Coarse fragments make up 70.76% by dry mass. The upper two 100 mm layers use about 60 mm/h vertical saturated conductivity. Deeper layers use 270 mm/h. The lateral values are 25 times the vertical ones. The surface infiltration parameter is 60 mm/h. The 10 m restrictive contact uses 0.0018 mm/h. Disabling that contact leaves the overlying material in place. The [forest input](../i0/inputs.json) specifies critical stress 2 Pa, rill erodibility 0.00008 s/m and interrill erodibility 400,000 kg·s/m⁴ before daily adjustments.
- The initial saturation parameter is 0.75. For each layer multiply thickness by the wilting fraction and add the layer’s upper water limit to get capacity per unit area. Subtract liquid storage and ice from the upper limit for unfilled space, with a lower bound of zero. Multiply by mineral area and sum the layers. The [pilot](../i0/opening.csv) records the actual water and available space. The audit requires identical opening layer aggregates for each shared rain history on a given profile and schedule.

## Results and sensitivity

The [totals](totals.csv) include surface and subsurface flows, soil and surface storage, transit, sediment, first return and peak. Time indices count hours from midnight on 7 January. A blank event index means the event did not occur. For a single column the final column spans all 300 m. Its available space cannot describe the last 50 m separately. The explorer shows all 220 production cases. Use its comparison download for full-precision weekly time series. The replay saves those records in `results/data.json`.

The usual six-section calculation routes water every ten minutes and computes erosion hourly. Soil exchanges occur hourly on rectangles. Varying width allows ten-minute exchanges around rising flows. The single-column version also varies surface and erosion timing. The [common timing control](../i1/README.md) uses connected surface routing and soil exchanges every ten minutes, two five-minute internal soil steps per exchange and hourly erosion throughout. It omits the optional rolling five-minute peak diagnostic.

On the worked shallow rectangle, matching intervals changed return from 128.45 to 125.70 m³ and surface outflow from 378.57 to 377.55 m³. Both schedules put the first return in section 5 during 16:00–17:00. Surface outflow stayed at zero for the uniform single and six-section controls. Splitting the uniform soil still changed its opening water from 2,758.49 to 1,687.40 m³ under usual timing. The calculation changes how far lateral water travels before crossing a boundary.

| Largest absolute schedule differences among 220 pairs | Case | Usual | Common |
| --- | --- | ---: | ---: |
| Surface outflow (m³) | Steepens, rectangle, shallow, C4 | 141.62 | 134.49 |
| All return (m³) | Uniform gradient, narrows, shallow, C2 | 377.95 | 373.12 |
| Largest hourly outlet volume (m³) | Flattens, rectangle, uniform, C4 | 68.10 | 54.85 |
| Outlet sediment (kg) | Uniform gradient, rectangle, shallow, C4 | 21.39 | 19.80 |

The timing test supports the worked contrast. Individual peak hours and small sediment loads remain sensitive. Numerical agreement cannot establish field accuracy.

## Reproduction

From the repository root use the [project Python environment](../../../python.md), GNU time and a populated Cargo cache.

```sh
study=docs/work-packages/20270101_synthetic_hillslopes/i2
bash "$study/replay.sh" "$(mktemp -d)/i2"
```

The [replay](replay.sh) extracts Forest-RS `1872d0741c40138299178bd1e1627f0c7bbb04ce` in scratch. It applies the [pilot observer](../i0/observe.py), [I2 storage observer](observe.py) and [trace and timing edits](../i1/trace.py) with SHA-256 prefixes `dfe642a9e5ca`, `6d93fbc1b63e` and `bed34d37691a` respectively. The [shared runner and checks](../diagnostics.py) validate inputs against the frozen manifest. All 2,200 ordinary production output files matched the [pilot hashes](../i0/hashes.csv) byte for byte. The [analysis](analyze.py) checks production totals against the pilot and the [renderer](render.py) embeds the data and controls. The replay compares five scientific tables and the report byte for byte. Timing varies.

The [balance records](balances.csv) cover the five full-year water ledgers and daily outlet sediment classes. Through 14 January the audit checks surface and soil receipt, all five particle classes across links, loads at all 101 sediment calculation points per full solve and daily delivery. It uses the model’s water bounds, 10⁻⁸ absolute and 10⁻⁹ relative comparisons for links and masses and 10⁻⁷ m³ absolute and 10⁻⁶ relative for reported outlet water. Maximum water ledger and surface transfer residuals reached 1.60 × 10⁻¹² and 2.85 × 10⁻¹⁴ m³ respectively or less. Soil transfer and particle-class differences were zero. Maximum daily sediment imbalance stayed below 3.20 × 10⁻¹⁴ kg.

[Run resources](timing.csv) include diagnostic logging. Eight concurrent processes each used one worker on a dual Xeon E5-2697 v2 host. The 220 production runs summed to 49.32 s elapsed and 47.72 s CPU with a maximum of 18,012 KiB resident memory per process. Common timing summed to 58.85 s elapsed and 57.15 s CPU with maximum resident memory 17,784 KiB. These sums cover individual processes running concurrently. Logging and different peak reporting preclude a production speed comparison.
