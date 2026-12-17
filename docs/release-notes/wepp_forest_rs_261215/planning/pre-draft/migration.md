# Moving an existing project to Rust 1.0.0

[What changed](README.md) · [Historical run-file guide](https://github.com/wepp-in-the-woods/wepp-forest-rs/tree/122577e229dd88acdc4f02e86d008949a79e5936/docs/run-files/v1) · [Operator notes](../../../../../release/wepp_forest_rs_261215_release_notes.md)

## Preserve the comparison

1. Keep the original project, model files, sidecars, weather, management, run controls, outputs and calibration settings together. Record the executable names, hashes, operating system, input revisions and time span. Work on a copy with a fresh output directory.
2. Check both executable sidecars and `capabilities --json`. The 261215 pair declares `run_file_format = "toml"`, integer `run_file_version = 1` and a separate schema for each role. Confirm the two binaries and their hashes against the build record. Check that the launcher actually reads the declarations and passes a file path to the correct role.
3. Use the converter at the 1.0.0 source revision. It reads positional controls and the original presence or contents of companion files, including `wepp_ui.txt`, `snow.txt`, `tc.txt` and `channel_sediment.txt`. Leave them in the copy for conversion. The Rust executable subsequently reads the named TOML settings. A TOML error needs a correction to the control file.

For a two-hillslope example, set `bin` to the 1.0.0 executable. Run from the source checkout with the copied project in `runs`. The converter creates new controls beside the originals. Check those controls before running the last two commands.

```sh
python3 tools/convert_run.py runs/p1.run runs/p2.run runs/pw0.run
"$bin" hillslopes output runs/p1.run.toml runs/p2.run.toml
"$bin" watershed runs/pw0.run.toml output
```

## Check each project type

| Project | Check before the first run | Compare before recalibrating |
| --- | --- | --- |
| Individual slope | Select the hillslope schema, metric units, years, slope ID, sections, management, climate, soil version, conductivity flag and daily or hourly mode. Resolve input paths from the run file. | Run `"$bin" run runs/p1.run.toml --output daily > daily.csv`. Match by section, calendar year and day. Compare precipitation, liquid water, runoff, soil water and sediment leaving the final section. |
| Snow, roads or fire | Check the rain threshold in °C, both snow densities in kg/m³, frost file, ground cover, disturbance date and the order and width of sections. Use continuous non-breakpoint forcing. | Check the first snow, maximum stored water, melt date and runoff. For roads, compare soil entering and leaving each section. Preserve kg/m and kg as distinct quantities. |
| Crop, tile or irrigation | Restore plant parameters, rotations, drain selection, pipe depth, bed conductivity and any override. Match the schedule and water mode. Sprinklers accept fixed, depletion or combined schedules. Furrow support requires a single cropland section, positive ridge height and steady supply. | Check application dates and depths, available water, drainage, deep seepage, harvest and residue. Liquid input already includes irrigation. Do not add it twice. Cutback, surge and contour irrigation are outside this release. |
| Hillslope chemistry | Preserve the separate water-quality manifest, its relative input paths and the selected option. Set `WEPP_WQ_CONFIG`, a fresh `WEPP_WQ_BUDGET_FILE` and optionally `WEPP_WQ_LAYER_FILE`. Check the selected program actually produced chemistry outputs. | Compare starting inventories, removed crop nitrogen, gas and water losses, and nitrate by depth after harvest. Check the named stock boundaries. The Washington comparisons make this a priority. |
| Connected watershed | Check dates, structure, source IDs, channel files, stable fallow inputs and the 600-second parabolic MC4 setup. Request `H<ID>.hbp` from every hillside and match each watershed `pass_file` to its destination. Regenerate the full set from day one. | Compare the hillside outlet, reach inlet and watershed outlet separately. Check daily volumes, event arrival, peak reporting mode, deposition, remobilization and final stores. Include the water and class balances. |

**Check crop height and soil horizons.** Require positive maximum crop heights. In the [Palouse barley test](data/crop_height.csv), Rust 1.0.0 completed a year at zero height with no runoff. At the original 1 m it produced 6.93 mm. At −1 m it stopped with a cover error on day 347. The beta rejected both invalid heights but returned status zero. Verify its completion message and the expected dates.

The beta accepts at most 23 declared soil horizons. Rust completed the [24-horizon variant](data/soil.csv). Preserve measured boundaries and document any changes to the soil profile.

## Check the handoff

- With the default writer, daily balance writes HBP 2.0. Hourly balance writes paired HBP 2.1 with 24 water volumes and 24 total sediment masses per event. Five daily class concentrations share the hourly fractions. The Forest source option can also select 2.1 with daily balance. Keep one compatible layout and calendar across the network. Old ASCII passes and the Parquet pass report cannot supply the binary handoff.
- A matching 2.1 header alone does not guarantee compatible content. In these replays, beta rejected paired Rust files. Rust rejected the beta’s Blackwood input with paired sediment controls. For the specific comparison layout, use `--forest-sources` consistently and omit the interval-only exchange controls and reports. That changes the sediment calculation. See [what was tested](methods.md#watershed-comparisons).
- For a paired interval watershed, the converter option `--reports` can request the extra sediment reports. Record any settings under `[inputs.channel_sediment]`. Both exchange factors default to 1. A new run starts with an empty loose bed. Starting partway through a record changes the initial state.
- Check the downstream launcher and reader with a real file. Verify version support, dates, units, source flags, row counts and totals before relying on downstream tables. The release’s integration notes describe work still required at that time. A newer reader installation is a separate decision.
- Preserve full years including warm-up. Separate a daily mean from a within-day maximum, match the selected outlet and keep calendar and water-year summaries distinct. Reconcile changes in storage before comparing totals. Where the reports disagree, retain the first date, input, initial state and both values.

## Check the installation

Use the complete 1.0.0 checkout, including `tests/fixtures/channel-runon`, and a fresh example output directory. The example references files outside its own directory.

```sh
case_dir=examples/run-files
"$bin" hillslopes "$case_dir/output" "$case_dir/p1.run.toml"
"$bin" watershed "$case_dir/pw0.run.toml" "$case_dir/output"
head -2 "$case_dir/output/sediment_budget.csv"
```

The Linux check produced 19 Parquet files, one binary pass and three sediment CSVs. The synthetic storm exported 6,442.894 kg on day 1. The printed sediment residual was zero. The day-one channel water residual was **−279.35 m³**. This is a known limitation of 1.0.0.

**Scope limit.** Executable pond routing and watershed chemistry were unavailable. Individual pond routines had library tests. A watershed with an impoundment needs a separate assessment. Preserve the original project. The later work on midnight continuity, HBP 2.2 and Cedar hillslope 298 falls outside the 1.0.0 report.
