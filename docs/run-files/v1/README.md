# WEPP-Forest run files, version 1

A run file connects the physical inputs, the simulation period and the requested outputs. Use one TOML file per [hillslope](hillslope.md) and one for the [watershed](watershed.md). Edit the files in a text editor. Paths can contain spaces. The two schemas are specific to WEPP-Forest. They follow the structure of the openWEPP continuous run files at `ce22bcd2`.

## Run the included storm

From the repository root, build with Cargo and run the two commands in order. The [hillslope](../../../examples/run-files/p1.run.toml) writes `output/H1.hbp`. The [watershed](../../../examples/run-files/pw0.run.toml) reads that pass and appends its tables to the same interchange directory. Use a fresh output directory. To change the hillslope destination, update the corresponding `pass_file` in the watershed file too.

```sh
cargo build --release --locked
bin=target/release/wepp-forest-rs
case=examples/run-files
"$bin" hillslopes "$case/output" "$case/p1.run.toml"
"$bin" watershed "$case/pw0.run.toml" "$case/output"
head -2 "$case/output/sediment_budget.csv"
```

The example changes the first day of the bundled Grand Lake climate to an 80 mm storm and keeps one year. Expect 22 Parquet tables including `sediment.channel.daily.parquet`, `H.peak.parquet` and `H.wat.annual.parquet`, the reporting receipt, the interchange 1.2 manifest, one pass and three CSVs. With [R3 channel exchange](../../usersum/channel-parameterization.md), day 1 exports about 4,816 kg. The archived 1.2.0 executable exports about 6,263 kg. This is a software check with synthetic forcing. See the [comparison and limitations](../../work-packages/20261215_toml_run_files/package.md).

See [native reporting](reporting.md) for optional daily aggregation, separate execution and channel exports.

## Add a pollutant panel

The [example panel](../../../examples/run-files/pollutants.toml) estimates
total phosphorus as P and nitrate as N. These are illustrative coefficients.
After the build above, run this separate case from the repository root.
The temporary controls stay beside the inputs so their relative paths work.

```sh
bin=target/release/wepp-forest-rs
case=examples/run-files
out=$(mktemp -d)
hill=$(mktemp "$case/hill.XXXXXX")
ws=$(mktemp "$case/ws.XXXXXX")
sed '/^\[inputs\]/a pollutants = "pollutants.toml"' "$case/p1.run.toml" > "$hill"
sed "s|output/H1.hbp|$out/H1.hbp|" "$case/pw0.run.toml" > "$ws"
"$bin" hillslopes "$out" "$hill"
"$bin" watershed "$ws" "$out"
rm "$hill" "$ws"
ls "$out"/interchange/pollutant.*.parquet
```

Expect annual hillslope and channel reports and a daily outlet report.
Only hillslopes contribute pollutant mass. See the [model and column
definitions](../../requirements/pollutants.md). The executable advertises
this feature separately from legacy `phosphorus.txt` support.

## Rules shared by both files

Use UTF-8 TOML. Put the four required top-level keys before any tables. The extension `.run.toml` is a convention. The reader checks the schema and the command's role. Unknown keys, duplicate definitions, unsupported versions, empty paths and wrong types are errors. There is no positional fallback.

| Key | Meaning |
| --- | --- |
| `schema` | Exact role-specific string shown on the next two pages. The suffix `v1` versions this contract independently of the TOML language, HBP and Parquet. |
| `run_name` | Nonblank descriptive string. Does not control filenames or IDs. |
| `unit_system` | `"metric"`. Native data files keep their own field units. |
| `years` | Positive integer, starting with the first climate year. Include complete years of forcing and matching management. Use the same dates across the network. |

Place the following paths under `[inputs]`. Resolve relative input paths against the directory containing the run file, including when the command runs from elsewhere. Absolute paths work too. The command-line output directory is relative to the working directory. No directory scan fills in omitted fields.

