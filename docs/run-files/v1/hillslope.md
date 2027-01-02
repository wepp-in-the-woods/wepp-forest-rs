# Hillslope run file v1

Use one file per hillslope, including for a hillslope with several overland flow elements (OFEs). A hillslope ID identifies the entire slope. The management, slope and soil files define the OFEs in flow order. Start with the [editable example](../../../examples/run-files/p1.run.toml). See [shared fields, migration and commands](README.md).

See [hourly air temperature](README.md#hourly-air-temperature) for the smoothed default and historical HRTMP replay. For [v3](README.md#climate-parquet-v3), omit the selector to use embedded air.

```toml
schema = "wepp-forest-hillslope-runfile-v1"
run_name = "Hillslope 12"
unit_system = "metric"
years = 3
hillslope_id = 12
water_balance = "hourly"

[inputs]
management = "p12.man"
slope = "p12.slp"
climate = "p12.cli"
soil = "p12.sol"
pmetpara = "pmetpara.txt"
gwcoeff = "gwcoeff.txt"

[outputs]
format = "parquet"
pass = "H12.hbp"
```

| Key | How to set it |
| --- | --- |
| `hillslope_id` | Required positive integer. IDs must be unique in a batch. Use the same ID in the receiving watershed. |
| `water_balance` | Required `"hourly"` or `"daily"`. Hourly uses hourly runoff and event sediment on single and multiple OFEs. Daily uses daily water balance. |
| `distributed_hydrology` | Optional boolean, default `true` for the [distributed hourly model](#distributed-hourly-model). Set to `false` for standard hydrology. |
| `subsurface_solver` | Optional string. The default `"d6"` uses downslope drainage. Experimental `"hsb_semi_implicit"` requires distributed hydrology. |
| `rock_fragment_porosity` | Optional boolean. When omitted it follows `distributed_hydrology`. An explicit value overrides that default in either mode. |
| `outputs.format` | Optional. `"parquet"` is the supported batch format and default. |
| `outputs.totalwatsed3` | Optional boolean, default `false`. Set to `true` on every hill for [inline TotalWatSed3](reporting.md). |
| `outputs.pass` | Optional. Use exactly `H<ID>.hbp` to create a routing pass in the output directory. Omit for tables alone. Standard hourly passes use HBP 2.2 without a panel and 2.3 with one. Daily passes use HBP 2.0. |
| `inputs.pollutants` | Optional path to a [pollutant panel](../../requirements/pollutants.md#inputs-and-ownership). Use hourly balance and standard passes. Adds annual `pollutant.hill.parquet`. |
| `outputs.pass_layout` | Optional. Choose `"standard"` (default) or `"forest_sources"` for the SRC3 comparison layout (2.1). Applies to batch and streamed passes. |
| `outputs.csv_view` | Optional. Choose `"daily"` (default), `"element"`, `"outlet"`, `"boundary"` or `"harvest"` for `run`. |

Rainfed single-OFE hourly runs include the [five-minute direct peak](../../user-guide.md#five-minute-hillslope-peaks)
by default for ordinary and breakpoint climate. Existing peak fields and pass
files retain their original meanings.

## Distributed hourly model

Distributed surface routing and D6 soil drainage run together by default.
The following explicit settings go before `[inputs]`.

```toml
water_balance = "hourly"
distributed_hydrology = true
```

Set `distributed_hydrology = false` to select standard hydrology.
Daily water balance, irrigation and contour retry require that explicit
choice.

### Storage and drainage choices

The following top-level settings reproduce the distributed defaults.

```toml
subsurface_solver = "d6"
rock_fragment_porosity = true
```

Rock fragments displace pore space in mineral soil. The model converts
the dry mass percentage to a volume fraction using the fine-earth and
particle densities. With `rock_fragment_porosity = true` it scales storage
porosity by the remaining fine-earth fraction. It uses that capacity for
the field capacity limit and near-saturation check, adjusts the air-entry
term for lateral drainage, and reports the corresponding porosity and
saturation in Parquet. Initial moisture, wilting point and the Green–Ampt
infiltration calculation already account for fragments. The model does
not apply a second multiplier to them. [Exposed rock](soil.md#soil-v2)
is a separate area assignment.

D6 sends lateral water downhill. The experimental Hillslope-Storage
Boussinesq (HSB) option uses a semi-implicit pressure-gradient calculation.
It can reverse flow at an internal boundary, so a signed lateral flux
can be negative. To try it set `subsurface_solver = "hsb_semi_implicit"`.
Both solvers use the same surface and soil exchange rules. Switching
solvers leaves the porosity setting alone. See the [prototype study](../../work-packages/20270101_hsb_pressure_gradient/package.md)
and [migration instructions](README.md#distributed-hydrology-migration).

### Surface and soil exchange

The model routes surface water down each OFE in equal strips up to 2 m
long. Water arriving from upslope can infiltrate, remain in storage or
continue downhill. Erosion and constituent transport follow the same
water transfers. Untimed rain starts at midnight. The model rejects
daily balance, irrigation and contour retry with this option.

Each OFE has one layered soil column. An exchange passes infiltration
to that column and updates the space available for further infiltration
in the top two layers. A single distributed OFE exchanges water hourly.
Connected OFEs share one schedule across the whole hillslope.

- A rise in net rain or melt on any OFE selects this hour and the next
  for ten-minute exchanges. A rise in direct surface outflow during a
  completed hour selects the next two hours. Both comparisons start
  from zero each day.
- When all OFE widths are equal, direct outflow from any OFE with a
  mineral soil fraction during a selected hour keeps the next hour
  selected. This lets the surface use space freed by drainage as flow
  subsides. The model honors pending selections across midnight.
- When widths differ, only the two rising-flow triggers apply. The
  model clears pending selections at midnight.

D6 takes two five-minute steps per ten-minute exchange in selected
hours and eight 7.5-minute steps per hourly exchange otherwise.
Connected surface routing stays at ten minutes throughout. Erosion,
tile withdrawal and publication of soil return stay hourly.
See the [rectangular storm comparison](../../work-packages/20270101_synthetic_hillslopes/transition.html).

In D6, vertical drainage and downslope flow draw from the same liquid
above ice-adjusted field capacity. The downslope rate uses the OFE slope
and the layer's horizontal conductivity. Lateral water enters the next
OFE by volume at overlapping depths. Water below a shallower receiver
enters its bottom cell. At hour close the column reports the total
water returned to the surface during that hour. The next OFE receives that volume at a
constant rate over the following hour. A return determined at midnight
supplies the next date's first hour. Standard timed hourly routing uses
the same return rule. With no soil frost front, heat from above can
still thaw surface ice.

D6 uses the [prepared soil depth](soil.md#computational-depth) up to
1,800 mm. It retains partial bottom cells. Check layer-specific chemistry
inputs when migrating. Use the usual `run`, `hillslopes` and `write-pass`
commands. The distributed run writes `distributed=upwind`, the drainage solver and, when enabled, `rock_porosity=true` to stderr.
Regenerate the hillslope passes from the start of the history before
routing the watershed. Pass formats stay the same.

Connected distributed OFEs share six ten-minute hydraulic steps per
hour. The implicit kinematic wave uses the same volume at both sides
of each strip boundary within a step. Storage carries the recession.
Green–Ampt intake uses a relative tolerance of 0.01% on additional
entry, limited by water supply and soil room. A shared dimensionless
lookup partitions remaining mobile water into storage and outflow.
The [interpolation bound](../../work-packages/20261231_wbt_variable_width_mofe/stage4c/hourly/discharge.md#how-much-can-interpolation-change-the-split)
is 0.00385% on either positive depth for a single strip update.
The original Newton solve covers values above the table. There is no
low-flow cutoff.

Generated rain after interception and melt enter as hourly rates.
Supplied rain events and breakpoints retain the water in each ten-minute
interval. The [Wave-1 solver](../../work-packages/20261222_s7_wave1/package.md)
computes erosion once per active hour. Direct discharge determines
how each sediment class is divided among that hour’s pass intervals.

A single distributed OFE retains its adaptive surface calculation and
one-, five- or sixty-minute erosion schedule. Standard timed routing
retains its explicit wave. All timed passes distribute terminal soil
return uniformly within the source hour. This convention describes
the mean rate for that hour at the hillslope outlet.

Interrill erosion uses direct runoff leaving the OFE over the interval.
Rain intensity contributes only during local excess. Melt supplies
water without rain impact. Clean saturation return enters at the toe.
The five sediment classes travel with direct water. Connected D6
elements exchange the final direct flow within the day's last step.
Explicit crossings at midnight enter the next date.

Daily detachment and deposition in `H.pass` sum increases and decreases
in load between WEPP stations. Opposing changes within a station interval
can cancel. For delivery, use the reported sediment yield or multiply
each outlet concentration by runoff volume. Regenerate older distributed
passes before comparing watershed results. The optional time of
concentration report retains its [known sensitivity](../../work-packages/20261222_s6_station/package.md#watershed-timing)
on planes with zero reported shear.

## Timed rain

Choose one of two ways to supply a hillslope precipitation clock.

- With breakpoint climate, give a separate series for each date. Start at
  zero cumulative mm. Hours must increase within [0, 24] and cumulative
  depths must never decrease. Equal depths at different times specify a
  dry gap. A closing 24 on one date and an opening 0 on the next are valid.
- With non-breakpoint climate, use optional `[[inputs.rain_events]]` tables
  to specify whole uniform events. Give zero climate precipitation on every
  date touched by these events, including dates receiving a remainder.
  Elsewhere, untimed CLIGEN rain retains its midnight start assumption for
  hourly placement. For the hourly pass, Forest reconstructs the
  [within-hour delivery](watershed.md#source-timing) from modeled excess.
  Winter retains its separate generated schedule.

`start_day` counts actual calendar days from 1 at the beginning of the run.
It includes leap days and continues across years. Use seconds since midnight
in [0, 86400) for `start_s`. Give positive finite `duration_s` and `depth_mm`.
List events in start order. Overlapping events add their rates. Each OFE
receives the specified depth independently of runon.

This storm supplies 3.6 mm on day 1 and 3.6 mm in the first half hour of
day 2. The second shower raises day 2 to 5.6 mm.

```toml
[[inputs.rain_events]]
start_day = 1
start_s = 84600
duration_s = 3600
depth_mm = 7.2

[[inputs.rain_events]]
start_day = 2
start_s = 2700
duration_s = 900
depth_mm = 2
```

Both paths support [winter precipitation](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/09e1354ed5ebcfc840bdb3b57e656275c9f8ddcc/docs/work-packages/20261216_mr02_winter/package.md#verified-winter-arrivals).
When any connected OFE needs winter processing, timed depths are integrated
over each receiving hour before local phase and melt. The winter source
must exceed 0.1 mm to reach the pack or ground. Each start-dated event is
one source. Each dated breakpoint series is one observation. A trace
omitted by this rule remains in gross precipitation. A timed tail keeps
its original admission decision. Simultaneous irrigation is unsupported.

For untimed winter precipitation the generated start is a one-based slot.
A rounded 24-hour storm starts in slot 1. Other storms keep their selected
start, even if some precipitation falls tomorrow. Daily precipitation
counts arrivals, including any overlap with a new source. The pack and
liquid release use the receiving hour's temperature. The default
[Harder–Pomeroy phase rule](README.md#snow-and-precipitation-phase)
also uses the receiving day's humidity, including for a tail crossing
midnight. Both standard and distributed hillslopes use the selected rule.
Winter release is hourly, so subhourly phase changes are unresolved.

Hourly balance carries
the [wetting front and depression water](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/09e1354ed5ebcfc840bdb3b57e656275c9f8ddcc/docs/work-packages/20261216_mr07_ponding/package.md#verified-hourly-path)
through midnight. Rain and standing water share infiltration capacity.
[Mobile surface water](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/09e1354ed5ebcfc840bdb3b57e656275c9f8ddcc/docs/work-packages/20261216_mr08_recession/package.md#verified-hourly-routing)
continues moving and infiltrating on dry dates. A dry strip with no
incoming flow or surface water ends its wetting episode. A transfer at
midnight enters the receiving OFE at the start of the next date. Daily
balance retains a separate solve per date. Timed passes retain departures on the 600 s grid. [Five sediment classes](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/09e1354ed5ebcfc840bdb3b57e656275c9f8ddcc/docs/work-packages/20261216_mr09_sediment/package.md#verified-hourly-transport)
travel with the actual water arrivals. A dry receiving date can detach
rill material or deposit an incoming load. The paired pass counts detachment when the
material deposits or leaves the hillslope, which can shift it across a day
or year boundary. Use Parquet for daily totals. The distributed model
reports station changes as described above.
The watershed climate remains non-breakpoint.

Use `run FILE --trace 1 1` to inspect the first day's storm shape and
per-OFE event clock on stderr. At the end of a run, any outstanding
`pending_rain_m` (supplied clocks) or `pending_winter_m` (generated
storms) is reported there even without tracing. It is excluded
from delivered precipitation and physical water storage. Hourly timed
runs also report the mean front depth (`front_m`), ponding status,
retained depth (`retained_m`) and moving depth (`mobile_m`). The latter
two contribute to local storage. The receiver reports incoming water
still in transit separately as `transit_direct_m3` and `transit_return_m3`.
Trace depths are meters unless otherwise marked. Timed infiltration rows
include entry from standing and moving water. The trace separates direct
entry from moving water (`reinfiltration_m`) and moving water that first
fills depressions (`capture_m`). The event report gives suspended
`mobile_kg`, incoming `transit_kg` and cumulative deposited `bed_kg`
in clay, silt, small aggregates, large aggregates and sand order. After
the wave drains, stderr retains the nonzero deposit totals. See the
[report inventory](../../user-guide.md#reading-a-storm-across-midnight)
for snow, link and channel stocks and zero-export deposition. Traced
`sediment` rows show hourly arrivals, gross detachment by mechanism,
deposition and export in kg with opening and closing mobile stocks
for standard timed runs. With distributed hydrology, these rows give
the erosion interval in minutes, accepted and outlet water in m³,
interrill supply and export by class in kg. The distributed solver
carries mineral between intervals only during transit between OFEs.

## Additional inputs

For irrigation add the following table. Choose `"sprinkler"` or `"furrow"`. Give `fixed` for dates, `depletion` for a soil water trigger, or both in either order. Omit the entire table for rainfed management. Dates in schedules use simulation years. Furrow operation is limited to steady supply on a single cropland OFE with positive ridge height.

```toml
[inputs.irrigation]
system = "furrow"
fixed = "furrow.fix"
depletion = "furrow.dep"
furrow_transport = "mixed"
```

In 1.1.0, `furrow_transport` is optional and valid only with
`system = "furrow"`. Omit it or use `"mixed"` to mix sediment in one
pool per active application. Use `"spatial"` for experimental transport
through 32 strips with local discharge and grade. Both methods use the
same water history and carry the suspended load across midnight.
[The P2 comparison](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/09e1354ed5ebcfc840bdb3b57e656275c9f8ddcc/docs/work-packages/20261216_science_110/package.md)
shows how strongly estimates can differ. Older readers require omitting
the key. No positional irrigation input or command-line option changes.

Sprinklers start at midnight. An accepted request continues at the specified
rate until the requested depth is delivered. For example, 20 mm at 10⁻⁷ m/s
supplies about 8.64, 8.64 and 2.72 mm on consecutive dates. A new fixed
dose takes priority on its OFE. The interrupted dose resumes at midnight
following completion of the newer dose, most recently interrupted first.
Fixed dates and pending doses suppress new depletion triggers hillslope-wide.
The daily `irrigation_mm` is actual application. A trace gives the source
date, request and remaining amount. At run end `pending_sprinkler_m` on
stderr is unapplied water, excluded from physical storage.

A steady furrow supply must start and end within one date, with cutoff
at or before 86,400 s. Unsupported surges, contour supply and overlong
planned applications fail explicitly. Rain can cancel a fixed supply and
a depletion trial can fail to reach the toe. Check stderr for skipped
targets. A tail can continue across dates. The furrow CSV separates
`irrigation_runoff_mm` at the toe from `furrow_return_mm` generated by
soil saturation on furrow dates. Add these to rain and snow runoff to
recover the outlet depth. Both balance modes report the peak hourly mean
on furrow dates. Daily mode still updates soil once. The final report
lists `furrow_mobile_m` separately from suspended kg and pending doses.

Timed rain overlapping a new application and simultaneous irrigation
and winter melt remain unsupported. Hourly snow-free, non-contour rain
can arrive during an earlier furrow recession. See the [irrigation
checks and limits](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/09e1354ed5ebcfc840bdb3b57e656275c9f8ddcc/docs/work-packages/20261216_mr03_mr04_irrigation/package.md#verified-irrigation).

For RAP cover, add this table. The `cover` path is required within the table. The optional Gregorian `firedate` and `simulated_fire` value preserve the corresponding native fire inputs. Defaults are no fire date and `false`. Omit the table for ordinary management.

```toml
[inputs.rap]
cover = "p12.cov"
firedate = "firedate.txt"
simulated_fire = false
```

## Run and check

```sh
wepp-forest-rs hillslopes output runs/p12.run.toml runs/p13.run.toml
wepp-forest-rs run runs/p12.run.toml > daily.csv
```

`hillslopes` combines eight standard tables in ID order in `output/interchange`. Each requested pass is produced in the same simulation. Check dates, areas and runoff volume in `H.wat` and `H.pass`. The `H.pass.parquet` table is a report. Routing consumes the binary HBP. See [batch execution](batch.md) for worker counts, live progress, failures and retry.

HBP, `H.pass` and the `boundary` CSV include positive outlet volumes
below the former 1 mm runoff and 0.01 m³ lateral reporting thresholds.
Regenerate existing passes to include those deliveries. Surface water
selects EVENT and carries five sediment concentrations in kg/m³. Lateral
or tile water alone selects SUBEVENT. Baseflow can accompany any kind,
including NO EVENT. Use `runvol` in m³ for routing. The reported runoff
depth in meters can refer to a partial contributing length.

Binary volumes round to 10⁻⁹ m³ per date and component. Values rounding
to zero stay in the unrounded reports. The writer lists omitted m³ and
associated class kg on stderr. The default hourly writer keeps the two 24-value water
and sediment arrays. HBP 2.2 and 2.3 add a count of 864 little-endian binary64
amounts before groundwater on every EVENT. Each successive 600 s row
contains m³ then kg for classes 1–5. Producer `wepp-forest-rs/interval-v1`
identifies this Rust extension. Readers limited to 2.1 reject it. See the
[layout checks](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/09e1354ed5ebcfc840bdb3b57e656275c9f8ddcc/docs/work-packages/20261216_mr10_mr12_channel/package.md#source-clocks-and-compatibility).

The separate `run` command streams the selected CSV to stdout. Use
`run FILE --trace YEAR JULIAN_DAY` for additional stderr diagnostics.
Use `write-pass FILE > H12.hbp` to stream one pass with the ID and
layout from the file. Only the batch command uses `outputs.pass` to
decide whether to publish the pass in its output directory.

## Water quality

Omit `[water_quality]` to disable chemistry. Include it to simulate
chemistry in any hillslope command. Relative paths below start at the
hillslope TOML directory. Paths inside the schema-1 manifest start at
the manifest directory. Use distinct new report files for each run and
hillslope. Existing files are protected.

```toml
[water_quality]
config = "p2.wq"        # Required manifest
budget = "ledger.csv"   # Defaults to p2.wq.csv beside p2.wq
layers = "layers.csv"   # Optional layer pools
```

Optional `carbon` requires the coupled model. Optional `surface` requires
`[denitrification.surface]` in the manifest. Both name CSV files. See
the [Indian Head example](../../user-guide.md#water-quality-on-continuous-hillslopes).

For daily Parquet use the [manifest outputs and measure inventory](water-quality.md).
An enabled hill requests the six daily hillslope fluxes by default. Add
`[outputs]` to its .wq file to select a subset, extra measures or detail.

### Hourly snowpack

Both hydrology paths default to Harder–Pomeroy with the single-layer
hourly pack. See [snowpack selection](README.md#select-a-snowpack) for
legacy settings. Regenerate each affected pass from the beginning.
