# Channel parameterization

**R3 is the default for interval channel sediment routing.** It lets loose deposits accumulate across years and become mobile as flow increases. To use it, run the watershed with paired HBP 2.1 or 2.2 hillslope passes. Existing watershed files select R3 automatically. No new input table, report or command-line flag is required.

Start with the [example watershed](../../examples/run-files/pw0.run.toml) and the [run instructions](../run-files/v1/README.md#run-the-included-storm). To study wet-year flushing, simulate the preceding years in the same run. Each run starts with an empty loose bed and empty suspension. Erodible channel substrate is available from the first day. Deposits, remaining substrate and suspended mass carry across calendar and water years.

## What changes during a flood?

MC4 routes water every 600 seconds. R3 uses the mean of the two endpoint discharges to estimate bed shear stress and wetted width. It splits the throughgoing load between two 300-second sediment updates at that same flow. The second update sees the first update's bed. This adds no new flow observations or five-minute flood peaks. The outlet interval report remains at 600 seconds.

1. Some incoming and previously suspended sediment stays with water retained in the reach. Material stranded on a dry bed settles.
2. Upstream sediment traverses the full reach. Lateral hillslope input and sediment picked up along the reach have a shorter average settling distance. Settling varies by particle class.
3. Shear mobilizes loose deposits. At high stress, potential pickup increases faster than linearly. Supply and the time to mix sediment through the flow depth limit actual pickup. R3 solves pickup and settling together, allowing material to settle again within the update.
4. Actual gross pickup reduces the linear erosion allowance for fresh substrate. Any remaining allowance is limited by the substrate still available. Transport capacity limits what each class can export. Excess material stays on the bed.

For each particle class the bed tracks two masses, one from hillslopes and one from channels. A grain keeps its original source through repeated deposition and release. Lateral input is already part of the hillslope mass. Count it only once.

A flood can carry a large load while the bed **gains** mass. Hillslope delivery and fresh channel erosion can exceed export, even during vigorous remobilization.

## Check each reach first

Verify mapped width, length and gradient in the channel slope file (`pw0.slp` in the example), channel connections in the structure file and particle properties in the soil file. Width and slope influence flow depth and shear. A spurious narrow outlet or a flat reach can change the apparent sensitivity to pickup.

For a flat or nearly flat reach, compare the exported ordinates with the
flow-direction slope raster, conditioning record and shared junction elevations.
A four-decimal file can lose a small positive slope. A positive raster value
can also come from the increment used to make water drain across a flat cell.
Check the horizontal distance used in each calculation before converting
fall to a gradient.

Forest integrates the slope ordinates by trapezoids and divides by the final
station. Routing and R3 use a **minimum reach mean of 0.0001 m/m** (0.01%).
Channel soil and time of concentration use the original positive mean,
or 0.000001 m/m for a nonpositive mean. The input profile stays intact.

The routing minimum extends the flat-channel convention to small positive
grades. It can increase shear and speed runoff through a genuinely flat
valley. In a [one-channel sensitivity test](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/09e1354ed5ebcfc840bdb3b57e656275c9f8ddcc/docs/work-packages/20261218_channel_routing_minimum/package.md)
at 0.0000005 m/m, the highest 10-minute mean flow rose from 0.142 to
1.413 m³/s. Check surveyed low grades and possible backwater before
interpreting results. The minimum supplies no evidence about actual fall.

If surveys support a revised profile, keep junction elevations consistent
across all branches and check total fall between fixed endpoints. Supply the
profile through the watershed run file's slope input and replay from day one.
See the [Blackwood comparisons](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/09e1354ed5ebcfc840bdb3b57e656275c9f8ddcc/docs/work-packages/20261218_channel_geometry/package.md)
for the effects on flow and sediment storage.

The channel file keeps the 99.1 format. These two consecutive records from [pw0.chn](../../examples/run-files/pw0.chn) illustrate the field order. Values are specific to the example.

```text
19.99 0.03
0.04 1e-06 19.0 900.0 0.00010
```

| Record and position | Field | Meaning for R3 |
| --- | --- | --- |
| First, 1 | `chnz` | Positive parabolic shape parameter. The focal length is mapped width × `chnz` / 8. |
| First, 2 | `chnnbr` | Positive bare-channel Manning roughness used to estimate bed shear. |
| Second, 1 | `chnn` | Routing Manning roughness, at least `chnnbr`. |
| Second, 2 | `chnk` | Nonnegative channel erodibility. The solver uses this coefficient directly with stress in lbf/ft², area in ft² and time in seconds to calculate lb of sediment. Zero suppresses both loose pickup and fresh erosion. |
| Second, 3 | `chntcr` | Critical shear stress for the substrate in Pa, denoted by C below. Also sets the reference stress for loose deposits. |
| Second, 4 | `chnedm` | Initial erodible depth in m. Zero prevents fresh erosion while allowing loose deposits to move. The example's 900 m represents a very large supply. |
| Second, 5 | `chneds` | Legacy erodible side depth in m. R3 keeps the mapped section fixed and does not widen it. |

Stress and both depths must be nonnegative. R3 limits cumulative fresh erosion to the initial bottom width × reach length × erodible depth × dry bulk density (96 lb/ft³, about 1,538 kg/m³). Deposition replenishes the loose bed only. The model does not simulate bank collapse, gully growth or an evolving channel profile.

## Set watershed-wide parameters

The following [watershed TOML](../run-files/v1/watershed.md) fragment shows **all defaults**. Both tables are optional. Edit existing tables in place to avoid duplicate keys. All values are finite, dimensionless and apply to every reach.

```toml
[inputs.channel_sediment]
settling_factor = 1.0
remobilization_share = 1.0

[inputs.r3_response]
loose_critical_ratio = 1.0
onset_ratio = 1.0
pickup_limit_ratio = 1.0
settling_exponent = 0.0
```

Supply both keys together if you include `[inputs.channel_sediment]`. In `[inputs.r3_response]` supply only the keys you want to change. The defaults leave the nonlinear R3 pickup law in effect.

| Key | Allowed range | Effect |
| --- | --- | --- |
| `settling_factor` | ≥ 0 | Scales effective settling area at all flows. Zero removes gravitational settling during flow. Dry deposition and the capacity limit still apply. |
| `remobilization_share` | 0 to 1 | Scales potential loose pickup. Zero leaves fresh erosion active. One permits full pickup demand, which can still exceed available supply. |
| `loose_critical_ratio` | 0 to 1 | Multiplies C to set the threshold for loose pickup. Lower values let deposits move earlier without lowering the fresh erosion threshold. |
| `onset_ratio` | > 0 | Multiplies C to set the onset H of the two high-flow modifiers below. Changing this alone has no effect. |
| `pickup_limit_ratio` | ≥ 0 | Limiting multiplier on loose pickup demand as stress increases far above H. Values above one increase demand and values below one reduce it. |
| `settling_exponent` | ≥ 0 | Larger values reduce effective settling area more rapidly above H. This can help freshly detached material and hillslope arrivals pass through the reach too. |

Changing the loose threshold, pickup limit or settling exponent from its default requires positive C and a finite, positive H in every reach. With the default response and C = 0, the solver uses linear excess shear because there is no reference stress for the square root.

### How stress changes pickup

Use the same units for shear stress τ and C. The loose excess stress is
`e = max(0, τ − loose_critical_ratio × C)`. For positive C, R3 uses
`e × √(e / C)` for loose pickup, compared with `max(0, τ − C)` for fresh erosion.
Both are scaled by channel erodibility, wetted width, reach length and update duration. Loose pickup also includes `remobilization_share` and the high-flow multiplier. At the defaults, increasing τ from 2C to 5C raises the loose pickup term from C to 8C while the fresh term rises from C to 4C. Actual pickup can exceed the fresh allowance. In that case fresh erosion is zero for the update.

At or below H, both high-flow multipliers equal one. Above H use `x = H / τ`.

- Multiply loose pickup demand by `x + (1 − x) × pickup_limit_ratio`.
- Multiply effective settling area by `x ^ settling_exponent`.

For example, with a pickup limit of 2 and a settling exponent of 2, stress of 2H gives 1.5 times the pickup demand and one quarter of the settling area at that flow. These are sensitivity settings. Outlet yield need not change in the same proportions.

## Measure depletion and export separately

Request any of these CSVs in the watershed run file. Use distinct filenames without directory components. The name `water_events.csv` is reserved. Reports work with text and Parquet output and do not affect routing.

```toml
[outputs.channel_sediment]
budget = "sediment_budget.csv"
storage = "bed_storage.csv"
steps = "sediment_steps.csv"
```

Run the watershed after generating the passes. Use a fresh output directory for each comparison.

```bash
wepp-forest-rs watershed runs/pw0.run.toml output --threads 6
```

- **Bed storage** gives daily dry kg by particle class and original source. For a network balance select `element = 0` and sum the classes. Keep individual reaches separate. Compare the opening bed on the first day with the closing bed on the last day. The difference, closing minus opening, equals gross deposition minus gross release. Negative values indicate depletion.
- **Sediment budget** gives the daily network balance. Over any period, opening bed and suspension plus hillslope arrivals and fresh erosion should equal outlet export plus closing bed and suspension. Check the reported residual. Gross release counts repeated movement of the same grains.
- **Sediment steps** gives outlet discharge in m³/s and sediment mass in kg by class every 600 seconds. Sum the masses for event export. In the storage file, `out_stored_hill_kg` and `out_stored_channel_kg` are subsets of export that visited the bed at least once, possibly in the same update. They cannot identify the year of deposition.

For calibration, check flood volume, peak and timing first. Then compare annual bed changes, event export and fresh erosion across dry and wet years. Keep the same starting year, passes and reach geometry. Change one parameter at a time and rerun the whole history. Earlier pickup can leave less sediment for later floods. Outlet sediment alone cannot distinguish depletion of old deposits from a new sediment supply.

## Compatibility

Paired hourly passes select R3 automatically. The `routing.sediment_mode = "hourly"` and `routing.sediment_mode = "runoff"` comparisons also use R3, with different timing of incoming loads. HBP 2.0, Forest SRC3 and `routing.sediment_mode = "daily"` use daily sediment routing. Omit all three tables shown above for daily routing.

This change follows 1.2.0. For an exact comparison with that release's interval solver, use the archived 1.2.0 executable with the same passes and omit `[inputs.r3_response]`. Recheck earlier calibrations when switching versions. The [Blackwood replay](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/09e1354ed5ebcfc840bdb3b57e656275c9f8ddcc/docs/work-packages/20261217_default_r3/package.md) tests the implementation and illustrates parameter sensitivity. Field measurements would be needed to establish site-specific parameter values.
