# Watershed run file v1

Run the [hillslopes](hillslope.md) first. Each pass supplies one hillslope's water and sediment history. The structure file defines the receiving channels and tributary connections. Start with the [editable example](../../../examples/run-files/pw0.run.toml). See [shared fields, migration and commands](README.md).

Channel planes default to hourly Harder–Pomeroy with the single-layer hourly pack.
Set the [snowpack model](README.md#select-a-snowpack) and [precipitation phase](README.md#snow-and-precipitation-phase)
in `[inputs.snow]` to control local channel snow. To change hillslope snow,
edit each participating hillslope run file and regenerate its pass before routing.

See [hourly air temperature](README.md#hourly-air-temperature) for the smoothed default and historical HRTMP replay. For [v3](README.md#climate-parquet-v3), omit the selector to use embedded air.

```toml
schema = "wepp-forest-watershed-runfile-v1"
run_name = "Two hillslopes"
unit_system = "metric"
years = 3

[inputs]
structure = "pw0.str"
channel = "pw0.chn"
chaninp = "chan.inp"
management = "pw0.man"
slope = "pw0.slp"
climate = "pw0.cli"
soil = "pw0.sol"
pmetpara = "pmetpara.txt"
gwcoeff = "gwcoeff.txt"

[inputs.channel_sediment]
settling_factor = 1.0
remobilization_share = 1.0

[[inputs.hillslopes_block]]
hillslope_id = 1
pass_file = "../output/H1.hbp"

[[inputs.hillslopes_block]]
hillslope_id = 2
pass_file = "../output/H2.hbp"

[outputs]
format = "parquet"
outlet_timing = true

[outputs.channel_sediment]
budget = "sediment_budget.csv"
storage = "bed_storage.csv"
steps = "sediment_steps.csv"
```

## Connect inputs

| Required entry under `inputs` | Meaning |
| --- | --- |
| `structure` | Watershed `.str` topology. Use an unimpounded network. |
| `channel` | Native `.chn` geometry and erosion properties. The 99.1 file remains unchanged. |
| `chaninp` | Routing and channel reporting file. Use parabolic MC4 channels, a 600 s step, zero constant channel base inflow and peak or timestep reporting. |
| `hillslopes_block` | Repeat the double-bracket table once per pass. Supply `hillslope_id` as an integer and `pass_file` as a path. Include each ID from 1 through the hill count exactly once, in any order. |

The four shared paths describe channel management, profiles, weather and soils. Use stable fallow management and a non-breakpoint climate. The router checks the HBP header ID and exact calendar. Keep all hillslope passes aligned. Mixed daily and hourly surface event histories fail. A fully dry network uses interval routing for minor versions 1 and 2 unless the Forest sources layout is selected.

For each channel in `inputs.slope`, MC4 and sediment transport use the
integrated mean with a minimum of 0.0001 m/m. Soil and time of concentration
retain positive means and use 0.000001 m/m for nonpositive means. When
upgrading a deck with positive means below 0.0001, replay the watershed
from day one. Keep the measured profiles in the file. See
[channel parameterization](../../usersum/channel-parameterization.md#check-each-reach-first).

## Source timing

| Pass | Timing available to the reach |
| --- | --- |
| Rust 2.2, 2.3 and recharge 3.0 | Water and five class amounts for each 600 s interval. Terminal soil return is spread over its source hour. Connected D6 uses six hydraulic intervals and hourly sediment. Standard untimed CLIGEN uses the reconstruction below. |
| Paired 2.1 | Water and total sediment by hour. Each step gets one sixth of that hour and the daily class mixture. This can move a late pulse earlier within its hour. Regenerate from the original forcing for subhourly timing. |
| Forest SRC3 2.1 | Return water follows the 24 dated weights. Storm water uses its daily duration and peak from day start. Only daily sediment is available. |
| Daily 2.0 | Storm duration and peak describe a day-start reconstruction. Only daily sediment is available. |

For standard untimed hourly CLIGEN, each event starts at midnight. The writer
places direct runoff within each hour in proportion to modeled excess
after interception, infiltration and depression storage. It preserves
the hourly recession adjustment, the timing of surviving direct runon
and the hour's concentration of each class. On connected OFEs, the
amount assigned to the local excess pattern cannot exceed the modeled
excess for that hour. Any additional runoff drawn from the hour's
remaining supply gets six equal shares, as do untimed soil return and
melt. These shares can include intervals before the first modeled excess.
This reconstruction supplies no extra travel time or overnight storage.
Scheduled and breakpoint rain use the accepted wave, including recession.
In the channel soil balance, rejected withdrawals stay with the intervals
that supplied them. Additional soil release is distributed across the hour.
Regenerate pre-correction hillslope passes from initialization. Older
passes can place all timed toe return in the last interval of each hour.

Regenerate passes from the start of the simulation to obtain the revised
timing. Earlier 2.2 files remain readable and retain their original
intervals. A reader cannot recover two departures inside one interval.
Use the [routing checks](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/09e1354ed5ebcfc840bdb3b57e656275c9f8ddcc/docs/work-packages/20261218_hydrograph_routing/package.md)
when comparing versions. To test finer routing, run the
[short-storm comparison](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/09e1354ed5ebcfc840bdb3b57e656275c9f8ddcc/docs/short-storms.md) with the original hillslope inputs.

The default reader recognizes the producer tag and falls back to the
standard layout. For an explicit expectation, set `pass_layout` under
`[inputs]` to `"standard"` or `"forest_sources"` (SRC3). This applies to
both `watershed` and `pass-boundary`. Use the corresponding hillslope
`outputs.pass_layout` when generating passes. SRC3 requires daily sediment.

The following optional table shows the defaults.

```toml
[routing]
source_sampling = "point"
sediment_mode = "auto"
```

`auto` uses available pass timing. Choose `daily` for daily sediment,
`runoff` to distribute sediment by runoff or `hourly` to use the paired
sediment history. The latter two require compatible passes.
Slow water has only a daily volume and is uniform over the date.
For reconstructed storms `source_sampling = "interval_average"`
integrates the fitted curve in each step. Both sampling choices preserve
explicit interval amounts. The outlet hydrograph uses shared endpoint
rates, so its first and last ordinates each contribute 300 s of discharge
to the daily volume. A cold reach has no stored hillslope inflow.

MC4 updates the routing coefficients using the previous 24 hours of
admitted input through the current step. During free recession the last
reference remains in effect. A fully drained reach starts fresh.
See the [two-pulse test](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/09e1354ed5ebcfc840bdb3b57e656275c9f8ddcc/docs/work-packages/20261216_science_110/package.md#mc4-discharge-before-a-later-pulse).
A daily reconstruction cannot recover the original arrival times.

## Tune sediment exchange

For [pollutant delivery](../../requirements/pollutants.md#channel-routing)
use standard HBP 2.3 on every hill, Parquet output and `auto` or `hourly`
sediment routing. Match constituent IDs and names across hills. The
coefficients may differ. Channel sediment supplies no chemical. Annual
channel rows report the hillslope sediment remaining in the bed and its
change. Daily results cover the outlet.

Paired HBP 2.1, 2.2 and 2.3 passes use R3 automatically. Each 600 s routing interval has two 300 s sediment updates at the same mean discharge. Deposits and suspension start empty and carry across days by reach, particle class and original source. Fresh material is available from the first day.

See [channel parameterization](../../usersum/channel-parameterization.md) for the equations, ranges and worked examples. Both input tables are optional. Parameters apply to every reach.

| Table | Keys and defaults |
| --- | --- |
| `[inputs.channel_sediment]` | Supply both `settling_factor = 1.0` (effective settling area) and `remobilization_share = 1.0` (fraction of potential loose pickup). |
| `[inputs.r3_response]` | Supply any subset of `loose_critical_ratio = 1.0`, `onset_ratio = 1.0`, `pickup_limit_ratio = 1.0` and `settling_exponent = 0.0`. These defaults retain the nonlinear pickup law. |

For HBP 2.0, SRC3 or an explicit daily comparison, omit both input tables and `[outputs.channel_sediment]`. Daily routing cannot provide these interval controls or reports.

## Choose outputs

Run `wepp-forest-rs watershed runs/pw0.run.toml output --threads 8`. Workers are optional, from 1 to 16. `outputs.format` defaults to `"parquet"`. It appends channel and watershed tables to `output/interchange`. Set `outlet_timing = true` for optional Parquet timing when outlet volume exceeds 0.005 m³. The default is false. Use `format = "text"` with a new directory for `chanwb.out`, `chan.out` and `water_events.csv`. For extra stderr diagnostics, set any of `mc4`, `sediment`, `frost` and `recession` to `true` under `[outputs.trace]`. Each defaults to `false`.

For multithreaded R3 routing, workers start with the headwaters farthest from the outlet by reach count. When a reach finishes routing water, workers can prepare its hydraulic coefficients while the next reach routes water. Each reach publishes six hours of sediment exports at a time. A downstream reach can use those exports as soon as its own hydraulic coefficients and the matching six hours from all its tributaries are ready. Each reach still processes its 600-second intervals and both sediment exchanges in time order. The thread count is a ceiling. Compare runs with the same pass format, channel network and sediment mode when measuring scaling.


Parquet watershed runs write the daily channel sediment report by default. Use `sediment.channel.daily.parquet` for gross deposition, gross loose-bed pickup, closing loose storage and total export on every channel-day. In daily sediment mode the two loose-bed fields are null. To produce `sediment_delivery.hill.parquet` with each hill’s annual mass delivered at the watershed outlet, enable tracing in the watershed TOML:

```toml
[routing]
trace_hillslope_sediment = true
```

Omitting this key or setting it to `false` skips hillslope source routing and annual publication. Set it to `true` when migrating a run that needs the annual hillslope delivery report. When tracing is enabled, divide delivery by hillslope detachment for the full sediment delivery ratio, or by hillslope-foot export for the channel delivery ratio. Earlier deposits can reach the outlet in a later year. Combine years by summing the masses before dividing. See the [fields, units and null rules](../../requirements/watershed-sediment-outputs.md).

Use `hillslope_event_threshold_kg` under `[routing]` to set the minimum daily export at one hillslope foot for source tracking. With tracing enabled, the default threshold of `0` tracks all sediment. Setting a threshold alone leaves tracing disabled. For example, `hillslope_event_threshold_kg = 10` tracks every hill-day exporting at least 10 kg, summed across particle classes. Smaller events still supply the physical channel model. Their delivery is excluded from the annual attributed mass and both delivery ratios. Deposits from a qualifying event keep their label when remobilized. The annual file records the effective threshold in its metadata.

Each optional key under `[outputs.channel_sediment]` names one CSV directly under the command's output directory, in either format. Choose distinct filenames ending in `.csv` without directories. `water_events.csv` is reserved. Omit any key to save its I/O. Omitting the table produces no extra CSVs.

| Key | Rows and interpretation |
| --- | --- |
| `budget` | One per day for the network. Check opening suspended + hillslope arrivals + fresh detachment + release − deposition − outlet export − closing suspended against `residual_kg`. Water residual and unmet infiltration demand are separate m³ fields. |
| `storage` | Daily by selected element and class. Element 0 is the network total. Check bed opening + deposition − release = bed closing by original source, in dry kg. Separate columns give opening and closing suspension. Do not sum network totals with reach rows. |
| `steps` | Outlet mean discharge (m³/s) and mass per class (kg) for each 600 s interval. Sum the masses over a day to compare with outlet export. Opening storage + net supply − 600 × mean rate gives closing storage in m³ for the outlet reach. |

To inspect incoming fluxes without routing, run `wepp-forest-rs pass-boundary runs/pw0.run.toml > boundary.csv`. That diagnostic reads the structure and pass histories. Full climate and channel checks occur during routing.

### Pass memory

V1 controls retain automatic HBP 2.x read-ahead. The new
`--pass-read-ahead` switch has no additional effect on those passes.
See [HBP 3.0](../recharge.md#reading-passes-on-network-storage) for the
opt-in behavior on recharge projects.

To change the nominal target for stored HBP data and one decoded year,
append `--pass-memory-mib N` once after the two paths. It can precede or
follow `--threads N`. Use an integer of at least 512 MiB. Omitting the
option selects 1,024 MiB. If a year needs more, the command stops before
writing reports and suggests a larger value. Allow additional memory for
the rest of the process. See [large watersheds](../../user-guide.md#large-watersheds).
