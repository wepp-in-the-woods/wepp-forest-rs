# Running WEPP-Forest

Run commands from the repository root. Start with the
[complete hillslope example](../README.md#run-it) or use the checks below
to inspect individual inputs and calculations.

- [Input and forcing checks](#input-and-forcing-checks)
- [TOML run files](#toml-run-files)
- [Hillslope passes, watershed routing and Parquet outputs](#direct-wepppy-parquet)
- [Five-minute hillslope peaks](#five-minute-hillslope-peaks)
- [Subhourly hillslope diagnostics for peak flow and erosion](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/09e1354ed5ebcfc840bdb3b57e656275c9f8ddcc/docs/subhourly.md)
- [Short-storm outlet peak comparisons](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/09e1354ed5ebcfc840bdb3b57e656275c9f8ddcc/docs/short-storms.md)
- [Large watersheds](#large-watersheds)
- [Hillslope water quality](#water-quality-on-continuous-hillslopes)
- [Agricultural management and irrigation](#agricultural-management)

## Input and forcing checks

```sh
cargo build --release --locked
p=examples/delicate-game/p1
target/release/wepp-forest-rs inputs "$p.slp" "$p.cli" "$p.sol" "$p.man"
target/release/wepp-forest-rs forcing "$p.cli" > forcing.csv
target/release/wepp-forest-rs infiltration 3600 0 0.000001 0.01
cargo test --workspace --locked
```

The example has one overland flow element (OFE) and 1,095 climate days. The CSV reports precipitation depth, storm duration and peak rainfall intensity. The infiltration command takes the effective ponded time (s), previous depth (m), effective conductivity (m/s) and suction term (m). For those inputs it returns about 0.011037 m. A full storm needs GRNA to determine when ponding starts and ends.

## TOML run files

The current executable takes [version 1 run files](run-files/v1/README.md).
See the [hillslope specification](run-files/v1/hillslope.md) and the
[watershed specification](run-files/v1/watershed.md) for required inputs,
defaults and output choices. The old positional controls remain useful for
Forest comparisons. Convert a copy offline with `python3 tools/convert_run.py
runs/p1.run runs/pw0.run`. The [historical comparisons](replays/README.md) record commands for
their original revisions.

By default, hourly Harder–Pomeroy divides winter precipitation between
rain and snow. The single-layer hourly pack receives both fractions on
hillslopes and channel planes. For the historical threshold and pack,
set `precipitation_phase = "legacy_rst"` in each `[inputs.snow]` table.
The optional `hp_phase_temperature_offset_c` adds a temperature in °C
to the solved hydrometeor temperature only for this partition. The
default is zero. A positive offset increases the rain fraction.
Harder–Pomeroy uses hourly air temperature. Text climates supply daily
dew point. [Climate Parquet v2](run-files/v1/README.md#climate-parquet-v2)
supplies RH or vapor pressure deficit extrema for hourly reconstruction
on both hillslopes and channels.
See [snow parameters, units and aliases](run-files/v1/README.md#snow-and-precipitation-phase)
before changing a hillslope or channel run. Compare stored snow water
and rain plus melt separately. A change in snowfall alone cannot predict
the change in spring runoff.

## Direct WEPPpy Parquet

Run the bundled one-year storm from the checkout root. Use a fresh
`examples/run-files/output` directory. The hillslope writes its seven
tables and `H1.hbp`. Routing adds watershed tables and the three selected
sediment reports.

```sh
cargo build --release --locked
bin=target/release/wepp-forest-rs
case=examples/run-files
"$bin" hillslopes "$case/output" "$case/p1.run.toml"
"$bin" watershed "$case/pw0.run.toml" "$case/output" --threads 8
ls "$case/output/interchange"
```

Use this example to check file exchange and hourly channel routing.
The [corrected Grand Lake replay](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/09e1354ed5ebcfc840bdb3b57e656275c9f8ddcc/docs/work-packages/20261216_grand_lake_balance/package.md#coordinated-correction)
had a first-day water residual of +0.000458 m³. With [reconstructed delivery](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/09e1354ed5ebcfc840bdb3b57e656275c9f8ddcc/docs/work-packages/20261218_hydrograph_routing/package.md) it is +0.000187 m³. Candidate 261215 reports
−279.35 m³ for that day and predates the correction.

For a larger network, submit the run files together with
`"$bin" hillslopes output runs/p1.run.toml runs/p2.run.toml runs/p3.run.toml --threads 4`.
For live progress add `--progress-json` and follow the [batch runner guide](run-files/v1/batch.md).
The writer combines reports in numeric ID order. Set `pass = "H1.hbp"`
under `[outputs]` for hill 1 to save its pass or omit the key for tables alone.
The watershed command can also read existing passes. Both writers refuse
to replace existing files.

Hourly water balance automatically enables [hourly runoff and sediment](work-packages/20261214_hourly_event/package.md)
on single and multiple OFEs. The default hourly writer now produces **HBP
2.2**. Each surface event carries hourly totals and 144 intervals of water
and five sediment classes. Upgrade the watershed reader before generating
new passes. Readers limited to 2.1 reject them. Daily balance writes HBP
2.0. See the [format and timing limits](run-files/v1/watershed.md#source-timing).

Hillslopes default to [distributed routing with D6 drainage](run-files/v1/hillslope.md#distributed-hourly-model).
Rock fragments now reduce the storage capacity of distributed soil layers.
This can change runoff, water returning to the surface and sediment delivery.
To replay the former storage rule set `rock_fragment_porosity = false`.
The experimental Hillslope-Storage Boussinesq pressure-gradient solver
requires `subsurface_solver = "hsb_semi_implicit"`. See the
[run-file settings](run-files/v1/hillslope.md#storage-and-drainage-choices)
and [pass migration](run-files/v1/README.md#distributed-hydrology-migration).

For standard hydrology, set `distributed_hydrology = false` above `[inputs]`.
Daily balance, irrigation and contour retry require standard hydrology.
The positional converter writes standard hydrology and legacy snow explicitly.

In D6, percolation and lateral flow compete for
water in each soil layer. The next OFE receives lateral water at the
corresponding depth, down to its own profile bottom. On connected
hillslopes, rising rain or melt reaching the ground or a rise in
direct runoff triggers ten-minute soil exchange across the slope.
On equal-width hillslopes the model continues these exchanges while
any OFE with soil still sheds direct runoff, even across midnight.
This lets water use space that drainage frees within the hour.
Single OFEs retain hourly soil exchange. Connected erosion stays hourly.
Regenerate older distributed passes from the start of the simulation. Changes in storage
can affect runoff months later. The [D6 study](work-packages/20261227_subsurface_hydrology/d6/lateral-flow.html)
shows the changes on individual hillslopes.

Adding a [pollutant panel](run-files/v1/README.md#add-a-pollutant-panel)
selects HBP 2.3. It preserves the interval amounts and adds the fixed
coefficients once. Use Parquet and automatic or hourly routing.

Watersheds with paired HBP 2.1 or 2.2 events use **R3 channel sediment
exchange** by default for text and Parquet. Each 600-second water interval
has two sediment updates at the same mean flow. Shear controls pickup of
loose deposits. Fresh erosion draws on a finite substrate reserve. Loose
and suspended stocks start empty and carry across years by reach, source
and particle class. Run preceding years to build up the bed.

See [channel parameterization](usersum/channel-parameterization.md) for the
99.1 channel fields, optional `[inputs.channel_sediment]` and
`[inputs.r3_response]` settings and a wet-year balance check. Existing
interval run files use R3 even when both input tables are absent. To save
the bed ledger, select `storage` under `[outputs.channel_sediment]`.
Standard Parquet tables retain separate fresh detachment and sediment yield.

The `hourly` and `runoff` comparisons use R3 with incoming loads allocated
by recorded arrival and water volume, respectively. Older paired 2.1 passes
have only hourly total mass and daily class proportions. HBP 2.0, Forest
SRC3 and `routing.sediment_mode = "daily"` use daily routing. Omit the three interval
tables for these runs.

For the Forest SRC3 layout, set `pass_layout = "forest_sources"` in each
hillslope's `[outputs]`. The watershed can detect the producer or check
the same layout under `[inputs]`.
This stores separate storm and return-flow components. It
changes the pass format and how routing reconstructs the hydrograph.
The hillslope solver is selected by the water balance mode.

```sh
"$bin" hillslopes output runs/p1.run.toml runs/p2.run.toml runs/p3.run.toml
"$bin" watershed runs/pw0.run.toml output --threads 8
```

For a single pass, use `"$bin" write-pass runs/p1.run.toml > H1.hbp`.
The [Cedar Creek study](work-packages/20261214_cedar_calibration/package.md)
checks both routers and the hillslope exports.

| Coverage | WEPPpy interchange 1.2 files |
| --- | --- |
| Hillslopes | `H.wat.parquet`, `H.soil.parquet`, `H.element.parquet`, `H.ebe.parquet`, `H.pass.parquet`, `H.loss.parquet`, `H.peak.parquet` |
| Annual physical water | [`H.wat.annual.parquet` and `H.reporting.json`](run-files/v1/reporting.md) |
| Optional daily aggregation | [`totalwatsed3.parquet` and standalone subsets](run-files/v1/reporting.md) |
| Hillslopes with chemistry | [`H.wq.daily.parquet`](run-files/v1/water-quality.md) |
| All channel planes | `chnwb.parquet`, `soil_pw0.parquet` |
| Channels selected in `chan.inp` | `chanwb.parquet`, `chan.out.parquet`, `ebe_pw0.parquet` |
| Annual watershed summaries | `loss_pw0.all_years.{hill,chn,out,class_data}.parquet` |
| Average annual watershed summaries | `loss_pw0.{hill,chn,out,class_data}.parquet` |
| Outlet timing with `outlet_timing = true` | `tc_out.parquet` |

Rust writes model values directly before text rounding. No Python or
conversion step is required. [Watershed LOSS](work-packages/20261214_watershed_loss/package.md)
covers every hill and channel, including reaches omitted from `chan.inp`.
The average reports carry the number of simulated years. Legacy pollutant
columns stay null. The [pollutant reports](requirements/pollutants.md#interchange-reports)
cover hillslopes and channels annually and the outlet daily. Routing uses HBP. Legacy watershed PASS, ponds, watershed WQ
and ash recalculation remain outside this set. For physical runoff use terminal WAT Q. For delivered surface volume use PASS runvol.

For [outlet timing](work-packages/20261214_watershed_tc/package.md),
set `outlet_timing = true` in `[outputs]`. The report is omitted when no outlet day
exceeds 0.005 m³. See the [direct interchange package](work-packages/20261214_direct_parquet/package.md)
for conventions and the WEPPpy readback test.

### Five-minute hillslope peaks

For a rainfed single-OFE hillslope with `water_balance = "hourly"`,
the model reports a rolling five-minute direct runoff estimate by default.
No run-file change or scratch build is needed. Use this estimate to compare
short surface-flow peaks. Use the historical hourly fields when comparing
to earlier runs or checking routed volumes.

| Output | Estimate |
| --- | --- |
| `outputs.csv_view` of `daily`, `element` or `outlet` | `peak_5min_mm_h` in mm/h over the hillslope |
| `outputs.csv_view = "boundary"` | `peak_5min_m3_s` in m³/s |
| `hillslopes` in `output/interchange/H.peak.parquet` | Both rates and `peak_5min_start_s`, seconds from midnight to the start of the earliest maximum window |

Join the companion table to `H.pass` by `wepp_id` and `sim_day_index`,
or by hill ID, calendar `year` and `julian`. It has one row per hill
and real calendar day. All six WEPPpy 1.2 schemas and the binary pass
remain unchanged. The CSV estimate is an appended column on eligible
decks. For multiple OFEs, daily balance or irrigation, the CSV omits
the column and the companion table has null estimates.

P6b routes generated excess over 32 strips. The hydraulic step changes
with pulse timing, wave speed and potential critical shear. The reported
peak is the maximum mean over any complete 300 seconds within the day.
For example, 1 mm delivered over the maximum five minutes is 12 mm/h.
Multiply mm/h by hillslope area in m² and divide by 3,600,000 for m³/s.
A step maximum or an hourly rate answers a different question.

Ordinary CLIGEN uses the modeled storm shape within each hour. Breakpoint
and scheduled rain use spill from accepted hydraulic steps. P6b starts
each day with empty routing storage, omits soil return and does not
reapply capture or reinfiltration. Its result can exceed the native
outlet peak. A dry or return-only day has zero estimated direct peak
and no start time. Unavailable estimates are empty CSV cells or Parquet
nulls. Examples include a melt-only runoff day, an active contour or
a recession from yesterday without new spill.

The [P6b comparison](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/09e1354ed5ebcfc840bdb3b57e656275c9f8ddcc/docs/work-packages/20261217_peakflow_suite/integration.md)
checks numerical agreement. Field accuracy remains open. The estimate
does not change water balance, erosion, pass duration, `peak_mm_h`,
`H.element.PeakRO`, `H.pass.peakro` or watershed routing.

### Reading a storm across midnight

Use calendar year and Julian day with the hill, OFE or reach ID. In the
CSV hillslope views and watershed EBE, simulation year 1 is the first
climate year. The channel time series and balances retain the calendar
year. Water year changes on October 1. Common-year HBP slot 366 is padding.

For paired hourly events, `H.pass.peakro` is the largest hourly volume
divided by 3,600 s. Its equivalent duration is daily volume divided by
that peak. This duration can affect channel transmission loss. The
largest ten-minute HBP mean is the maximum interval volume divided
by 600 s. Ordinary CLIGEN now reconstructs that timing from excess and
runon within each hour. This can change watershed peaks and sediment
yield while the reported hillslope totals and peaks stay fixed. Regenerate
the passes for a new comparison. See [source timing](run-files/v1/watershed.md#source-timing).

`H.element` gives the peak in mm/h and duration in hours.
`chan.out` reports sampled reach discharge in m³/s. A midnight maximum
can appear at 86,400 s and again at 0 s. Each adjacent 600 s interval
uses half the shared ordinate. The first positive-time maximum wins a tie.

For [timed hillslopes](run-files/v1/hillslope.md#timed-rain), sum
`H.pass.tdet` and `tdep` in kg over **all real dates**. Runon can settle
inside a hill on a day with no surface export. In paired HBP events and
watershed hill LOSS, detachment is recognized when material settles or
leaves. A slot without a surface event has no mineral payload. It cannot
describe internal settlement. Use `H.pass` for the physical dates and
the five concentrations times `runvol` for exported kg. The default
[distributed model](run-files/v1/hillslope.md#distributed-hourly-model)
reports positive and negative changes between WEPP stations. These can
omit simultaneous detachment and deposition within a station interval.

To read an HBP 2.2 file in Python, use a build containing
[wepppyo3 `4a38afa`](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/09e1354ed5ebcfc840bdb3b57e656275c9f8ddcc/docs/work-packages/20261216_wepppyo3_hbp22/package.md#verified-reader).
The older packaged extension rejects this layout.
`hillslope_pass_to_columns` and `hillslope_pass_files_to_parquet`
validate the 600 s data and return daily pass fields. Select `auto`
or `hbp` for `H{id}.hbp`. AgFields weighted routing cannot preserve
these intervals and rejects both 2.2 and 2.3. For 2.3 use the
[qualified source reader](work-packages/20261219_hbp23/package.md#qualification).
Production selection remains on hold.

For untimed CLIGEN rain the runoff calculation assumes a midnight
start. Winter phase calculations can use later generated hours on
the same date. Use [timed rain](run-files/v1/hillslope.md#timed-rain)
when interpreting arrival times.

Save stderr along with the reports. A simulation can end mid-storm.
The [year-end example](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/09e1354ed5ebcfc840bdb3b57e656275c9f8ddcc/docs/work-packages/20261216_mr14_reporting/package.md#verified-reports)
shows how to reconcile the last record without extending the storm.

| Owner | Where to find closing amounts |
| --- | --- |
| OFE | Daily CSV or `H.wat` has snow water in mm. `H.wat` also gives soil, ice and interception. Without a daily table, stderr gives nonzero `snow_water_m`. |
| Pending sources | Stderr gives `pending_rain_m`, `pending_winter_m` or `pending_sprinkler_m` per receiver. These depths have yet to arrive. |
| Surface and incoming link | Stderr gives `retained_m`, `mobile_m`, `furrow_mobile_m` and the receiver's `transit_direct_m3` and `transit_return_m3`. The front depth tracks infiltration. Count only retained and moving depths as surface water. |
| Hillslope sediment | Stderr gives five classes of `mobile_kg`, incoming `transit_kg` and cumulative soil additions `bed_kg` in clay, silt, small aggregate, large aggregate and sand order. Deposits remain visible after recession. |
| Channel | `chanwb` reports reach storage in m³. `chnwb` reports plane snow and surface storage in mm. Text mode also gives nonzero storage and snow on stderr in m³ and m. |
| Channel sediment | The optional storage CSV gives bed and suspended kg by class and original source. Element 0 is the network total. When a reach has no storage row, stderr gives its nonempty classes as `bed_hill_kg`, `bed_channel_kg`, `suspended_hill_kg` and `suspended_channel_kg`. Unselected reaches also report remaining water on stderr. |
| Hillslope chemistry | The daily WQ ledger includes `suspended` and `routed_dissolved` in `closing` (kg/ha). Multiply by OFE hectares before adding incoming `pending_dissolved_kg` and `pending_attached_kg` once. |

### Large watersheds

`watershed --threads N` accepts 1–16 workers. Put the option after the
input and output paths. The default is the available CPU count up to 8.
The same workers validate HBP files, advance channel snow and soil, and
route independent reaches. Days and report rows stay in deck order.
Set the hillslope worker count separately with the same limits and default.

With multiple workers and reaches, R3 can pass sediment downstream in
three-hour blocks as soon as the contributing reaches finish each block.
Within each reach, the model still advances in order with two sediment
updates per flowing ten-minute interval. The shape of the channel network
limits how many workers can run at once.

The watershed reader validates the original HBP files and keeps one
decoded year for routing. HBP 2.x reads adjacent years together automatically.
[HBP 3.0](run-files/recharge.md#reading-passes-on-network-storage) reads one
year at a time by default. Add `--pass-read-ahead` to `watershed` or
`watershed-resume` to retain compressed years and reduce file opens on NFS.
Neither mode needs pass scratch files. Allow disk space for reports and publication.

Use `--pass-memory-mib N` after the paths to change the **nominal pass
buffer target**. The default is 1,024 MiB and the minimum is 512 MiB.
For example, on a host with room for 4 GiB of pass data plus model overhead,
run `wepp-forest-rs watershed runs/pw0.run.toml output --threads 8 --pass-read-ahead --pass-memory-mib 4096`.

The estimate covers retained compressed bytes and one decoded year. In the
3.0 default it covers only the decoded year. Total memory can
exceed the target. Leave room for validation, parser workspace, indexes,
allocator overhead, channels and reports. If one year exceeds the target,
the command stops before creating reports and prints an estimated minimum.
Retry on a worker with enough headroom using the suggested flag. Storm
frequency and pass sizes can matter more than hillslope count.

To reproduce the [scale test](work-packages/20261214_watershed_scale/package.md)
after a release build, choose a new project directory on disk.

```sh
control=$(python3 tools/watershed_scale.py scale-test)
target/release/wepp-forest-rs watershed "$control" scale-test/reports --threads 16
```

This creates a synthetic one-year network of 50,000 hillslopes and 25,000
channels using the bundled P1 history. The work package also gives the
21-year, 1,349-hillslope archive replay.

## Water quality on continuous hillslopes

For water-quality studies, cite [McGehee, Flanagan and Engel (2023)](https://doi.org/10.1016/j.iswcr.2023.02.002).
The [Fortran source history and Rust changes](attribution.md#wepp-wq-fortran)
identify which routines and versions informed this implementation.

Set `config` under `[water_quality]` in the hillslope TOML to a schema-1 manifest to simulate nitrogen, phosphorus and pesticide fate in Rust. Chemistry uses the hillslope water, crop and sediment state and feeds nutrient limitation back into growth. The usual CSV stays on stdout. Omit the table to disable chemistry. Legacy environment variables have no effect.

The `hillslopes` command writes one daily row per enabled hillslope in
`interchange/H.wq.daily.parquet`. By default it reports runoff, sediment
and below-profile losses of N and P per modeled hectare. To select
other fields or add OFEs or soil layers, edit the referenced manifest's
`[outputs]` table. See the [measure inventory and summary query](run-files/v1/water-quality.md).

The experimental [coupled microbial N model](work-packages/20261212_coupled_n/package.md) uses `model = "coupled"` under `[denitrification]`. It changes residue decay and N retention as well as gas production.

Rust accepts optional calibration parameters in the WQ manifest. Set `model` in the existing denitrification section, then add the nested table. All eight values below are defaults. Omitted fields retain those values.

```toml
[denitrification]
model = "coupled"

[denitrification.coupled]
decay_multiplier = 1.0
efficiency = 0.4
microbial_cn = 8.0
turnover_rate = 0.05
turnover_return = 0.5
fresh_retained = 0.2
ammonium_share = 0.0
gas_rate = 0.08
```

The [N and C calibration guide](work-packages/20261212_coupled_calibration/package.md) defines the parameters and explains how to assess mechanisms, timing and magnitude and report agreement within ±50% of observations. The table applies to every OFE. Stock and soiln reject it. The experimental Forest calibration backport accepts the same table. Earlier Forest builds through f0ce3349e lack this option.

For a coupled run, set `water_quality.carbon` to a new CSV path to audit incorporated residue carbon by OFE, layer and day in kg C/ha. [Carbon balance and limitations](work-packages/20261212_residue_carbon/package.md) explains how to interpret microbial turnover and the implied respiratory loss. At crop termination the coupled model distributes dead roots by the physical root masses in the upper 15 cm, 15–30 cm, 30–60 cm and below 60 cm. The file excludes background soil respiration and carbon transport.

For a Rust run with surface immobilization, replace the manifest's denitrification section with the [coupled starting profile](../examples/wq/coupled.toml). Keep the existing input files and OFE definitions. Omitting the surface table retains proportional release. Use measured residue composition when available. The [baseline and replay results](work-packages/20261212_wq_baseline/package.md) explain the calibration limits and Forest integration status.

Optionally set `water_quality.surface` to a new CSV path for daily surface C and N by OFE. Both carbon diagnostics are optional.

This example stages the bundled Indian Head wheat control for 2017. Its
[archive entry](../diagnostics/hillslopes/inventory.csv) records the Forest source
revision and input digest. Run it from the checkout root with Python 3.11+
and Cargo. The staged copy keeps the original inputs intact.

```sh
work=$(mktemp -d)
cargo build --release --locked
python3 tools/stage_hillslope.py wq/indian/p2.run "$work/indian"
fixture="$work/indian/runs"
python3 tools/convert_run.py "$fixture/p2.run"
cat >> "$fixture/p2.run.toml" <<'TOML'
[water_quality]
config = "p2.wq"
budget = "../../ledger.csv"
layers = "../../layers.csv"
TOML
target/release/wepp-forest-rs run "$fixture/p2.run.toml" > "$work/daily.csv"
head -3 "$work/ledger.csv"
```

Expect 365 daily rows, 730 species budget rows and 7,300 layer rows,
excluding the headers. Running this example checks the software and inputs.
It provides no independent validation of pollutant loads.

To produce Parquet instead, use the following command in place of the
`run` line above, with fresh CSV paths. The same setup yields 365 summary
rows. Appending the [example](../examples/wq/outputs.toml) to the staged
`p2.wq` and setting both flags to true adds 365 OFE and 3,650 layer rows.

```sh
target/release/wepp-forest-rs hillslopes "$work/output" "$fixture/p2.run.toml"
```

Manifest paths resolve from its directory, including `cropReferenceNumbers.dat`. Water quality output paths resolve from the hillslope TOML directory and must be new. The daily ledger defaults to `p2.wq.csv` beside `p2.wq`. The layer file is optional. Rows use calendar dates, one-based OFEs and kg per local hectare. Species 1 is elemental N, 2 is elemental P and 2 plus the pesticide ID is parent active ingredient. Multiply by `area_ha` for kg. Use `outlet=1` for surface and lateral delivery and sum bottom leaching separately across OFEs.

For hourly breakpoint or timed rain and for furrow schedules, the ledger
also reports `suspended` and `routed_dissolved` in kg/ha. Both are
included in `closing`. The receiver's `pending_dissolved_kg` and
`pending_attached_kg` are **kg on the incoming link**, excluded from
local stocks until arrival. Add them once to the whole hillslope
inventory. Each link's opening pending mass plus today's upstream export
equals today's accepted load plus closing pending mass. See the
[MR-13 controls and timing limits](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/09e1354ed5ebcfc840bdb3b57e656275c9f8ddcc/docs/work-packages/20261216_mr13_operations/package.md#verified-arrivals).

For a daily watershed input check, run `python3 tools/wq_inlet.py 2 p2.wq.csv p2.loads.csv`. The first argument is the hillslope ID. This exports terminal runoff, sediment and lateral loads in kg. It excludes tile and bottom losses.

Continuous cropland runs select each OFE’s drain by crop phase. A zero `drset` switches drainage off. A positive index selects depth, daily capacity, diameter and spacing in m, m/day, m and m. Set `water_balance = "hourly"` in the hillslope TOML control to enable hourly stepping. The historical peak runoff field is the largest hourly mean. Erosion uses each active hour, retaining its water and sediment transfer to the next OFE. See the [verification and current limits](work-packages/20261214_hourly_event/package.md) before interpreting sediment increases. Schedules using drains append `tile_mm`, total `storage_change_mm` and excluded `winter_trace_mm` to daily output, `tile_m3` to the hillslope boundary and `tile` in kg/ha to the WQ ledger. Sum tile loads times local hectares over **all** OFEs. HBP carries the corresponding water separately from lateral flow. Watershed routing of the WEPP-WQ ledger remains unsupported.

After a release build, run `python3 tools/replay_tile.py "$FOREST" "$NATIVE" "$TMP/tile"` with a fresh destination. The [tile package](work-packages/20261212_tile_inlet/package.md) gives the native reference, spray treatments, field comparison and water budget. The five-year B2 passes agree with Forest, but both balance modes underpredict measured tile volume.

See the [input units, budget identity, model choices and limits](work-packages/20261212_wq/package.md). For the full controls run `python3 tools/replay_wq.py ../wepp-forest "$work/check" --washington`. The [winter deposition replay](work-packages/20261212_coupled_calibration/package.md#winter-deposition-repair-and-rust-review) checks precipitation inputs and snow storage. Plant N and pesticide runoff still differ between the two models. The [paired replays](work-packages/20261212_wq_hunt/package.md) include a synthetic June 8 spray on Indian Head wheat and a Grand Lake control without wet deposition.

## Agricultural management

For irrigation, set `distributed_hydrology = false` before `[inputs]`.
Continuous cropland runs accept fixed-date, depletion and combined sprinkler
schedules under `[inputs.irrigation]` with `system = "sprinkler"`. Use simulation years for application dates. Daily output appends
`irrigation_mm` for these schedules. `liquid_input_mm` already includes
the applied water. `precipitation_mm` contains weather only.
See the [P2 checks and limits](work-packages/20261213_hillslope_support/package.md#corrected-sprinkler-histories).

Use `system = "furrow"` for fixed-date, depletion or combined furrow irrigation. The solver supports
one steady supply on a single cropland OFE with a positive ridge height.
It excludes cutback, surge and contour irrigation. Furrow output adds
`rain_runoff_mm`, `snow_runoff_mm` and `irrigation_runoff_mm` for
the daily runoff partition, plus storage change, winter trace and tile
flux for the water balance. **Furrow sediment yields remain unvalidated.**
In the hillslope `.run.toml` file, under `[inputs.irrigation]`, leave
`furrow_transport` out or set it to `"mixed"` for a single sediment
pool per supply. Set it to `"spatial"` for experimental transport
across 32 strips. The [P2 comparison](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/09e1354ed5ebcfc840bdb3b57e656275c9f8ddcc/docs/work-packages/20261216_science_110/package.md)
gives 3.67 and 5.46 US short tons per acre respectively for the same
irrigation. The field comparison does not validate either absolute
yield. See the [P2 comparisons](work-packages/20261213_hillslope_support/package.md#furrow-root-zone-precision).

```sh
p=diagnostics/hillslopes/management/release_audit
work=$(mktemp -d)
cp -R "$p/furrow-both" "$work/"
python3 tools/convert_run.py "$work/furrow-both/p2.run"
target/release/wepp-forest-rs run "$work/furrow-both/p2.run.toml" --trace 1 186 > furrow.csv
```

Set `csv_view = "harvest"` under `[outputs]` and use `wepp-forest-rs run DECK.run.toml` to report annual grain and silage harvests and perennial forage cuts. Rows identify the OFE, simulation year, Julian day, one-based plant type in the management file, operation and exported dry mass in kg/m². Fallow periods have no harvest rows. Scheduled standing-residue cuts transfer dry matter to flat field residue without exporting a harvest. The [agricultural management package](work-packages/20261211_agricultural_management/package.md) includes the 25-deck replay and crop-operation checks.

Cropland perennial grazing uses the active cycle’s herd size, animal weight, pasture area and digestibility to debit shoot dry mass before daily growth. [Grazing cycle regression](work-packages/20261212_grazing_cycle_area/package.md)