| Key | File and behavior |
| --- | --- |
| `management` | Required `.man`. Management must match the modeled planes. Every cropland scenario needs a finite, positive maximum plant height (HMAX, meters, eighth value of the growth record). The solver checks single precision before growth or harvest. |
| `slope` | Required `.slp`. Geometry and slope profiles. |
| `climate` | Required CLIGEN text `.cli` or standalone `.cli.parquet` with [daily weather](#climate-parquet-v2) or [embedded air](#climate-parquet-v3). |
| `soil` | Required .sol or [editable .soil.yaml](soil.md). Includes soil version and conductivity controls. |
| `pmetpara` | Optional plant and evaporation parameters. Omission uses the Forest missing-file behavior. Supply the project file when the crop lookup requires it. |
| `gwcoeff` | Optional groundwater coefficients. Omission uses the missing-file branch with the linear reservoir inactive. |
| `hourly_temperature` | Optional [winter air reconstruction](#hourly-air-temperature) for daily climates. Defaults to `"smoothed"`. Use `"legacy_hrtmp"` for earlier runs. Omit for v3. |
| `frost` | Optional Forest frost parameter file. Omission uses the native defaults. Soil conductivity rules still determine when frost is modeled. |

An explicitly named parameter file must be readable.

## Hourly air temperature

Daily CLIGEN text and climate Parquet v2 now use **smoothed** winter air.
Omit the key or set `hourly_temperature = "smoothed"` under `[inputs]`.
To reproduce earlier temperatures, add the following setting alongside
the climate path in **each hillslope and watershed** run file.

```toml
[inputs]
climate = "weather/site.cli"
hourly_temperature = "legacy_hrtmp"
```

The watershed setting controls local channel weather. It cannot change
an existing hillslope pass. Regenerate passes from the start in a fresh
directory. Hold the requested years fixed when comparing runs. Check
`hourly_temperature_methods` and `default_hourly_temperature` in
`capabilities --json`. Older executables predating the selector already
use HRTMP and reject the new key.

Smoothed air uses separate wet and dry profiles, day length and the
previous and following daily midpoints. It reaches the supplied minimum
and maximum and smooths across midnight. Missing neighbors at the ends
of the run use today's midpoint. Extending a run can therefore change
air temperatures near the former endpoint. Equal bounds give constant
air. If Tmin exceeds Tmax, correct the source or use HRTMP for historical
replay. HRTMP retains the original small-range and early-hour adjustments.

The choice affects winter frost, snow accumulation, melt and both phase
rules. The default rain/snow rule remains `legacy_rst`. Daily weather,
storm timing, winter activation and the ET equations are unchanged.
[Methods, limitations and paired replays](../../work-packages/20261225_climate_v2/daily/README.md)
describe the differences.

## Climate Parquet v3

Use the standalone output of cligen-rs profile `observed_hourly_parquet_v1`.
The only weather path is the generated climate. For example, in the
existing table of a hillslope or watershed file use

```toml
[inputs]
climate = "weather/site.cli.parquet"
```

**Omit `hourly_temperature` for v3.** An explicit `smoothed` or
`legacy_hrtmp` conflicts with the embedded air and stops the run. For
a daily comparison, generate a matching v2 artifact and use it in the
same run files. Regenerate hillslope passes before routing.

V3 adds `hourly_air_c` to the 23 daily fields. The 24 local standard
hours have already been bounded and smoothed by the producer. Slot 0
supplies the first winter hour after midnight. Storms crossing midnight
use the receiving day's air and humidity. A shorter simulation takes
the requested years from the fully validated file, preserving the
original temperatures at the cut. Forest uses the supplied profile
directly for frost, snow, melt and either phase rule. Daily ET inputs,
winter activation and CLIGEN storm timing are unchanged.

The daily calendar, observation mask, parametric precipitation and
[humidity rules](#hourly-humidity-for-precipitation-phase) below also
apply to v3. The file supplies no hourly precipitation or measured
hourly humidity. The daily mask cannot establish whether hourly air
was measured. [Verification and six-airport comparison](../../work-packages/20261225_climate_v2/hourly/README.md).

## Climate Parquet v2

Set `climate` in the existing `[inputs]` table of a hillslope or watershed
run file. A path ending in `.cli.parquet` selects the standalone cligen-rs
reader. The embedded schema selects v2 or v3. Other paths retain the text parser. Use the same selection for
`inputs` and `forcing` diagnostics.

```toml
[inputs]
climate = "weather/site.cli.parquet"
# Keep the other required paths in this table.
```

Use the **generated climate** from cligen-rs. Its 23 daily columns and
embedded header supply the storm shape, weather, site geometry, station
normals and calendar. Both observed and stochastic profiles work,
including WEPPpy K10. The raw daily `.prn.parquet`, climate Parquet v1,
and reporting exports lack this contract. A missing or incompatible v2
file stops the run. Forest never searches for text or sidecars.

Every date supplies forcing, including padded or generated days marked
`source_observed=false`. Keep complete Gregorian years from January 1.
The existing Forest storm adapter converts millimetres to metres and
hours to seconds once, retaining the 23.999 h duration cap. For v2 and v3,
`forcing` reports the Forest peak without the older CLIGEN correction.
The legacy text diagnostic keeps its original peak convention.
The original typed precision can differ from rounded text. For example, 0.02 mm can print as 0.0 mm in text. Existing
winter trace limits still apply.

### Hourly humidity for precipitation phase

Only hourly Harder–Pomeroy uses the embedded pair. The file declares
one method throughout. For a wet winter hour let `f` be the position of
the selected hourly air temperature between Tmin and Tmax, bounded to
[0, 1]. Use 0.5 when Tmin equals Tmax.

| Method | Calculation on the receiving day |
|---|---|
| `melodist_h4_v1` | Interpolate from RHmax at Tmin to RHmin at Tmax. Multiply the hourly liquid saturation pressure by RH/100. |
| `linear_vpd_v1` | Interpolate from VPDmin at Tmin to VPDmax at Tmax in Pa. Subtract that deficit from the hourly liquid saturation pressure. |

Evaluate saturation at the actual hourly temperature, even when the
interpolation weight reaches an endpoint. The phase solver receives
the equivalent dew point and retains its ice calculation at and below
freezing. Nonpositive vapor pressure stops the affected phase call with
the date and hour. A storm continuing past midnight uses the next day's
pair. Daily dew point still drives the existing melt and ET calculations.
The default RST rule ignores hourly humidity.

## Snow and precipitation phase

Both the hillslope and watershed schemas accept one optional `[inputs.snow]`
table. Omit the table for the Forest defaults shown below. Each hillslope
file controls its own snowpack. The watershed file controls snow on channel
planes. It cannot change the history in a hillslope pass.

```toml
[inputs.snow]
snowpack_model = "legacy_forest"
precipitation_phase = "legacy_rst"
rain_snow_threshold_c = 0.0
fresh_snow_density_kg_m3 = 100.0
settling_density_threshold_kg_m3 = 250.0
albedo = 0.50
```

| Descriptive key | Original key | Meaning |
|---|---|---|
| `rain_snow_threshold_c` | `rst` | Air temperature in °C at or below which the legacy rule assigns all precipitation to snow. |
| `fresh_snow_density_kg_m3` | `newsnw` | Density in kg/m³ used to convert new snow water equivalent to physical depth. The existing 522 kg/m³ cap still applies. |
| `settling_density_threshold_kg_m3` | `ssd` | Density in kg/m³ above which cold-pack settling stops. |

For `legacy_forest`, supply all three parameters together when overriding them. Use a finite
temperature and positive finite densities. Either spelling works for each
parameter. Supplying both names for the same value is a duplicate field.
Albedo is optional. It is the reflected fraction from 0 to 1. The solar
melt multiplier is `(1 − albedo) / 0.50`. For example, 0.70 reduces the
solar contribution by 40% and leaves other melt terms, soil albedo and
frost settings unchanged.

### Select a snowpack

Omitting `snowpack_model` selects `legacy_forest`. The legacy pack
retains the Forest daily temperature gate, empirical melt and density
rules. For an experimental hourly pack with fractional precipitation
use the following table in each applicable run file.

```toml
[inputs.snow]
snowpack_model = "single_layer_hourly"
precipitation_phase = "harder_pomeroy_hourly"
hp_phase_temperature_offset_c = 0.0
albedo = 0.50
fresh_snow_density_kg_m3 = 100.0
compaction_rate_multiplier = 1.0
```

The two selectors are independent. Selecting only the hourly pack keeps
`legacy_rst` at 0 °C unless `rain_snow_threshold_c` sets another value.
Selecting only a phase rule retains the legacy pack. The hourly pack
accepts a finite threshold and fresh density independently. Fresh
density must be positive and at most 522 kg/m³. The conversion from
water to snow depth must fit the selected precision. Channels use
standard precision. Omit `ssd` and `settling_density_threshold_kg_m3`.
Only the hourly pack accepts `compaction_rate_multiplier`, a positive
finite factor on the creep rate. It defaults to 1. Increasing it speeds
settling. Initial hillslope snow retains the prescribed depth at
100 kg/m³ and starts at 0 °C. Channel planes start bare.

The hourly pack carries ice mass, depth and bulk temperature through
winter. Each hour adds partitioned precipitation, accounts for cold
content and rain heat, integrates warming, cooling, melt and refreezing,
and drains all remaining liquid. There is no daily melt gate. Fixed
albedo removes the reflected fraction of incident shortwave once.
Daily solar energy supplies a cloud estimate and a terrain-adjusted
daylight distribution. The longwave estimate uses hourly air and daily
dew point. Cover reduces direct sky exposure and contributes radiation
at air temperature. Daily wind and dew point drive turbulent exchange
and rain heat independently of the phase humidity method. The hourly
pack requires usable solar potential and daylight weights. Polar night
is unsupported. No albedo aging option is available.

The activation criteria, trace rules, midnight storm tails and frost
input clock remain in effect. Snow persistence can change the days on
which winter physics runs. A day with new snowfall retains hourly
release timing even when the snow melts on arrival. Rebuild from the
original start and check snow storage, discharge and sediment before
using results. Generalization across climates is under evaluation.

### Select a phase rule

Only two values are accepted. Omitting `precipitation_phase` selects
`"legacy_rst"` and preserves the configured threshold. To use the
experimental hourly [Harder–Pomeroy method](https://doi.org/10.1002/hyp.9799)
with default snow parameters, use the following table. The offset is optional.

```toml
[inputs.snow]
precipitation_phase = "harder_pomeroy_hourly"
hp_phase_temperature_offset_c = 0.0
```

If a table already exists, add only the selector to it. Keep the calibrated
threshold for a return to `legacy_rst`. The candidate ignores that threshold.
It uses hourly air temperature and the receiving day's humidity. Text
climates use daily dew point in °C. Climate v2 and v3 use the [hourly
reconstruction](#hourly-humidity-for-precipitation-phase). Relative
humidity is capped at saturation.
A psychrometric energy balance gives the temperature of the falling
precipitation. The optional finite `hp_phase_temperature_offset_c`
defaults to 0.0 °C. Add it to the solved hydrometeor temperature to get T.
Positive values produce more rain. Negative values favor snow. This
changes only the hourly partition, leaving air and dew-point temperatures,
the solver and melt forcing intact. The legacy rule ignores the offset.
The hourly fraction falling as rain is
`1 / (1 + 2.50286 × 0.125006^T)`, where T includes the offset in °C.
The remainder falls as snow. Both fractions enter the selected
pack. Rain can refreeze in the hourly pack. Only the legacy pack can
retain liquid between hours.

The selector leaves precipitation totals, winter activation, source trace
rules, storm timing and the soil time step unchanged. Outside winter
processing, precipitation remains rain. No humidity file or station
download is used. Daily dew point may miss within-storm humidity changes.
The candidate has not been qualified for production use.

## Migrate a project

In a working copy of a continuous metric deck, leave the old files and sidecars in place during conversion. The offline Python tool writes new files alongside the originals and refuses to replace them. Run the converter once per input or pass several controls together.

```sh
python3 tools/convert_run.py runs/p1.run runs/p2.run
python3 tools/convert_run.py --reports runs/pw0.run
"$bin" hillslopes output runs/p1.run.toml runs/p2.run.toml
"$bin" watershed runs/pw0.run.toml output
```

Check IDs, pass destinations, length, irrigation schedules and output choices before running. Use `--hill-id N` for a single nonstandard hillslope name. A legacy pass request becomes `H<ID>.hbp`. Standard `.pass.dat` references become `.hbp`. Regenerate the passes. The tool does not translate the binary or ASCII data, replay interactive output prompts, or add support for unsupported physical inputs. Older master pass prompts have no equivalent. `--reports` is for interval watersheds only.

The converter reads `wepp_ui.txt` presence, `snow.txt` values, `tc.txt` presence, the two values in `channel_sediment.txt`, native parameter paths and RAP settings. The model subsequently uses the TOML settings. Old marker files can remain without affecting the run. For chemistry, add `[water_quality]` to each applicable hillslope and point `config` at its manifest. **Inherited WQ variables are ignored. Omitting this table disables chemistry.**

Existing schema-1 chemistry manifests now produce a daily summary with
`hillslopes`. See the [native WQ contract](water-quality.md) for optional
detail, migration and capability checks.

For continuous runs, pass all selected controls to one invocation. Existing commands work unchanged. Use [the batch runner guide](batch.md) to migrate supervisors to `--threads N` and `--progress-json`, verify fresh products and handle interrupted runs.

### Climate migration

Check `capabilities --json` for the requested version in
`climate_parquet_versions` and the method in `climate_hourly_humidity`.
The original scalar `climate_parquet_version = 2` remains for existing
v2 clients. For v3 require `3` in the list and `bounded_smooth_v1` in
`climate_hourly_air`. Remove any daily reconstruction setting and update
the climate paths for the intended hillslopes and channels. Regenerate
aligned passes from the start in a fresh directory. Verify location,
normals, calendar, typed precipitation and daily dew point before
attributing changes to the phase rule. No extra run-file key, data
service, flag or environment variable is required. Retain the text
path and select [legacy HRTMP](#hourly-air-temperature) for historical replay.
Ordinary run-file conversion inherits the new default. The Fortran
comparison helper `stage_control` writes the historical choice explicitly.

### Snow migration

Use `capabilities --json` to check `snowpack_models` and
`default_snowpack_model`. Older builds without these fields require
omission of both new keys. To test the [hourly pack](#select-a-snowpack)
on a legacy deck, replace `ssd` or its descriptive alias with
`snowpack_model = "single_layer_hourly"`. Keep the original phase
settings for a pack-only comparison. Remove
`compaction_rate_multiplier` and restore the original three-parameter
table when returning to the legacy pack. Use fresh passes for each
hillslope change. Selecting a different pack on the watershed alone
affects its channel planes and leaves existing hillslope passes intact.

No migration is needed for the hourly rule. Omit
`hp_phase_temperature_offset_c` to preserve the original coefficients.
For an offset experiment, use the same value under `[inputs.snow]` on
the participating hillslopes and watershed. Regenerate the passes.

Existing `rst`, `newsnw` and `ssd` run files and converted `snow.txt`
values need no edits. For an experiment, copy the controls, set
`precipitation_phase` under `[inputs.snow]` on the participating hillslopes
and channels, and regenerate the passes from the original start date in a
fresh output directory. Restore the original files or set `"legacy_rst"`
to repeat the phase control with the same `hourly_temperature` setting. There is no top-level `[snow]` table, CLI switch
or environment override.

Check `capabilities --json` for `snow_precipitation_phases` before
using the selector or descriptive aliases. With an older executable, use
the original names and omit the selector. Older executables cannot run
the candidate. Only include `albedo` on builds with `snow_albedo_supported`.

### Distributed hydrology migration

Launchers on the development branch should replace `WEPP_DISTRIBUTED=1`
with [`distributed_hydrology = true`](hillslope.md#distributed-hourly-model)
at the top level of each participating hillslope file. The executable
ignores the old environment variable. The new selection uses a 2 m target
spacing. To reproduce the historical 32-strip trial use its pinned build.
Existing files without the key retain the standard model.

Every file with `distributed_hydrology = true` now runs D6 soil drainage
with distributed water and Wave-1 erosion. There is no drainage selector.
For pre-D6 distributed results use the earlier executable (branch revision
`dc39d2d6`). Check the [soil layer count](soil.md#computational-depth)
and regenerate participating hillslope passes together from the beginning
of the history before routing. The filenames, schemas and commands remain
unchanged. See the [D6 integration checks](../../work-packages/20261227_subsurface_hydrology/integration/README.md).
See the [S7 comparison](../../work-packages/20261222_s7_wave1/package.md)
for the change in daily detachment and deposition accounting.

## Production argument policy

Each scientific setting and output selection belongs to one run-file key. The executable rejects retired flags even when they agree with the file. It reads no model settings from the environment. Use command arguments for commands, file paths and destinations. Prefix a path starting with a dash with `./`. The remaining flags provide help, version, capability discovery, a hillslope stderr trace, worker counts, the watershed pass memory target and live batch progress. Standalone diagnostics have their own interfaces.

Watershed launchers can omit the new [pass memory option](watershed.md#pass-memory)
to use 1,024 MiB. Large jobs that previously used temporary pass files can
now require a larger target. Surface the suggested retry value to the
operator. Keep the setting out of TOML and the environment.

See the [migration table](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/09e1354ed5ebcfc840bdb3b57e656275c9f8ddcc/docs/work-packages/20261218_production_cli/package.md#migration) before updating an existing launcher. The new keys extend v1. Older binaries can reject them.

## Release metadata and WEPPpy

The [packaging command](../../../release/README.md#sidecar-contents-and-ownership) places `<executable>.json` beside each role. Both `wepp-binary-release-metadata-v1` objects have this subset of `features`, also available from `capabilities --json`.

```json
{
  "channel_sediment_daily_supported": true,
  "hillslope_sediment_tracing_supported": true,
  "hillslope_sediment_tracing_version": 1,
  "hillslope_sediment_event_threshold_supported": true,
  "run_file_format": "toml",
  "run_file_version": 1,
  "run_file_schemas": {
    "hillslope": "wepp-forest-hillslope-runfile-v1",
    "watershed": "wepp-forest-watershed-runfile-v1"
  }
}
```

Starting with 1.3.3, both roles advertise the same watershed capabilities.
The daily channel table is automatic for watershed Parquet runs. Tracing v1
is optional and defaults to off. Set `routing.trace_hillslope_sediment` to
`true` to enable annual outlet attribution by source hill. The optional
`routing.hillslope_event_threshold_kg` defaults to zero for complete attribution.
A positive threshold filters new events. It does not enable tracing.
These flags describe support. Check the run configuration and files to determine
which outputs were produced. Version 1.3.2 implements these outputs but lacks
the declarations. Keep its original sidecars intact.

WEPPpy verifies the identities and hashes of its installed pair. For a matching TOML pair require integer `1`, select the schema by `binary_role`, read soil capacity inputs from `inputs.soil`, and pass paths as arguments using the commands above. Preserve the existing launcher for old releases where both files lack run-file metadata. Fail clearly on partial declarations, role disagreements, unknown formats, new versions and mismatched schemas. Never infer format from a date or retry positional input after a TOML error. The installed launcher expects ordinary 2.0 and 2.2 passes. Configured runs
advertise `pollutants_hbp_schema = "2.3"` separately. See the
[capability checks](../../requirements/pollutants.md#release-sidecars-and-wepppy)
before connecting a new launcher.
