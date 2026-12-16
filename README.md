# wepp-forest-rs

WEPP-Forest simulates water, erosion and sediment delivery from hillslopes
through a watershed. This Rust implementation of the Water Erosion Prediction
Project (WEPP) simulates hillslopes with one or more overland flow
elements, routes water and sediment through channels and optionally
simulates hillslope water quality.

Start with the [bundled hillslope](#run-it) or the
[connected watershed](#direct-wepppy-parquet). Consult the
[run-file specifications](docs/run-files/v1/README.md) and
[model limitations](release/wepp_forest_rs_unreleased_release_notes.md)
before interpreting results.

For a reproducible Linux environment, [run the CLI in a container](release/README.md#run-in-a-container).

## License, credit and citation

Copyright © 2026 Roger Lew, University of Idaho. This project uses the
[GNU Affero General Public License, version 3 only](LICENSE)
(`AGPL-3.0-only`). See [NOTICE](NOTICE) for the scope of the grant and
the rights retained by contributors.

WEPP-Forest builds on USDA WEPP and Anurag Srivastava's WEPP-UI and Forest
work. The hillslope chemistry translates and adapts Ryan P. McGehee's
WEPP-WQ Fortran, including contributions from Reza Savabi and routines
adapted from SWAT 2012. The imported openWEPP components retain their
[Apache-2.0 terms](third_party/openwepp/LICENSE).

Use [CITATION.cff](CITATION.cff) to cite the software. Include the exact
Git commit or archived release and cite the [relevant model sources](docs/attribution.md)
for the processes used. No release DOI has been assigned.

## Funding acknowledgment for [I-CREWS](https://idahocrews.org/)

This project, "RII Track-1: Idaho Community-engaged Resilience for Energy-Water Systems (I-CREWS)," was funded under National Science Foundation grant No. OIA-2242769. The total amount of federal funds for the project is $20 million, while the total amount of non-federal funds for the project is $4 million.

## Participate

See the [contribution guide](CONTRIBUTING.md), [code of conduct](CODE_OF_CONDUCT.md)
and [software management and public release plan](docs/software-management.md).

Open development assignments and their replay instructions are in the [work-package index](docs/work-packages/README.md).

See the [release guide](release/README.md) and [draft release notes](release/wepp_forest_rs_unreleased_release_notes.md) for build instructions, qualification results and known limits.

## Run it

From a fresh checkout with Cargo installed, the sample inputs are included.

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

The current executable takes [version 1 run files](docs/run-files/v1/README.md).
See the [hillslope specification](docs/run-files/v1/hillslope.md) and the
[watershed specification](docs/run-files/v1/watershed.md) for required inputs,
defaults and output choices. The old positional controls remain useful for
Forest comparisons. Convert a copy offline with `python3 tools/convert_run.py
runs/p1.run runs/pw0.run`. Earlier investigations below record commands for
their original revisions.

## Direct WEPPpy Parquet

Run the bundled one-year storm from the checkout root. Use a fresh
`examples/run-files/output` directory. The hillslope writes its six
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

Use this example to check file exchange. The [connected storm replay](docs/work-packages/20261215_toml_run_files/package.md)
reports a first-day channel water residual of −279.35 m³. Water closure
for that event remains unresolved.

For a larger network, submit the run files together with
`"$bin" hillslopes output runs/p1.run.toml runs/p2.run.toml runs/p3.run.toml`.
The writer combines reports in numeric ID order. Set `pass = "H1.hbp"`
under `[outputs]` for hill 1 to save its pass or omit the key for tables alone.
The watershed command can also read existing passes. Both writers refuse
to replace existing files.

Hourly water balance automatically enables [hourly runoff and sediment](docs/work-packages/20261214_hourly_event/package.md)
on single and multiple OFEs. The default hourly HBP 2.1 pass carries
24 water volumes and 24 sediment masses per surface event. The watershed
command reads those passes directly. Daily water balance still writes HBP 2.0.

Watersheds with paired hourly HBP 2.1 events automatically route channel
sediment on the 600-second water grid, with [deposition and remobilization](docs/work-packages/20261215_channel_sediment_storage/package.md)
enabled for both text and Parquet. Deposited mass persists by reach, original
source and class within a run. A cold start has zero loose material. Fresh
substrate remains erodible. Channel files stay at 99.1.

To tune exchange, put both dimensionless values in the watershed run file.
Omitting this table gives the following defaults.

```toml
[inputs.channel_sediment]
settling_factor = 1.0
remobilization_share = 1.0
```

The first scales effective settling area and must be nonnegative. The second
is the fraction of the excess-shear budget available to loose deposits
before fresh erosion, from 0 to 1. The defaults are the original uncalibrated
assumptions. See the [Blackwood sensitivity study](docs/work-packages/20261215_channel_sediment_storage/calibration/README.md)
before applying site-specific values.

HBP 2.0 and Forest SRC3 events use daily sediment routing. The existing
`--sediment daily` comparison still selects the historical solver. The
`hourly` and `runoff` comparisons both use persistent storage and allocate
incoming loads by hourly sediment mass and water volume, respectively.
Select any of the three CSV reports under `[outputs.channel_sediment]`
for text or Parquet interval runs. All three are optional. Omit both
channel sediment tables for daily routing. Parquet keeps its existing schemas and reports fresh
detachment separately from total sediment yield. Its tables omit the bed ledger.

For the Forest SRC3 layout, select `--forest-sources` when writing.
This stores separate storm and return-flow components. It
changes the pass format and how routing reconstructs the hydrograph.
The hillslope solver is selected by the water balance mode.

```sh
"$bin" hillslopes output --forest-sources runs/p1.run.toml runs/p2.run.toml runs/p3.run.toml
"$bin" watershed runs/pw0.run.toml output --forest-sources --threads 8 --parquet
```

For a single pass, use `"$bin" write-pass runs/p1.run.toml 1 --forest-sources > H1.hbp`.
The [Cedar Creek study](docs/work-packages/20261214_cedar_calibration/package.md)
checks both routers and the hillslope exports.

| Coverage | WEPPpy interchange 1.2 files |
| --- | --- |
| Hillslopes | `H.wat.parquet`, `H.soil.parquet`, `H.element.parquet`, `H.ebe.parquet`, `H.pass.parquet`, `H.loss.parquet` |
| All channel planes | `chnwb.parquet`, `soil_pw0.parquet` |
| Channels selected in `chan.inp` | `chanwb.parquet`, `chan.out.parquet`, `ebe_pw0.parquet` |
| Annual watershed summaries | `loss_pw0.all_years.{hill,chn,out,class_data}.parquet` |
| Average annual watershed summaries | `loss_pw0.{hill,chn,out,class_data}.parquet` |
| Outlet timing with `outlet_timing = true` | `tc_out.parquet` |

Rust writes model values directly before text rounding. No Python or
conversion step is required. [Watershed LOSS](docs/work-packages/20261214_watershed_loss/package.md)
covers every hill and channel, including reaches omitted from `chan.inp`.
The average reports carry the number of simulated years. Pollutant values
are null. Routing uses HBP. Legacy watershed PASS, ponds, watershed WQ
and derived products such as TotalWatSed3 remain outside this set.

For [outlet timing](docs/work-packages/20261214_watershed_tc/package.md),
set `outlet_timing = true` in `[outputs]`. The report is omitted when no outlet day
exceeds 0.005 m³. See the [direct interchange package](docs/work-packages/20261214_direct_parquet/package.md)
for conventions and the WEPPpy readback test.

### Large watersheds

`watershed --threads N` accepts 1–16 workers. Put the option after the
input and output paths. The default is the available CPU count up to 8.
The same workers validate HBP files, advance channel snow and soil, and
route independent reaches. Days and report rows stay in deck order.
This setting applies to the watershed command only.

For large runs, point `TMPDIR` at fast local disk. By default the runner
uses the output filesystem. If the decoded history exceeds 512 MiB,
the runner uses temporary files and reads a window of days at a time.
Allow 216 bytes of scratch per hillslope-day for either pass layout.
At 50,000 hillslopes that's about 3.9 GB
per year, in addition to the input and output files. The window size
excludes channel state, report buffers and the HBP files being parsed.

To reproduce the [scale test](docs/work-packages/20261214_watershed_scale/package.md)
after a release build, choose a new project directory on disk.

```sh
control=$(python3 tools/watershed_scale.py scale-test)
target/release/wepp-forest-rs watershed "$control" scale-test/reports --threads 16 --parquet
```

This creates a synthetic one-year network of 50,000 hillslopes and 25,000
channels using the bundled P1 history. The work package also gives the
21-year, 1,349-hillslope archive replay.

## Water quality on continuous hillslopes

For water-quality studies, cite [McGehee, Flanagan and Engel (2023)](https://doi.org/10.1016/j.iswcr.2023.02.002).
The [Fortran source history and Rust changes](docs/attribution.md#wepp-wq-fortran)
identify which routines and versions informed this implementation.

Set `WEPP_WQ_CONFIG` to a schema-1 manifest to simulate nitrogen, phosphorus and pesticide fate in Rust. Chemistry uses the hillslope water, crop and sediment state and feeds nutrient limitation back into growth. The usual CSV stays on stdout. Omit all WQ variables for the original run.

The experimental [coupled microbial N model](docs/work-packages/20261212_coupled_n/package.md) uses `model = "coupled"` under `[denitrification]`. It changes residue decay and N retention as well as gas production.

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

The [N and C calibration guide](docs/work-packages/20261212_coupled_calibration/package.md) defines the parameters and explains how to assess mechanisms, timing and magnitude and report agreement within ±50% of observations. The table applies to every OFE. Stock and soiln reject it. The experimental Forest calibration backport accepts the same table. Earlier Forest builds through f0ce3349e lack this option.

For a coupled run, set `WEPP_WQ_CARBON_FILE` to a new CSV path to audit incorporated residue carbon by OFE, layer and day in kg C/ha. [Carbon balance and limitations](docs/work-packages/20261212_residue_carbon/package.md) explains how to interpret microbial turnover and the implied respiratory loss. At crop termination the coupled model distributes dead roots by the physical root masses in the upper 15 cm, 15–30 cm, 30–60 cm and below 60 cm. The file excludes background soil respiration and carbon transport.

For a Rust run with surface immobilization, replace the manifest's denitrification section with the [coupled starting profile](examples/wq/coupled.toml). Keep the existing input files and OFE definitions. Omitting the surface table retains proportional release. Use measured residue composition when available. The [baseline and replay results](docs/work-packages/20261212_wq_baseline/package.md) explain the calibration limits and Forest integration status.

Optionally set `WEPP_WQ_SURFACE_FILE` to a new CSV path for daily surface C and N by OFE. Both carbon diagnostics are optional.

This example stages the bundled Indian Head wheat control for 2017. Its
[archive entry](diagnostics/hillslopes/inventory.csv) records the Forest source
revision and input digest. Run it from the checkout root with Python 3.11+
and Cargo. The staged copy keeps the original inputs intact.

```sh
work=$(mktemp -d)
cargo build --release --locked
python3 tools/stage_hillslope.py wq/indian/p2.run "$work/indian"
fixture="$work/indian/runs"
python3 tools/convert_run.py "$fixture/p2.run"
WEPP_WQ_CONFIG="$fixture/p2.wq" \
WEPP_WQ_BUDGET_FILE="$work/ledger.csv" \
WEPP_WQ_LAYER_FILE="$work/layers.csv" \
target/release/wepp-forest-rs run "$fixture/p2.run.toml" > "$work/daily.csv"
head -3 "$work/ledger.csv"
```

Expect 365 daily rows, 730 species budget rows and 7,300 layer rows,
excluding the headers. Running this example checks the software and inputs.
It provides no independent validation of pollutant loads.

Manifest paths resolve from its directory, including `cropReferenceNumbers.dat`. Output paths resolve from the working directory and must be new. The daily ledger defaults to `p2.wq.csv` beside `p2.wq`. The layer file is optional. Rows use calendar dates, one-based OFEs and kg per local hectare. Species 1 is elemental N, 2 is elemental P and 2 plus the pesticide ID is parent active ingredient. Multiply by `area_ha` for kg. Use `outlet=1` for surface and lateral delivery and sum bottom leaching separately across OFEs.

For a daily watershed input check, run `python3 tools/wq_inlet.py 2 p2.wq.csv p2.loads.csv`. The first argument is the hillslope ID. This exports terminal runoff, sediment and lateral loads in kg. It excludes tile and bottom losses.

Continuous cropland runs select each OFE’s drain by crop phase. A zero `drset` switches drainage off. A positive index selects depth, daily capacity, diameter and spacing in m, m/day, m and m. The presence of `wepp_ui.txt`, even when empty, enables hourly stepping. Peak runoff is the largest hourly mean. Erosion uses each active hour, retaining its water and sediment transfer to the next OFE. See the [verification and current limits](docs/work-packages/20261214_hourly_event/package.md) before interpreting sediment increases. Schedules using drains append `tile_mm`, total `storage_change_mm` and excluded `winter_trace_mm` to daily output, `tile_m3` to the hillslope boundary and `tile` in kg/ha to the WQ ledger. Sum tile loads times local hectares over **all** OFEs. HBP carries the corresponding water separately from lateral flow. Watershed chemistry remains unsupported.

After a release build, run `python3 tools/replay_tile.py "$FOREST" "$NATIVE" "$TMP/tile"` with a fresh destination. The [tile package](docs/work-packages/20261212_tile_inlet/package.md) gives the native reference, spray treatments, field comparison and water budget. The five-year B2 passes agree with Forest, but both balance modes underpredict measured tile volume.

See the [input units, budget identity, model choices and limits](docs/work-packages/20261212_wq/package.md). For the full controls run `python3 tools/replay_wq.py ../wepp-forest "$work/check" --washington`. The [winter deposition replay](docs/work-packages/20261212_coupled_calibration/package.md#winter-deposition-repair-and-rust-review) checks precipitation inputs and snow storage. Plant N and pesticide runoff still differ between the two models. The [paired replays](docs/work-packages/20261212_wq_hunt/package.md) include a synthetic June 8 spray on Indian Head wheat and a Grand Lake control without wet deposition.

## Agricultural management

Continuous cropland runs accept fixed-date, depletion and combined sprinkler
schedules under `[inputs.irrigation]` with `system = "sprinkler"`. Use simulation years for application dates. Daily output appends
`irrigation_mm` for these schedules. `liquid_input_mm` already includes
the applied water. `precipitation_mm` contains weather only.
See the [P2 checks and limits](docs/work-packages/20261213_hillslope_support/package.md#corrected-sprinkler-histories).

Use `system = "furrow"` for fixed-date, depletion or combined furrow irrigation. The solver supports
one steady supply on a single cropland OFE with a positive ridge height.
It excludes cutback, surge and contour irrigation. Furrow output adds
`rain_runoff_mm`, `snow_runoff_mm` and `irrigation_runoff_mm` for
the daily runoff partition, plus storage change, winter trace and tile
flux for the water balance. See the [P2 comparisons](docs/work-packages/20261213_hillslope_support/package.md#furrow-root-zone-precision).

```sh
p=diagnostics/hillslopes/management/release_audit
work=$(mktemp -d)
cp -R "$p/furrow-both" "$work/"
python3 tools/convert_run.py "$work/furrow-both/p2.run"
target/release/wepp-forest-rs run "$work/furrow-both/p2.run.toml" --trace 1 186 > furrow.csv
```

Use `wepp-forest-rs run DECK.run.toml --output harvest` to report annual grain and silage harvests and perennial forage cuts. Rows identify the OFE, simulation year, Julian day, one-based plant type in the management file, operation and exported dry mass in kg/m². Fallow periods have no harvest rows. Scheduled standing-residue cuts transfer dry matter to flat field residue without exporting a harvest. The [agricultural management package](docs/work-packages/20261211_agricultural_management/package.md) includes the 25-deck replay and crop-operation checks.

Cropland perennial grazing uses the active cycle’s herd size, animal weight, pasture area and digestibility to debit shoot dry mass before daily growth. [Grazing cycle regression](docs/work-packages/20261212_grazing_cycle_area/package.md)

## Continuous hillslope replay

Run these commands from the Rust checkout. The Python comparator requires Linux x86-64 and a local Forest clone containing the reference commit. Give it a fresh destination for each run.

```sh
cargo build --release --locked
target/release/wepp-forest-rs run examples/delicate-game/p1.run.toml > p1-daily.csv
python3 tools/replay_continuous.py ../wepp-forest /tmp/wepp-rs-m2-results
target/release/wepp-forest-rs run /tmp/wepp-rs-m2-results/p23/runs/p23.run.*.toml --trace 1 94 > p23-daily.csv 2> day94.trace
python3 tools/replay_event.py
cargo test --workspace --locked
```

The comparator extracts both full decks, their side files and the pinned executable from Forest Git. Each reference simulation has its own run and output directories. Rust reads only the inputs. The comparator checks the complete set of (OFE, simulation year, Julian day) keys, finite values, positive-Q dates and the day 94 event intervals. Add `--require-match` to make a field outside tolerance return a failing exit status.

### M3 erosion and multi-OFE replay

Run `python3 tools/replay_m3.py ../wepp-forest /tmp/wepp-rs-m3-results` with a fresh destination. Inside it, each deck has a separate Forest output directory and Rust daily, element and outlet CSVs. Run a deck directly with `wepp-forest-rs run DECK.run.toml --output daily|element|outlet` (choose one output). The element view includes all OFEs on hillslope event dates and on the first and fifteenth of each month. Outlet records retain kg/m precision even when Forest EBE rounds to zero. The replay checks the September 2013 water transfers and all three element sediment values, and reports full-history differences. Add `--require-match` to enforce every numerical tolerance.

### M2 baseline daily results

The following measurements and branch descriptions document the starting point before M3. Current measured differences and event comparisons are in the [roadmap](ROADMAP.md).

Both decks produced 1,095 rows for OFE 1, January 1 of year 1 through December 31 of year 3. Each table cell gives the maximum absolute difference in mm followed by simulation year/Julian day. The flux sums use Rust minus Forest. The 0.00501 mm tolerance allows half the last WAT decimal place and 0.00001 mm for single-precision arithmetic. Scientific-format Q uses the M1 solver tolerance of 0.00005 mm.

| Field | Tolerance (mm) | P1 max (date) | P23 max (date) | P1 flux sum difference (mm) | P23 flux sum difference (mm) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Precipitation | 0.00501 | 1.78e-15 (1/222) | 1.78e-15 (1/296) | +2.03e-14 | +1.71e-14 |
| Runoff | 0.00005 | 0 (all dates) | 0.093447 (3/153) | 0 | −0.156575201 |
| Snow-Water | 0.00501 | 0.005000 (2/349) | 0.00499998 (1/62) | — | — |
| Lateral flow | 0.00501 | 0.00450660 (1/22) | 0.00506836 (3/73) | +0.02101756 | −0.01177374 |
| SoilWaterTotal | 0.00501 | 0.004997 (2/224) | 0.044688 (3/153) | — | — |

P1 remained within tolerance on every date, including both year transitions. Both models produced zero runoff on P1 and positive runoff on the same 99 P23 dates. P23 cumulative Q was 283.157697014 mm in Rust and 283.314272215 mm in Forest. The daily maxima were 15.392068 and 15.39217 mm.

### Event and state differences

- On P23 year 1/day 94, the continuous driver derived five wet hours (18–22) of 0.84 mm each. In this WINTER branch the hourly liquid includes rain added to melt. Residue interception was 0.12851089 mm, effective conductivity was 2.7777778e-8 m/s and suction was 0.015797772 m. The second layer held 3.6064936 mm available water at event entry, compared with 3.60649545 mm in the capture. All 61 endpoints aligned. The maximum interval depth error was 0.00000981 mm. GRNA storm runoff was 0.23941416 mm and QINF returned 0.043804962 mm. The Forest values were 0.239420682 and 0.04380913 mm.
- Three changes resolved early differences. EVAPPM reads the upper-layer stock after hourly infiltration and sums root-zone water independently. IDAT selects its grid from storm duration before rounding the final disaggregation endpoint. In SNOWD a full melt of an unchanged pack sets the ending depth to zero, preventing a floating-point remainder from generating an extra melt hour. For warm rain, the Forest INFILE branch for CLIGEN 5.323 preserves the input peak intensity.
- The first outstanding difference outside tolerance is P23 Q on year 1/day 126, 5.809765 mm versus 5.809712 mm. Storm depths agree within 0.000002 mm before recession. QINF also uses the infiltration rate in the final excess interval, so a difference in that rate survives into daily Q.
- The largest residual is P23 Q on year 3/day 153, 15.205503 mm versus 15.29895 mm. At 9,600 s the storm has supplied 19.26628 mm in both traces. GRNA takes different sides of its 0.1 mm ponding threshold. Cumulative infiltration is then 3.72580 mm in Rust and 3.62579 mm in Forest. The difference propagates into end-of-day soil water. Forest also carries rill width updated by SHEARS (0.16114 m by this event). The continuous hydrology port uses the management width of 0.15 m. Erosion-driven width feedback remains open.

### Translated branches

The run directory supplies the named slope, soil, climate and management files, the empty hourly-mode sentinel, snow parameters and crop-specific Penman–Monteith coefficients. The translated path covers 9003 disturbed soils and the established perennial cropland schedules exercised here. The 395 mm input soil becomes a 400 mm modeled profile through Forest bottom-horizon extension, 200 mm regridding and the split upper tillage layer. Each day advances snowpack depth and density, plant and residue state, interception, event infiltration and recession, and 24 water-balance steps with percolation, evaporation, lateral drainage and root uptake. Both decks set `ksflag=0`, which skips FROSTN and leaves layer ice at zero. Both specify zero biomass production and zero residue decomposition rate. Standing residue still transfers to the surface pool. Other crop operations, dynamic soil frost, multi-OFE routing and erosion are outside the verified path.

## P23 event replay

For the single-event comparison, run `python3 tools/replay_event.py` from this checkout. Use `cargo run --release --locked -- event` to inspect all 61 interval endpoints. The liquid column accumulates melt reaching the soil after interception. All three depth columns use metres. The final two values use millimetres.

P23, OFE 1, year 1, day 94 receives 4.20 mm precipitation. The openWEPP adapter reads that day from the original climate deck. Forest DISAG selects the captured winter melt distribution for infiltration. Five equal melt hours produce a constant intensity. IDAT subtracts residue interception and IRS enters GRNA because the melt intensity exceeds effective conductivity. Depression storage clamps to zero. NEWTON solves the ponded intervals. REID accumulates the positive excess duration and With the corrected GRNA continued-ponding test, QINF reduces 0.438419163 mm of storm runoff to 0.200532362 mm of daily runoff. The original Forest capture at `b96bfced` gave 0.239420682 and 0.04380913 mm, respectively.

The comparator checks interval times to 0.0001 s and each depth to 0.00005 mm, allowing several 1e-8 m NEWTON bracket widths for default REAL arithmetic. It reads the interval and daily references separately from the entering operands in `examples/p23-day94/state.rs`.

To regenerate the reference, run `bash tools/capture_p23.sh /path/to/wepp-forest /tmp/p23-capture` with a new destination. The script rebuilds the historical capture at `b96bfced`, compares its day-94 WAT row with the dated hillslope executable, and then supplies its exact forcing grid, soil operands and routing coefficients to the native event routines at `0b04bc201`. The new reference CSVs are in `corrected/` under the scratch directory. The complete run uses `tests/fixtures/delicate_game_pw0/runs/p23.run`. The Rust fixture retains its climate header and April 4 record.

## Imported modules

| Source | Bring across | Reason |
| --- | --- | --- |
| openWEPP input-contract and management-schema | Both crates are vendored. The CLI exercises the slope, climate, soil and management readers. The remaining readers, including HBP and watershed inputs, compile with them. | Real decks already encode version quirks. Keeping the parsers together saves redoing that work. |
| openWEPP climate-runtime-adapter | Vendored and wired. It converts CLIGEN records into daily forcing, including the intensity correction, time grid and storm disaggregation. | This is working model code with a narrow interface. The rainfall intervals are the natural input to the next storm routine. |
| openWEPP hydrology and routing | Extract substantial numerical sections when their operands match. Start with disturbed-soil effective conductivity in `hydrology/support_helpers_mod/ksatadj.rs`. Later candidates include the sediment fall-velocity interpolation and detachment code in `lib_mod/kernel/routing/01_ws22_ws23_ws26_detachment.rs`. | These routines already name their inputs and units. Their enclosing implementations also depend on phase classes, symbol registries and diagnostics that the caller here can avoid. |
| openWEPP ecohydrology, outputs and governance | Defer the alternative snow physics, native Parquet schema, restart framework, assurance crates, ADRs and package promotion rules. Use archived-main implementations as additional donors. | They answer other questions. The first comparison needs the same physics, inputs and observable quantities as WEPP Forest. |
| Bun’s rewrite | Translate in broad batches, keep recognizable routine names and call order, use compiler errors to connect the pieces, then run existing cases to find discrepancies. | Bun reached a working executable before tackling suite-wide differences. A stub that returns zero can compile and silently turn a wet hillslope into a dry one. Surface missing calls explicitly. |

The audited openWEPP default branch is the ecohydrology reset. Its own plan distinguishes active baseline qualification from the later work preserved on archived main. The input and management crates retain the donor parsers. The climate adapter also exposes the Forest peak-intensity policy and REAL-width event disaggregation. The continuous driver adapts the donor hourly solar geometry and winter forcing helpers from `runtime_inputs/06_simimpl28_hourly_forcing.rs`. License and attribution travel with them under `third_party/openwepp`. [openWEPP source](https://github.com/rogerlew/openWEPP/tree/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/crates) · [Reset and archive history](https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/docs/specifications/ecohydrology-incremental-delivery.md) · [Bun rewrite](https://bun.com/blog/bun-in-rust) · [Bun implementation PR](https://github.com/oven-sh/bun/pull/30412)

## Roadmap

The continuous driver generates the entering state for P23. Remaining runoff differences and subsequent multi-OFE and erosion work are tracked in the roadmap. [Translation roadmap](ROADMAP.md)

The historical event inputs are pinned to Forest at `b96bfced25b7388e930100693f5549df93375a99`. Its `newton.for` uses bracket expansion and bisection despite its historical name. The Rust solver preserves the numerical branches and omits the optional Fortran warning-file probe. [Forest source](https://github.com/wepp-in-the-woods/wepp-forest/tree/b96bfced25b7388e930100693f5549df93375a99/src)

## Compare with the running Fortran model

On Linux x86-64, point the helper at a WEPP Forest clone containing the pinned commit and give it a new output directory.

```sh
python3 tools/replay_p1.py ../wepp-forest /tmp/wepp-rs-p1-first-run
```

This runs the pinned release binary `wepp_261207_hill` (SHA-256 `3679bc0e6b9d33338d1e6f7ca3cc6799e6f3c4f41692b4c922874fda961e2ef7`) on the same four inputs with the original run control and side files. It joins Rust forcing to the legacy WAT rows in calendar order and checks precipitation at WAT's printed precision (0.01 mm). The initial replay matched all 1,095 dates. The helper retains both outputs, including the legacy runoff, soil-water and erosion files for subsequent translations. Storm duration and peak intensity currently have Rust output only.
## M4 channel outlet replay

Run all four producer/consumer combinations on both three-year decks from a new destination.

```sh
python3 tools/replay_m4.py ../wepp-forest /tmp/wepp-m4-results
```

For an all-Rust run directly from the pinned input files in a Forest checkout, use

```sh
python3 tools/run_m4.py --case sediment ../wepp-forest /tmp/wepp-m4-rust-p23
```

Use `--case baseline` for P1/P2/P3. To run an already assembled deck, supply a directory containing the original `p1.run`, `p2.run`, `p3.run`, `pw0.run`, their named inputs and the five side files. For example, after assembling the P23 deck, run

```sh
python3 tools/run_m4.py /tmp/wepp-m4-results/sediment/runs /tmp/wepp-m4-rust
```

The command builds with Cargo, copies only the inputs into a new directory, simulates three hillslopes, and routes their passes. The individual commands are `wepp-forest-rs write-pass p3.run.toml 3 > ../output/H3.hbp` and `wepp-forest-rs watershed pw0.run.toml NEW_OUTPUT_DIR`. The binary writes zlib blocks with 366 slots per year, schema 2.1 for hourly runs and 2.0 for daily runs. The router reads physical dates, orders the left, right and top hills by the structure file, and writes daily channel water balance, timestep discharge and `water_events.csv`. The CSV contains unrounded outlet volume, peak and sediment, plus inlet sediment and channel exchange. Water volumes are in m³, flow rates in m³/s and sediment masses in kg.

The watershed command defaults to Forest's point-sampled source reconstruction. Add `--interval-average` to select Forest's `mofapp=2` calculation. It integrates shaped hillslope runoff over each 600-second interval, splits at the peak, and clips the recession at the event end. The MC4 lateral update uses the resulting interval mean directly. This option can be combined with `--forest-sources`.

The watershed and pass-boundary commands recognize the hourly and SRC3 layouts from Forest and Rust automatically, including older Rust files. Use `--forest-sources` on read only for an unrecognized producer that writes SRC3. Both modes accept 2.0 files. Hourly events carry equivalent duration and positive deposition magnitude. SRC3 uses storm duration and signed deposition. Reporting requires a wepppyo3 build with commit `488137c` or later.

The reference directories are `baseline` and `sediment`. Each additional directory ends in the producer and consumer names. All eight runs produced 1,095 daily balances and 1,095 outlet events. Sums below use daily outflows rounded to the channel file's precision.

| Hillslope → watershed | P1/P2/P3 outflow (m³) | P23 in slot 3 outflow (m³) | P23 year 3/day 153 volume (m³) | Peak (m³/s) | Sediment (kg) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Forest → Forest | 58,182.34 | 49,313.32 | 170.69 | 0.03587 | 1,102.57 |
| Rust → Forest | 58,182.33 | 49,313.30 | 170.69 | 0.03585 | 1,102.44 |
| Forest → Rust | 58,210.65 | 49,342.03 | 172.517 | 0.035985 | 1,102.573 |
| Rust → Rust | 58,210.65 | 49,342.05 | 172.516 | 0.035963 | 1,102.438 |

The peak upstream runon residual with Rust passes is 0.000344 m³ on baseline and 0.002631 m³ on P23. In the dated Forest watershed both pass producers give the same printed peak times and timestep keys.

### M5 channel freeze and thaw

The fallow channel uses format 7778 and `ksflag=1`. SOIL/INFPAR reads yesterday’s coarse-layer liquid and fine-layer ice before WINTER advances the current weather. The Rust column exchanges liquid between the water balance and fine cells, freezes from the surface, and thaws from the upper and lower fronts. FRSOIL weights fine-cell conductivities by thickness. INFPAR uses vertical conductivity through the upper two frozen-affected layers. WSHIRS/TRNLOS supplies the resulting loss to the 600 s router. The same column persists through both year transitions.

Run `python3 tools/replay_m4.py ../wepp-forest NEW_DIR` to rebuild both reference watersheds and test the freeze and thaw. Each Rust routing lane saves `frost.trace`. Set `WEPP_CHANNEL_FROST_TRACE=1` on the watershed CLI for the same stderr records. INFPAR records contain year, Julian day, upper-layer frozen thickness and available frozen water (m), incoming and updated Ks (m/s), suction (m), and available liquid in the first two layers (m). END records give year, day and total profile ice (mm).

| P23 year 1 observation | Forest release | Rust with Forest passes |
| --- | ---: | ---: |
| Day 2 entering upper-layer frozen thickness (m) | 0.0143533833 | 0.0143533828 |
| Day 2 entering upper-layer frozen water (m) | 0.00270682015 | 0.00270682026 |
| Day 2 incoming Ks (m/s) | 5.96046235e-8 | 5.960435e-8 |
| Day 2 updated Ks, carried to day 3 (m/s) | 1.33399614e-9 | 1.333992e-9 |
| Ending profile ice on days 1, 2, 60, 61 (mm) | 4.15, 6.92, 28.38, 0.00 | 4.15, 6.92, 27.58, 0.00 |

The release values at INFPAR and TRNLOS came from debugger probes of the pinned executable. Both engines print 1,764.82 m³ outflow and 35.96 m³ storage on P23 day 1. On day 2 they print 1,797.38 m³ inflow, 2.48 m³ loss, 1,794.46 m³ outflow and 36.24 m³ storage. Discharge rises from 0.0207 m³/s at 1,800 s to 0.0208 at 2,400 s. Baseline day 2 has the same conductivity and loss, with 2,182.46 m³ outflow and 39.55 m³ storage.

### M5 channel recession

The Rust fallow channel advances DECOMP/COVCAL residue cover and calls the shared FRCFAC/RDAT friction calculation. On P23 year 1/day 28, the release probe reads 0.020 m current and initial roughness, approximately 0.00003366 rill and interrill cover, 0.15 m rill width and 1 m spacing. Both engines now compute `ealpha=0.38731882`. The earlier Rust path used bare-rill friction over the full surface and gave 1.18702.

The first recession event has 524.72 m³ inflow. The pinned gdb probe at QINF reads exponent 1.5, length 894 m, Ks 1.87596011e-12 m/s, wet duration 15,401.418 s and combined runoff depth 0.838477373 m. GRNA's 58 forcing points become 59 endpoints after ponding insertions. REID retains index 59 as the last wet endpoint. RDAT decrements its routing count to 58. WSHIRS then passes `f(57)` from 27,600–28,200 s, an interval with zero excess. The documented QINF operand is `f(nstemp-1)`, or `f(58)` from 28,200–28,800 s. GRNA computes these rates from consecutive cumulative infiltration depths **before** adjusting the final cumulative depth for depression storage. The sentinel `f(ntemp)=0` is outside the selected interval.

Rust already selected the final wet interval, but its terminal rate was 6.87e-11 m/s. In both old solvers, single-precision cancellation in the Green-Ampt residual distorted successive shallow depth increments. The first ponding insertion in Rust was at 1.094388 s versus 1.094398 s in Forest, with slightly different entering suction. At 3,600–4,200 s the release even calculated decreasing cumulative infiltration. Both corrected solvers evaluate the integrated equation in double precision before returning single-precision depths. The native and Rust rate tests bound the mean over each interval by the Green-Ampt capacities at its endpoints.

| P23 day 28, Forest passes | Terminal rate (m/s) | Loss (m³) | Outflow (m³) | Ending storage (m³) |
| --- | ---: | ---: | ---: | ---: |
| Dated Forest release | 1.24312251e-7 | 1.63 | 523.75 | 15.50 |
| Forest endpoint fix alone | 6.01479153e-12 | 0.00 | 525.35 | 15.52 |
| Validated Forest candidate | 4.33647077e-11 | 0.01 | 525.34 | 15.52 |
| Rust | 4.3364708e-11 | 0.01 | 525.34 | 15.52 |

Forest commit `d7bf5c801` fixes the WSHIRS index. Candidate `2219599fb303ab9989894899cf9b039b26dec07e` adds the precision fix and serves as the day-28 regression reference. The eight-run release comparison remains pinned to `b96bfced`. Supplying the candidate binary also runs four candidate simulations using the same pass files as each Rust routing lane. The Forest incident package contains the standalone rate test, native endpoint assertion, before/after evidence and candidate build commands under `docs/ablation/channel-qinf-endpoint`.

| Three-year comparison with Forest passes | P1/P2/P3 | P1/P2/P23 |
| --- | ---: | ---: |
| Dated release / corrected Forest outflow sum (m³) | 58,182.34 / 58,182.28 | 49,313.32 / 49,319.66 |
| Rust excess against release, before → after (m³) | 30.39 → 28.31 | 46.53 → 28.71 |
| Maximum daily loss / outflow / storage error against release (m³) | 5.54 / 5.32 / 0.28 | 6.18 / 5.90 / 0.44 |
| Missing / extra discharge keys against release, before → after | 2,717 / 5,148 → 2,002 / 5,148 | 1,144 / 4,290 → 1,144 / 4,576 |
| Missing / extra discharge keys against candidate | 2,002 / 5,148 | 858 / 4,862 |
| Dates with improved / worsened loss error against release | 86 / 36 | 72 / 24 |
| Dates with improved / worsened outflow error against release | 114 / 49 | 81 / 35 |
| Dates with improved / worsened storage error against release | 50 / 26 | 26 / 15 |

All comparisons cover 1,095 daily balances. Improved and worsened counts compare absolute errors at printed precision. On P23 year 1/day 201, loss moved from 1.88 to 3.97 m³ against the release’s 4.44 m³. On year 3/day 241 it moved from 1.38 to 2.85 m³ against 1.92 m³. Rust and the release now first print the same baseline maximum (0.0253 m³/s on year 1/day 2 at 3,000 s) and the same P23 maximum (0.0485 m³/s on year 3/day 164 at 3,000 s).

Against the corrected candidate, the first P23 printed outflow difference is 0.01 m³ on year 1/day 41. Day 61 is the first loss or outflow difference exceeding 0.05 m³. Rust has 1.47 m³ loss and 137.01 m³ outflow against 1.58 and 136.90 m³. Both columns thaw completely. TRNLOS receives 31,932 s in Rust versus 86,400 s in Forest, with matching suction to print precision. On year 3/day 243 both take TRNLOS with 86,400 s and 25.48 m³ runon. Rust’s suction is 0.00695678 m versus 0.000341444 m in the candidate. The old all-Rust loss of 10.87 m³ becomes 10.30 m³. Forest with its own passes gives 4.12 m³ in the dated release and 5.76 m³ in the candidate. These traces locate the discrepancies at the duration and soil-state inputs to transmission loss.

Commands used in this increment, from the Rust checkout. The `rec-before` replay was run at `7b96c21`. Each replay requires a fresh destination.

```sh
python3 -u tools/replay_m4.py ../wepp-forest /tmp/rec-before
cargo build --release --locked
cargo test --workspace --locked
python3 tools/replay_event.py
python3 tools/replay_p1.py ../wepp-forest /tmp/rec-p1
python3 tools/replay_continuous.py ../wepp-forest /tmp/rec-m2
python3 tools/replay_m3.py ../wepp-forest /tmp/rec-m3
python3 -u tools/replay_m4.py ../wepp-forest /tmp/rec-side-by-side --candidate-watershed /tmp/rec-fix-both
python3 tools/run_m4.py --case sediment ../wepp-forest /tmp/rec-p23
python3 tools/outlet_compare.py /tmp/rec-before /tmp/rec-side-by-side /tmp/rec-before >/tmp/rec-changes-release.csv
python3 tools/outlet_compare.py /tmp/rec-before /tmp/rec-side-by-side /tmp/rec-side-by-side/candidate/forest >/tmp/rec-changes-candidate.csv
```

The M4 replay saves QINF operands and TRNLOS inputs in each Rust lane’s `frost.trace`. For standalone diagnostics set `WEPP_CHANNEL_RECESSION_TRACE=1`. The two CSVs list improved, worsened and unchanged dates for each quantity and reference. M1’s maximum interval error was 0.00001934 mm. M3’s P23 maximum daily runoff error against the dated hillslope was 0.0002438 mm.

**Supported channel.** The two decks use element 4, MC4, a 600 s timestep and Forest's default shape override. Water routing uses the parabolic Manning section, interval and exponential hillslope inflows, and carryover of interior discharge across grid changes. Sediment routing distributes the lateral load over ten segments and checks class transport capacity and critical shear. The pinned P23 probe found zero detachment or material deposition in those segments. On year 3/day 153 all five outlet classes exited through case IV. The M5 replays below cover bed detachment, widening and deposition.

### Channel transmission with matched hillslope passes

The control is Rust `214d757`. Both Rust runs and the candidate watershed consume the identical three daily HBP histories from `release/wepp_261207` at Forest `b96bfced`. The second Forest reference is `2219599f` on `fix/channel-qinf-endpoint`, built as `/tmp/rec-fix-both` (SHA-256 `a85d47a2274d64aaa8e57043862095bd16e5161476cc569017f335e9e01d44dc`).

| P23 year/day | Engine | Runon (m³) | Duration (s) | Suction (m) | Loss (m³) | Outflow (m³) | Storage (m³) |
|---|---|---:|---:|---:|---:|---:|---:|
| 1/61 | Rust before | 138.264 | 31,932 | 0.000341444 | 1.47 | 137.01 | 6.10 |
| 1/61 | Rust after | 138.264 | 86,400 | 0.000341444 | 1.57 | 136.91 | 6.10 |
| 1/61 | Forest candidate | 138.264 | 86,400 | 0.000341444 | 1.58 | 136.90 | 6.10 |
| 1/61 | Forest release | 138.264 | | | 1.58 | 136.90 | 6.10 |
| 3/243 | Rust before | 25.477 | 86,400 | 0.006956784 | 10.30 | 15.50 | 0.83 |
| 3/243 | Rust after | 25.477 | 86,400 | 0.000341444 | 5.76 | 19.81 | 1.00 |
| 3/243 | Forest candidate | 25.477 | 86,400 | 0.000341444 | 5.76 | 19.81 | 1.00 |
| 3/243 | Forest release | 25.477 | | | 4.12 | 21.38 | 1.06 |

On day 61 the local 0.7 mm rainfall has a climate duration of 8.87 hours. WSHDRV clears DUR each day. For non-breakpoint climate, STMGET reads STMDUR and WSHCQI runs before WSHIRS/IDAT creates the local time series. WSHRED gives each incoming hillslope zero event duration on day 61. Slow flow supplies the full-day runon. A debugger probe of WSHCQI on day 210 instead measured inlet durations of 0, 0 and 13,788 s. Rust now uses that finite storm duration. Both dates had zero local DUR and irrigation duration at the probe.

The year-3 traced state explains why the same correction also changes suction. Longer infiltration on preceding rain days supplies more liquid to the hourly balance. Rust now sums local input and incoming depth before subtracting runoff depth, as WATBAL_HOURLY does. INFPAR reads the first two liquid stores before WINTER and the day's hourly updates. With the duration repair alone, year 3/day 243 already reaches the saturation clamp, but loss is only 4.51 m³. Three observations account for the remaining difference.

- On day 236 the omission of conductivity under residue gives Ks of 5.960435e-8 m/s versus 5.964576e-8 in the candidate. The resulting 0.0022 mm infiltration difference enters the top layers. The fallow channel now weights bare and covered conductivity by surface cover before applying the saturated-layer limit.
- On day 241 GRNA still has ponded infiltration in the final 72 s, even though depression storage absorbs the excess. QINF needs that interval's infiltration rate. REID counts 4,244.661 s of discharged excess. The candidate rate is 7.34435e-8 m/s. On day 242 the revised Rust top layer holds 0.02179281 m against 0.02179284 m, just below the clamp. On day 243 the stores are 0.02351108 and 0.03229400 m against 0.02351068 and 0.03229400 m. The candidate's raw saturation is 0.379329, above the rock-adjusted pore limit of 0.370777. The 0.99 saturation clamp and wetting-front potential of 0.092089 m give suction of 0.000341444 m.
- On day 133 a flagged surface cell could hold ice with zero resolved front thickness. The old branch stopped thawing it and retained roughly 0.357 mm through summer. FROSTN's 5 mm effective front keeps that cell eligible for the heat calculation. Available thaw energy melts the ice into liquid. On day 243 the extra 0.357 mm of available soil storage across 625.8 m² accounts for about 0.22 m³ of channel water.

Day 2 still reproduces the freeze response and day 28 retains the measured QINF endpoint rate of 4.33647e-11 m/s and the printed loss/outflow/storage of 0.01/525.34/15.52 m³. Both profiles thaw completely on day 61. The remaining printed 0.01 m³ day-61 difference follows a day-60 ending ice difference (27.58 mm Rust, 26.73 mm Forest).

| Deck and pass producer | Three-year outflow (m³), Rust before → after | Candidate (m³) | Release (m³) |
|---|---:|---:|---:|
| Baseline, Forest | 58,210.65 → 58,182.34 | 58,182.28 | 58,182.34 |
| Baseline, Rust | 58,210.65 → 58,182.35 | 58,182.26 | 58,182.33 |
| P23, Forest | 49,342.03 → 49,319.34 | 49,319.66 | 49,313.32 |
| P23, Rust | 49,342.05 → 49,319.33 | 49,319.65 | 49,313.30 |

All twelve watershed runs cover 1,095 daily keys. For either pass producer, Rust baseline timestep coverage changed from 141,092 to 137,660 rows against 137,946 candidate and release rows. P23 changed from 122,645 to 118,355 against 118,641 candidate and 119,213 release rows. Both decks now have 286 missing and zero extra candidate timestep keys. P23 has 858 missing and zero extra release keys. Against the candidate the first daily loss, outflow or storage error exceeding 0.05 m³ is year 1/day 64 on both histories. Loss is 1.46 versus 1.53 m³. Against the release the first such error is the independently corrected day-28 recession on both decks.

With fixed Forest passes, P23 loss error improved on 200 dates and worsened on 10 against the candidate (189 and 20 against the release). Outflow error improved on 257 and worsened on eight against the candidate (241 and 24 against the release). The P23 hillslope producer contributes separate differences. H3 surface volume first differs by over 0.001 m³ on year 1/day 210 (18.033304 Rust, 18.034363 Forest), with a maximum of 0.002631 m³ on day 216. Year 3/day 153 still delivers 1,102.57 kg at the Rust outlet with Forest passes and 1,102.44 kg with Rust passes.

Reproduction from the Rust checkout uses fresh output directories. The before replay is `/tmp/rec-side-by-side` from `214d757`.

```sh
cargo build --release --locked
cargo test --workspace --locked
python3 tools/replay_event.py
python3 tools/replay_p1.py ../wepp-forest /tmp/trans-v-p1
python3 tools/replay_continuous.py ../wepp-forest /tmp/trans-v-m2
python3 tools/replay_m3.py ../wepp-forest /tmp/trans-v-m3
python3 tools/run_m4.py --case sediment ../wepp-forest /tmp/trans-v-p23
python3 -u tools/replay_m4.py ../wepp-forest /tmp/trans-verified --candidate-watershed /tmp/rec-fix-both
python tools/outlet_compare.py /tmp/rec-side-by-side /tmp/trans-verified /tmp/trans-verified >/tmp/trans-v-release.csv
python tools/outlet_compare.py /tmp/rec-side-by-side /tmp/trans-verified /tmp/trans-verified/candidate/forest >/tmp/trans-v-candidate.csv
```

## M5 channel bed detachment

The watershed command routes deep, erodible natural channel beds through ten segments. The P23 sensitivity deck changes critical shear from 19.0 to 0.5 Pa in both channel and soil input. Start with fresh directories. The first command stages both control decks and produces their real passes from the pinned sources. The second copies the P23 inputs and passes, checks the two input substitutions, and runs the sensitivity case from day one. The dated Forest release is the default reference. Supply the candidate on both commands for the corrected comparison.

```bash
python3 tools/replay_m4.py ../wepp-forest /tmp/bed-m5/final --candidate-watershed /tmp/rec-fix-both
python3 tools/replay_m5.py /tmp/bed-m5/final /tmp/bed-m5/final-m5 --candidate-watershed /tmp/rec-fix-both
```

Three-year sums below use the 1,095 daily outlet exports rounded to 0.01 kg before summation. The dated pair comes from Forest `b96bfced`. Candidate `2219599f` consumes identical Forest hillslope passes.

| Deck and pass producer | Rust outlet (kg) | Dated Forest (kg, Forest passes) | Candidate (kg, Forest passes) |
| --- | ---: | ---: | ---: |
| Baseline, Forest passes | 0.00 | 0.00 | 0.00 |
| P23 control, Forest passes | 9,596.62 | 9,596.61 | 9,596.62 |
| P23 low shear, Forest passes | 10,054.83 | 10,054.82 | 10,054.83 |
| P23 low shear, Rust passes | 10,055.36 | | |

All daily keys match. Baseline and control match the candidate on every printed sediment value. In the eroding same-pass lane, eight daily masses differ from the candidate by 0.01 kg. The first largest difference is year 1/day 45 at 2.87 versus 2.86 kg. Five of the eight differences cross the printed zero threshold (1/352, 2/25, 2/89, 3/327 and 3/328). Against the dated release, 31 masses differ and the largest discrepancy is 0.02 kg, first on 1/201 at 43.04 versus 43.02 kg. With Rust passes the largest candidate difference is 0.71 kg on 2/242.

On day 1 the hillslopes deliver zero sediment. Rust and candidate export 13.73 kg at 1,764.82 m³ and export 13.91 kg the next day. A scratch candidate CHNRT probe at the first lower endpoint (Fortran index 2) measured 0.0721450 ft³/s, 0.100964 lb/ft² effective shear, 0.0105 lb/ft² critical shear and 0.406681 ft flow and erodible width. The upstream and lateral loads were zero for all five classes. Lower capacities in lb/s/ft were 0.070598, 0.050220, 0.122425, 0.039902 and 0.012923. CASE12 selected case 2 at the first endpoint. The next nine selected CASE34 case 4. DETACH integrates the upstream and downstream class detachment rates over each segment. DCAP reduces remaining floor depth using twice the runoff duration and the fraction of that interval above critical shear. Set `WEPP_CHANNEL_SEDIMENT_TRACE=1` when running the watershed command to see the operands by event, segment and particle class.

With Forest passes on 3/153, Rust receives 1,102.566 kg from hillslopes, entrains 1.192 kg from the bed and exports 1,103.765 kg after Forest's flux and concentration conversions. The candidate prints 1,103.77 kg at 172.51 m³ and the release prints 1,103.75 kg at 170.69 m³. Rust passes produce 1,103.63 kg. Cumulative Rust bed detachment is 458.37 kg in both pass lanes. The low-shear deck produces byte-identical Rust daily and timestep water files to its respective control.

The deep control covers incision and transport below capacity. The low-gradient replay below exercises deposition and the within-segment return to detachment.

The validation run used the following commands from the Rust checkout, followed by the two replay commands at the start of this section.

```bash
cargo build --release --locked
cargo test --workspace --locked
python3 tools/replay_event.py
python3 tools/replay_p1.py ../wepp-forest /tmp/bed-m5/p1
python3 tools/replay_continuous.py ../wepp-forest /tmp/bed-m5/continuous
python3 tools/replay_m3.py ../wepp-forest /tmp/bed-m5/m3
python3 tools/run_m4.py --case sediment ../wepp-forest /tmp/bed-m5/p23-final
```

### CASE34 III in the fractious-injustice watershed

The archived 145-hillslope, 63-channel project reaches CASE34 III over its original 1986–2024 climate history. On July 19, 1992 the dated Forest release reached outlet segment 10 of channel 11 (element 156). All five upper rates and lateral supplies were zero. The first four classes retained a flux of 2.75061e−31 lb/s per class. The fifth reached zero capacity at the lower endpoint, 475.41687 ft from the origin.

On February 18, 1995 all five classes deposited in the last segment of element 147. The release supplied 45.8696463 lb/s from upstream and 2.41136136 lb/s laterally. The accepted flux was 42.63242538 lb/s. The 4,837.44 s effective duration gives 27,324.69 lb of net deposition. With the native segment operands, Rust reproduces the five onset stations and the accepted rates at Forest REAL precision.

Native traces with dated passes recorded 102 CASE34 III segments on 20 dates in the dated release and 103 on 21 dates in candidate `2219599f`. Each reference reached eight interior segments. Across the 1,025 class evaluations in the two traces, the Rust equations reproduced every defined onset station, lower flux and lower exchange rate at native precision. The alternate onset equation for five positive upper detachment rates with all upper loads equal to capacity has an analytical regression. It awaits an original-deck observation.

#### Frozen-soil correction at `47a8a6b49ffdc17a127ba66fa21f9d82c23fa2d1`

Across all 145 hills, the pass-boundary totals were approximately 10,326,684 kg for Rust and 10,179,934 kg for dated Forest, summed from per-hill values at their reported precision. The largest signed differences (Rust minus Forest) were −129,560 kg on hill 143, +113,540 kg on hill 140 and +73,482 kg on hill 2.

All four same-pass comparisons covered 14,245 dates from January 1, 1986 through December 31, 2024. The last three columns sum daily outlet exports rounded to 0.01 kg.

| Hillslope passes | Rust raw (kg) | Rust printed (kg) | Dated Forest printed (kg) | Candidate Forest printed (kg) |
| --- | ---: | ---: | ---: | ---: |
| Rust | 6,819,527.992 | 6,819,527.94 | 6,820,046.48 | 6,820,047.07 |
| Dated Forest | 6,673,874.154 | 6,673,874.11 | 6,673,843.87 | 6,673,848.35 |

On Rust passes, the largest daily sediment difference against Forest candidate `2219599f` occurred on January 10, 1995. Rust exported 981,574.60 kg and the candidate exported 982,127.00 kg. The joint report is archived locally at `/workdir/m5-fractious-joint-checked/result.json`.

#### Historical replay before the frozen-soil correction

All four same-pass comparisons cover 14,245 daily outlet keys from January 1, 1986 through December 31, 2024. The table gives the sum of unrounded daily outlet exports and the sum after daily rounding to 0.01 kg. Native unrounded masses use SEDOUT's ordered sum of the five REAL class loads and its 0.4536 kg/lb conversion.

| Hillslope passes | Watershed | Raw export (kg) | Sum of daily rounded exports (kg) | Positive export dates at printed precision |
| --- | --- | ---: | ---: | ---: |
| Dated Forest | Dated Forest | 6,673,843.930 | 6,673,843.87 | 173 |
| Dated Forest | Candidate Forest | 6,673,848.345 | 6,673,848.35 | 173 |
| Dated Forest | Rust | 6,673,874.154 | 6,673,874.11 | 173 |
| Rust | Dated Forest | 21,284,370.709 | 21,284,370.69 | 168 |
| Rust | Candidate Forest | 21,284,385.740 | 21,284,385.70 | 168 |
| Rust | Rust | 21,284,613.319 | 21,284,613.21 | 168 |

All three watersheds agree on which dates have positive printed exports for each pass producer. With dated passes the largest positive Rust daily differences were +10.83 kg against the release and +9.21 kg against the candidate on January 10, 1995. The corresponding daily exports were 979,653.21, 979,642.38 and 979,644.00 kg in Rust, release and candidate order. The largest negative differences were −1.89 kg on January 10, 1999 against the release and −1.59 kg on February 15, 1997 against the candidate. With Rust passes the largest positive difference was +54.11 kg on March 2, 2001 against both references (122,948.93 versus 122,894.82 kg). The largest negative differences were −13.77 and −13.71 kg respectively on March 6, 1989.

At outlet element 208, Rust accumulated 3,106.565 kg entrainment and 22.654 kg deposition with dated passes. The release accumulated 3,107.091 and 24.630 kg, and the candidate 3,105.807 and 22.046 kg. With Rust passes the corresponding pairs were 3,039.523 and 6,594.513 kg in Rust, 3,039.416 and 6,595.082 kg in the release, and 3,038.652 and 6,595.418 kg in the candidate. Rust separates positive and negative class exchange in each segment. Forest first sums the signed exchange across classes, then adds the segment total to entrainment or deposition.

The largest daily water-volume differences occurred on December 27, 2023. With dated passes Rust routed 238.71 m³ and both references routed 203.30 m³. With Rust passes the corresponding volumes were 236.07 and 200.57 m³. The sums of signed printed daily water balances were −53.45, −53.80 and −53.70 m³ with dated passes, and −61.13, −60.99 and −61.40 m³ with Rust passes, in Rust, release and candidate order.

### P23 shallow floor and widening

Run these commands from the Rust checkout with fresh output directories. The M4 replay generates the three HBP files for each pass producer and checks the below-critical controls. The M5 replay runs the deep low-shear control and then changes only the channel floor depth from 900 to 0.003 m. Side depth stays at 0.00010 m. Omit the candidate option on both commands for a dated-release-only comparison.

```bash
cargo build --release --locked
cargo test --workspace --locked
python3 tools/replay_m4.py ../wepp-forest /tmp/channel-floor/m4 --candidate-watershed /tmp/rec-fix-both
python3 tools/replay_m5.py /tmp/channel-floor/m4 /tmp/channel-floor/final --shallow --candidate-watershed /tmp/rec-fix-both
```

CHNRT carries the upper inlet geometry and each lower endpoint across events. The ten-segment loop carries the accepted lower flux and class rates to the next segment. DCAP cuts off remaining floor depth below 0.005 ft. When the potential incision consumes the available floor within an event, only the remaining exposure above critical shear drives widening. After exhaustion, HYDCHN uses the rectangular bottom for flow and DCAP uses the erodible width for side shear and the area removed. The replay checks the following candidate probe values against the Rust entry trace (feet, Forest endpoint indices).

| Year 1 day | Endpoint | Remaining depth | Erodible width |
| ---: | ---: | ---: | ---: |
| 14 | 11 | 0.00527015 | |
| 15 | 2 | 0.00805839 | |
| 15 | 6 | 0.00619224 | |
| 15 | 11 | 0 | 0.807677 |
| 16 | 11 | 0 | 0.807956 |

| Shallow pass producer | Raw Rust export (kg, six decimals) | Sum of daily exports rounded to 0.01 kg | Entrained (kg, six decimals) |
| --- | ---: | ---: | ---: |
| Forest | 9792.158270 | 9792.14 | 195.559824 |
| Rust | 9792.719823 | 9792.68 | 195.559825 |

With Forest passes, all 1,095 Rust exports agree with both references to 0.01 kg. Day 1 stays at 13.73 kg and day 14 stays at 8.66 kg. Day 15 is the first printed change, from 8.34 to 7.58 kg. Day 16 exports 5.96 kg. Year 3/day 153 falls from 1,103.77 to 1,102.57 kg, including 0.000533 kg of newly entrained material. Both Forest loss reports print 65.2 kg mean annual channel soil loss. The two Forest builds produce different hydrographs, and each preserves its own printed daily outlet volumes and peaks across the depth change. Both Rust water files match their respective deep control byte for byte.

With Rust passes, year 3/day 153 exports 1,102.44 kg. Twelve daily masses differ from each Forest reference. The largest difference is year 2/day 242 at 40.21 versus 39.50 kg. All positive-export dates agree. Each shallow Rust lane saves its daily comparison CSVs, unrounded event exports and segment trace. The fixture exercises transport below capacity throughout the transition.

### Low-gradient P23 channel deposition at `f67ef2d`

The low-gradient replay stages a fresh deep, 0.5 Pa deck for each executable and pass producer. It sets the ten slope ordinates to 0.0010. The dated Forest release is the default reference. The candidate option adds the corrected watershed build using the same three Forest HBP files. The Rust lanes run the normal `watershed` command for all 1,095 dates.

```bash
cargo build --release --locked
cargo test --workspace --locked
out=/tmp/deposition-dec09/verified
python3 tools/replay_event.py
python3 tools/replay_p1.py ../wepp-forest "$out/p1"
python3 tools/replay_continuous.py ../wepp-forest "$out/continuous"
python3 tools/replay_m3.py ../wepp-forest "$out/m3"
python3 tools/replay_m4.py ../wepp-forest "$out/m4" --candidate-watershed /tmp/rec-fix-both
python3 tools/replay_m5.py "$out/m4" "$out/floor" --shallow --candidate-watershed /tmp/rec-fix-both
python3 tools/replay_m5.py "$out/m4" "$out/flat" --deposition --candidate-watershed /tmp/rec-fix-both
```

| Watershed and passes | Day 138 volume (m³) | Day 138 export (kg) | Raw export (kg) | Sum of daily rounded exports (kg) | Gross detachment (kg) | Gross deposition (kg) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Dated Forest, Forest passes | 97.27 | 86.98 | | 1734.83 | | |
| Corrected Forest, Forest passes | 97.61 | 87.34 | | 1750.68 | | |
| Rust, Forest passes | 97.6094 | 86.67 | 1741.055374 | 1741.05 | 14.880736 | 7870.424619 |
| Rust, Rust passes | 97.6086 | 86.67 | 1741.174256 | 1741.16 | 14.882175 | 7870.868593 |

On year 1/day 138 the upper endpoint carries zero sediment in all five classes. The 532.422 kg hillslope delivery enters laterally. The table gives the first segment operands with Rust water and identical Forest passes. Flux is in lb/s, lateral supply in lb/s/ft and settling velocity in ft/s. The first lower endpoint is 293.3214 ft from the inlet. All five upper capacities are zero.

| Class | Lateral supply | Settling velocity | First lower capacity | First lower flux | Outlet flux |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 1.12427e-6 | 1.14406e-5 | 0.000329772 | 0.000329772 | 0.003297715 |
| 2 | 4.96134e-6 | 0.000294954 | 0.000212095 | 0.000622811 | 0.006940184 |
| 3 | 7.78339e-6 | 0.00140408 | 0.000529987 | 0.000694616 | 0.010435900 |
| 4 | 1.62021e-5 | 0.0636730 | 0.000112247 | 0.000122828 | 0.005419512 |
| 5 | 2.68250e-5 | 0.0812372 | 2.45280e-9 | 0.000014072 | 0.001074135 |

The CASE12 class update follows openWEPP `ce22bcd`, `02_ws20_segment_routing.rs`, with the CHNRT endpoint order. Each lower endpoint inherits the preceding segment's accepted flux, capacity and signed exchange rate. For case I the lower flux includes the suspended load above transport capacity. For case II each class receives lateral supply after its deposition ends. Detachment resumes over the distance downstream of the last class transition. The replay checks all ten day-138 segments and the first and last class fluxes. It also checks year 1/day 201, when the last class stops depositing at 2645.36 ft and leaves 287.86 ft for detachment. CASE34 case IV uses the trapezoidal integral of the two endpoint rates. Candidate debugger breakpoints recorded zero entries to case III, ENDDET or the capacity-limited DETACH iteration in this fixture.

Gross rates sum positive and negative class mass changes separately, accounting for lateral supply before converting to kg. On day 138 the Rust class balance gives 446.135 kg deposited and 0.382 kg gained. The outlet uses Forest's original flux-to-concentration conversion factors. The replay retains per-segment traces, daily water and mass, and daily differences from both references.

With identical passes the candidate's first lower discharge on day 138 is 0.050874 ft³/s against Rust's 0.049017 ft³/s. Setting the candidate CHNRT peak and duration to the Rust values in a debugger reproduces all five Rust outlet fluxes within 3e-9 lb/s. On year 3/day 164, FRICHN gives a first-segment friction slope of 0.00082155 at the Rust peak. This selects a 2.2967 ft wide section. Using the bed slope there selected a 0.5626 ft wide section. The critical-outlet friction calculation reproduces the matched-water candidate export of 155.98915 kg. The candidate with its own water prints 156.65 kg.

The largest same-pass difference from the release is year 2/day 240 at 47.74 versus 41.83 kg and 59.27 versus 53.34 m³. Against the candidate it is year 2/day 219 at 147.79 versus 149.27 kg, with peaks of 0.02606 versus 0.02766 m³/s. The Rust-pass lane has the same two worst dates and printed masses. The largest absolute volume differences are 5.93 m³ against the release on 2/240 and 0.33 m³ against the candidate on 3/327.

The same debugger check on those two dates isolates the water-routing contribution. At entry to CHNRT, set `peakot(4)` to the Rust daily peak and `rundur(4)` to Rust volume divided by peak. Read the five outlet fluxes `gstl(1:5)` after segment ten. Converting their sum with Rust volume and Forest's concentration factors gives 47.73883 kg for the release on 2/240 and 147.78547 kg for the candidate on 2/219. Both are within 0.00003 kg of the Rust watershed exports.

### Fixed-parameter routing width

The historical measurements below used the earlier Forest wave-speed formula. The corrected parabolic routing uses the focal height in the wetted-perimeter derivative and the water-surface width in `dQ/dA`. On Fractious-injustice element 146, January 1, 1986, this changes wave speed from 0.147919 to 0.136467 m/s. Both engines reproduced the independent Manning derivative. Across 14,245 matched outlet dates with identical hillslope inputs, the summed absolute daily volume difference changed from 82.21 to 81.42 m³. The corresponding sediment difference increased from 27.97 to 576.14 kg. On January 10, 1995 Forest exported 981,360.88 kg and Rust exported 980,803.85 kg at the same printed peak of 6.92 m³/s. [Forest work package](https://github.com/wepp-in-the-woods/wepp-forest/blob/710bda6dd7cf92a0f56b0f75508936fe921dc932/docs/work-packages/20261210_parabolic_wave_speed/package.md)

The subsequent CASE12 correction follows Forest `3e2f2bf3a`. A sediment class entering below capacity carries its incoming and lateral load until it reaches capacity or DETACH takes over. In the 1986–2024 Fractious-injustice replay, with the same 145 Forest hillslope passes, the Rust port reduced the sum of absolute daily outlet sediment differences against that corrected Forest version from 1,782.67 to 23.63 kg. The largest remaining difference was on January 10, 1995, at 980,572.07 kg in Rust and 980,566.62 kg in Forest. The Rust water balance and peak reports reproduced their pre-port bytes on all 14,245 dates. [Forest field reproduction](https://github.com/wepp-in-the-woods/wepp-forest/blob/3e2f2bf3a/docs/work-packages/20261210_lateral_case12_mass/package.md)

For the parabolic reach, area is `(8/3) y sqrt(y f)` and its derivative with respect to depth is the water-surface width `B = 4 sqrt(y f)`. The deck width of 0.7 m determines the focal height of 1.749125 m. The reference discharge determines depth and hence the width used for both celerity and `cx = (1 − qref/(B ck slope dx))/2`. One set of coefficients routes all 144 steps that day. The fixed MC calculation in openWEPP `ce22bcd`, `kernel/diagnostics.rs::compute_muskingum_cunge_state`, uses conductivity and event duration. Forest WSHCHR provides the spatial discretization and recurrence for this deck.

| Forest-pass event | qref (m³/s) | depth / width (m) | ck (m/s) | segments / dx (m) | cx | c0 (1/s) | c1 / c2 / c3 | first peak (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| 1/138 | 0.00764914 | 0.074610 / 1.44500 | 0.155484 | 9 / 99.3333 | 0.328631 | 0.000685951 | 0.123539 / 0.699603 / 0.176858 | 6000 |
| 2/219 | 0.01634307 | 0.106015 / 1.72248 | 0.193546 | 7 / 127.7143 | 0.308077 | 0.000660872 | 0.127826 / 0.665220 / 0.206954 | 5400 |

The candidate MANN writes the width during each Newton iteration. On a cache hit within 1e-6 m³/s it restores depth alone. A breakpoint at `mann.for:149` recorded 165 hits from the low-gradient WSHCHR reference-depth call. On 1/207 the caller still held 0.7 m at a cached depth of 0.001228326 m. Rust derives width from its converged depth on every call. At zero reference flow it returns zero depth and bypasses the width division. A live grid retains its previous reference for recession. Interior discharge, outlet and storage carry forward across grid changes. On 3/104 the dry grid had zero celerity and 101 segments. On 3/105 a reference flow of 9.387435e-6 m³/s gave 0.307352 m width and 69 segments. The dry-to-pulse unit regression checks the 1,500 s inflow, the three-segment grid at 1.08744 m width, the 3,000 s peak and integrated volume.

| Low-gradient watershed / passes | 1/138 peak (m³/s) / export (kg) | 2/219 peak (m³/s) / export (kg) | Raw three-year export (kg) | Sum at daily print precision (kg) |
| --- | --- | --- | ---: | ---: |
| Dated Forest / Forest | 0.01435 / 86.98 | 0.02765 / 149.20 | 1734.828562 | 1734.83 |
| Corrected Forest / Forest | 0.01440 / 87.34 | 0.02766 / 149.27 | 1750.674991 | 1750.68 |
| Rust / Forest | 0.014403712 / 87.343911 | 0.027657442 / 149.271694 | 1750.679716 | 1750.69 |
| Rust / Rust | 0.014403591 / 87.343085 | 0.027657516 / 149.272385 | 1750.800877 | 1750.81 |

Forest raw totals come from the five `tgsd` classes at `sedout.for:530`, summed for element 4 and converted with 0.4536 kg/lb. All 1,095 values round to the corresponding EBE values. With Forest passes the two candidate residuals are 56.73 versus 56.71 kg on 2/88 and 162.22 versus 162.23 kg on 3/153. The corresponding volumes are 79.705 versus 79.45 m³ and 168.373 versus 168.39 m³. With Rust passes three printed masses differ, with the largest difference on 2/242 at 26.72 versus 26.59 kg. Against the release both producers differ on 21 printed masses, with the largest difference on 2/240 at 47.89 versus 41.83 kg.

All daily keys match for water and sediment. Each Rust low-gradient timestep file contains 118,498 unique keys across 821 full days and 274 single-row days. Against the candidate Rust emits full 600 s grids on 1/242 and 1/246 where Forest prints only the daily row. The reverse occurs on 2/289 and 2/290, giving 286 missing and 286 extra keys. Against the release the counts are 572 missing and 429 extra. Counting the earliest maximum at native print precision, the Rust lanes differ from the candidate on 100 and 99 daily peak times and from the release on 116 and 117. All four runs agree on the two diagnostic peak times. For both producers the largest printed timestep discharge differences are 0.00004 m³/s against the candidate and 0.00097 m³/s against the release. The largest daily volume differences are 0.33 and 5.93 m³ respectively. The largest absolute printed daily water balance is 1.90 m³ in all four runs.

The sediment regression uses independent candidate CASE12 endpoint probes at the new operating points. On 1/138 class-wise integration gives 445.454879 kg deposited and 0.373709 kg gained. The regression checks the first and final five-class fluxes through all ten segments. On 1/201 the last transition is at 2644.68042 ft. The 3/164 FRICHN check gives 156.65 kg. For the steeper deep and shallow controls, changing width moves daily peaks by at most 0.00002951 m³/s and daily volumes by at most 0.0006 m³. The deep daily-rounded totals remain 10054.83 and 10055.36 kg, and the shallow totals remain 9792.14 and 9792.68 kg (Forest and Rust passes respectively). Both variants retain the same water files for their respective pass producer.

Using the unrounded Rust exports, hillslope delivery plus gross detachment minus deposition and outlet export has a maximum daily residual of 0.0073 kg on 3/153 in both lanes. The three-year residual is −0.0634 kg for each producer with Forest's original mass conversion factors.

Reproduce from the Rust checkout with a fresh output directory. The candidate option adds the second reference to the default dated-release comparison.

```bash
out=/tmp/mc-width-verified
cargo build --release --locked
cargo test --workspace --locked
python3 tools/replay_event.py
python3 tools/replay_p1.py ../wepp-forest "$out/p1"
python3 tools/replay_continuous.py ../wepp-forest "$out/continuous"
python3 tools/replay_m3.py ../wepp-forest "$out/m3"
python3 tools/run_m4.py --case sediment ../wepp-forest "$out/standalone"
python3 tools/replay_m4.py ../wepp-forest "$out/m4" --candidate-watershed /tmp/rec-fix-both
python3 tools/replay_m5.py "$out/m4" "$out/floor-final" --shallow --candidate-watershed /tmp/rec-fix-both
python3 tools/replay_m5.py "$out/m4" "$out/flat-final" --deposition --candidate-watershed /tmp/rec-fix-both
CARGO_TARGET_DIR="$out/clean-target" cargo build --release --locked
WEPP_MC_TRACE=1 "$out/clean-target/release/wepp-forest-rs" watershed "$out/flat-final/forest-pass/runs/pw0.run" "$out/clean-replay" 2>"$out/mc.trace"
diff -qr "$out/flat-final/forest-pass/routed" "$out/clean-replay"
```

### M5 capacity-limited channel detachment

The numerical sensitivity deck raises channel erodibility from 0.000001 to 0.002 in both channel and soil inputs. It uses the low-gradient P23 deck with ten 0.0010 slope ordinates, 0.5 Pa critical shear, a 900 m floor and a 0.00010 m side layer. The watershed command reaches the capacity limit twice in 1,095 days, both times at the outlet. DETACH reevaluates DCAP and five-class TRNCAP from the entering geometry until the summed load is within 1% of capacity or 20 constrained trials have run. It carries forward the final class capacities as flux after multiplying by width, the final DCAP rates as endpoint exchange, and the final trial geometry.

On 1/201, CASE12 II resumes detachment over the final 288.534 ft. With Forest passes, Rust's class-five potential and capacity are 0.003946563 and 0.003860652 lb/s/ft. A single constrained trial uses excess 0.9923673 and the outlet exports 33.00 kg. On 2/88, CASE34 IV uses the full 293.3214 ft. Rust routes 79.704895 m³ at 0.009719627 m³/s and uses excesses 0.9821555 and 0.4695543. At candidate water (79.453278 m³ and 0.0096882274 m³/s), Rust gives 0.007480173 versus 0.007141112 lb/s/ft, excesses 0.9804639 and 0.4164353, and export 67.697123 kg. Forest gives 67.697116 kg. The first constrained trial with routed Rust water would leave 2952.5825 ft of floor. The accepted trial leaves 2952.583 ft, which the replay checks again at entry the next day. This 0.002 fixture exercises CASE34 IV through DETACH. Higher erodibilities exercise ENDDET in the next replay.

| Watershed / passes | 1/1 kg | 1/201 kg | 2/88 kg | 3/153 kg | Three-year raw kg | Sum of daily rounded kg | Gross entrainment kg | Gross deposition kg |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Dated Forest / Forest | 591.91 | 33.00 | 67.70 | 157.30 | 9111.075983 | 9111.07 | 7379.939 | 7865.459 |
| Corrected Forest / Forest | 591.91 | 33.00 | 67.70 | 162.23 | 9126.298134 | 9126.30 | 7379.314 | 7849.614 |
| Rust / Forest | 591.91 | 33.00 | 67.96 | 162.22 | 9126.531521 | 9126.52 | 7390.272 | 7860.339 |
| Rust / Rust | 591.91 | 33.00 | 67.96 | 162.21 | 9126.653959 | 9126.65 | 7390.273 | 7860.779 |

The replay reads Forest's five outlet class masses and cumulative channel erosion and deposition at CHNRT exit with GDB. Forest sums signed exchange over classes before accumulating gross segment totals. Rust accumulates positive and negative class changes separately, including the partial segment in CASE12. On the low-gradient control the corresponding entrainment/deposition totals in kg are 3.691/7865.460 (release), 3.691/7849.615 (candidate), 14.382/7860.301 (Rust with Forest passes), and 14.382/7860.742 (Rust passes).

Both Rust lanes differ from the dated release on 36 printed daily masses, with the largest difference on 2/240 (47.89 versus 41.83 kg). Against the corrected candidate, 5 and 7 printed days differ for Forest and Rust passes respectively. The largest difference for each is 0.26 kg on 2/88. Positive-export dates match across all four runs. Each lane produces byte-identical daily and timestep water files to its own low-gradient control. Across implementations the maximum daily volume differences are 5.93 m³ against the release and 0.33 m³ against the candidate. All daily keys match. Of the 118,498 Rust timestep keys, the comparisons report 572 missing and 429 extra against the release and 286 missing and 286 extra against the candidate. Maximum absolute timestep flow differences on common keys are 0.00097 and 0.00004 m³/s respectively.

Run from the Rust checkout with a fresh output directory and GDB available. The limited replay stages and verifies its low-gradient control, writes daily mass comparisons, and records the trial trace for each pass producer.

```bash
out=/tmp/cap-m5-replay
cargo build --release --locked
cargo test --workspace --locked
python3 tools/replay_event.py
python3 tools/replay_p1.py ../wepp-forest "$out/p1"
python3 tools/replay_continuous.py ../wepp-forest "$out/m2"
python3 tools/replay_m3.py ../wepp-forest "$out/m3"
python3 tools/run_m4.py --case sediment ../wepp-forest "$out/standalone"
python3 tools/replay_m4.py ../wepp-forest "$out/m4" --candidate-watershed /tmp/rec-fix-both
python3 tools/replay_m5.py "$out/m4" "$out/floor" --shallow --candidate-watershed /tmp/rec-fix-both
python3 tools/replay_m5.py "$out/m4" "$out/flat" --deposition --candidate-watershed /tmp/rec-fix-both
python3 tools/replay_m5.py "$out/m4" "$out/limited" --limited --candidate-watershed /tmp/rec-fix-both
```

### M5 detachment ending inside a channel segment

The sensitivity decks start from the 0.002 limited control. Only the matching erodibility fields in the channel and soil inputs change. CASE34 first tests capacity against upstream plus full-segment lateral supply, then against that supply plus the full-span tapered upstream detachment. When the second comparison saturates every class, ENDDET shortens the detaching span. The trace records each trial's ending position, upstream tapered contribution (kg), potential and TRNCAP capacity (lb/s/ft), and summed relative load error. The accepted class flux is capacity times flow width. All five lower rates are zero and the lower endpoint retains its entering geometry. The mass budget uses accepted flux minus upstream and lateral supply over the event duration.

With candidate water on 2/88 (0.003), segment 9 ends detaching at 2542.20 ft on its first evaluation. Its accepted fifth capacity is 0.00663674 lb/s/ft and the tenth segment exports 67.74 kg. With Rust water and the same passes, volume is 79.704895 versus 79.453278 m³, peak is 0.009719627 versus 0.009688227 m³/s, and the first trial ends at 2545.32 ft. On 1/7 (0.01), the matched-water trials end at 2566.81 and 2603.35 ft with relative errors 0.022767 and 0.000201. Fifth capacity changes from 0.01036925 to 0.01036819 lb/s/ft. Both Rust lanes reproduce the two-evaluation exits at segment 9 on 1/7 and 1/10 and at segment 10 on 1/14 and 1/15. Rust and both Forest references print 1322.53 kg on 1/7 and 1101.72 kg on 1/10.

Three-year masses in kg. Printed outlet sums use the daily two-decimal values. Forest accumulates positive and negative segment exchange after summing classes. Rust accumulates positive and negative exchange per class, including partial segments in CASE12.

| Erodibility | Watershed / passes | Raw outlet | Printed outlet | Gross entrainment | Gross deposition |
| --- | --- | ---: | ---: | ---: | ---: |
| 0.003 | Release / Forest | 12795.449942 | 12795.48 | 11064.312 | 7865.459 |
| 0.003 | Candidate / Forest | 12810.359532 | 12810.34 | 11063.376 | 7849.614 |
| 0.003 | Rust / Forest | 12810.579054 | 12810.57 | 11074.282 | 7860.301 |
| 0.003 | Rust / Rust | 12810.701372 | 12810.71 | 11074.284 | 7860.742 |
| 0.01 | Release / Forest | 27457.793185 | 27457.80 | 25726.666 | 7865.459 |
| 0.01 | Candidate / Forest | 27470.490531 | 27470.50 | 25723.520 | 7849.614 |
| 0.01 | Rust / Forest | 27470.714492 | 27470.70 | 25734.469 | 7860.351 |
| 0.01 | Rust / Rust | 27470.829787 | 27470.82 | 25734.463 | 7860.792 |

For both pass producers and both sensitivities the largest printed difference from the release is +6.06 kg on 2/240 (47.89 versus 41.83 kg). Against the candidate the largest is on 2/88, +0.25 kg at 0.003 and +0.26 kg at 0.01. All lanes agree on positive-export dates. Each lane matches its own 0.002 daily and timestep water files byte for byte. All 1095 daily keys agree across implementations. Rust emits 118498 timestep keys, with 572 missing and 429 extra versus the release and 286 missing and 286 extra versus the candidate. Each comparison records the individual differing timestep keys and every daily printed mass in CSV.

Run from the Rust checkout. GDB supplies the raw Forest masses. The default reference is the b96bfced release. The separate candidate executable is from 2219599f.

```bash
out=$(mktemp -d /tmp/enddet-validation.XXXXXX)
cargo build --release --locked
cargo test --workspace --locked
python3 tools/replay_event.py
python3 tools/replay_p1.py ../wepp-forest "$out/p1"
python3 tools/replay_continuous.py ../wepp-forest "$out/m2"
python3 tools/replay_m3.py ../wepp-forest "$out/m3"
python3 tools/run_m4.py --case sediment ../wepp-forest "$out/standalone"
python3 tools/replay_m4.py ../wepp-forest "$out/m4" --candidate-watershed /tmp/rec-fix-both
for mode in shallow deposition limited; do
    python3 tools/replay_m5.py "$out/m4" "$out/$mode" --"$mode" --candidate-watershed /tmp/rec-fix-both
done
for v in 0.003 0.01; do
    python3 -u tools/replay_m5.py "$out/m4" "$out/enddet-$v" --enddet "$v" --limited-control "$out/limited" --candidate-watershed /tmp/rec-fix-both
done
```

### M5 constant discharge with top-fed P23 sediment

The `--top-fed` replay uses the deep, low-gradient deposition deck and changes the hillslope slots in `pw0.str` to `2 1 3`. H3 supplies sediment at the inlet. The comparison runs the pinned Forest release (`b96bfced`), the corrected Forest candidate (`2219599f`), then the Rust watershed with Forest passes and Rust passes. The side-fed control is `--deposition`.

```sh
out=$(mktemp -d /tmp/constant-discharge.XXXXXX)
cargo build --release --locked
cargo test --workspace --locked
python3 tools/replay_m4.py ../wepp-forest "$out/m4" --candidate-watershed /tmp/rec-fix-both
python3 tools/replay_m5.py "$out/m4" "$out/top" --top-fed --candidate-watershed /tmp/rec-fix-both
target/release/wepp-forest-rs watershed "$out/top/forest-pass/runs/pw0.run" "$out/direct"
```

CHNERO selects constant discharge for nonpositive effective lateral volume and for a top/lateral ratio above 100,000. CHNRT uses bed slope in the reach and retains the outlet control slope at the last endpoint. The constant-discharge branch follows Forest's CHNC12 and CHNCST. It integrates the entering load with linear capacity and lateral sediment supply. An under-capacity class carries its supply until it reaches capacity or the cohort resumes detachment. DETACH uses the distance downstream of the last class crossing.

On 1/211 the candidate routes 65.6253 m³ with a peak of 0.0157367 m³/s. Effective lateral volume is −0.33181 m³. At 0.555819 ft³/s the first 293.321 ft bring class two from 0.0171602 to 0.0147741 lb/s under exponential settling toward 0.00444754 lb/s. Class one stays at equilibrium. The ten-segment trace checks all five fluxes at the first and final endpoints. At segment ten detachment resumes over the last 289.82 ft and all five outlet exchange rates are positive. The replay covers 350 constant-discharge class updates on 1/211, 1/219, 2/135, 2/240, 2/242, 3/204 and 3/236.

| Watershed and pass producer | 1/211 kg | 3/153 kg | Sum of daily printed kg | Raw export kg | Gross entrainment kg | Gross deposition kg |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Forest release | 53.00 | 149.27 | 1692.54 | 1692.569454 | 5.951 | 7917.814 |
| Forest candidate | 53.29 | 148.43 | 1693.40 | 1693.425760 | 5.742 | 7916.750 |
| Rust with Forest passes | 53.29 | 148.42 | 1693.36 | 1693.389100 | 6.323 | 7917.368 |
| Rust with Rust passes | 53.29 | 148.41 | 1693.50 | 1693.509897 | 6.322 | 7917.808 |

Forest accumulates gross exchange after summing classes in each segment. Rust separates positive and negative class exchanges. Both Rust runs preserve all 1,095 event dates and all positive-export dates. Against the candidate, two Forest-pass daily masses differ at print precision (−0.03 kg on 2/88 and −0.01 kg on 3/153). Matched-water sediment tests reproduce the candidate's 63.003045 and 148.429390 kg within 0.001 kg. Five Rust-pass daily masses differ, with the largest difference +0.13 kg on 2/242.

Each Rust run emits 118,927 timestep keys, with 429 fewer than the candidate and 858 fewer than the release. The comparator records every differing key and per-event mass difference. Against the candidate, first printed daily peak times differ on 142 days with Forest passes and 141 with Rust passes. Maximum outlet volume differences are 0.33 m³ for both producers. Maximum peak differences are 0.00000562 and 0.00001662 m³/s respectively. Summed signed printed daily water balances are −74.78 m³ for the release, −56.07 for the candidate, −56.15 for Rust with Forest passes and −56.14 for Rust with Rust passes.

### M5 archived hillslope replay

Build with `cargo build --release --locked`, then run
`python3 tools/replay_real.py ../wepp-forest NEW_DIR --validate`.
The original inputs and dated hillslope executable come from Forest
`b96bfced25b7388e930100693f5549df93375a99`. P325 and the Charleston road benchmark use the mixed-snow
reference `b84898a8f992a818bf0a4fcc82d6610329b4bcb0`. The replay
reconstructs its sources from the archived `src` and `fpm-src` trees and
`tools/p325-local-winter-water.patch`, verifies both complete Git tree IDs,
then builds with `make -C src -j8 FC=/usr/bin/gfortran wepp_hill`.
A checkout containing the dated commit suffices. To run with the original
verified binary instead, append `--mixed-snow-hill /path/to/wepp_hill`.
Its SHA-256 is `0bbcd01bc1418954f2ca5af5e946c8e86f0b7f91fe07909e21f3bcbcea1db502`.
Each case records its actual reference commit and executable hash in
`NEW_DIR/report.json`. The remaining archived cases use the dated hillslope.
The channel reference `2219599f` applies to watershed replays.

At e334e66 the three-year delicate-game P165 run matched all 1,095 daily and
72 element keys with zero outlet events. On year 1 day 139 the two-decimal
Forest WAT prints 95.40 mm of soil water versus 95.405045 mm in Rust.
Increasing only the reference output precision gave 95.4049835 mm.
P326 and P962 completed 2,192 and 6,210 days in Forest, with seven and zero
outlet events respectively. Both Rust runs stopped opening wepp_ui.txt.
Its absence selects daily WATBAL in Forest. H5 is a reference failure on
OFE 1 on August 25, 2025, where EVAPPM receives NaN dew point from climate
line 2079. The Charleston road benchmark is a separate 16-year,
three-OFE comparison. The dated Forest release produced 17,532 daily OFE rows and 441 outlet
events. The baseline Rust executable stopped at its CLIGEN 4.31 header.

The daily balance now runs P326 from 2020 through 2025 using the five
archived files. On January 1, 2020, the dated executable entered EVAP from
WATBAL. Rust reproduces 0.751373 mm transpiration, 0.220110 mm residue
evaporation and 0.001671157 mm deep percolation. The full history has all
2,192 daily keys, 151 element records and seven outlet events. The maximum daily
runoff difference is 0.0000304 mm on December 27, 2022. On December 18,
2025, 15.48342 mm of daily return flow joins 3,802.06 seconds of positive
storm excess. Including it in HDRIVE changes the peak from 34.258
to 18.06813 mm/h and exported sediment from 0.19436 to 0.03331 kg/m.
Forest prints 18.068 mm/h and 0.033 kg/m. INPUT accumulates the 0.2 m
boundaries before differencing them for the water balance. In the reference
the fourth and tenth layers are 0.200000018 and 0.200000048 m thick.
On February 10, 2022 the resulting P326 storage is 960.03534 mm in Rust.
Forest holds 960.03497 mm and prints 960.03 mm. The Rust boundary output
and archived-format Forest pass agree on all 2,192 dates, including three
positive surface-volume days and 136 lateral-flow days. On December 18,
2025 the surface volumes are 116.181305 and 116.18 m³, and the five-class
sediment totals are 8.730301 and 8.730207 kg (Rust and Forest).

P962 runs its 17-year corn/soybean rotation, including tillage, planting,
growth, harvest and residue carry. Both engines produce 6,210 daily rows,
408 element rows and zero runoff events. On June 1, 2008 (day 153), the
release gives LAI 0.005754, root depth 0.029175 m and biomass 0.0009022
kg/m². The largest soil-water difference against the unrounded reference
is 0.00289 mm on August 11, 2012. The dated P26 reference divides by zero in PROFIL on OFE 3 at two
coincident profile ordinates. Rust reports a slope-point ordering error. Charleston reads its 4.31 CLIGEN and 97.3 management files. Its road OFE
has a day-152 blade operation. FILL and FOREST plant on day 121 each year.
Native PTGRP clears structural biomass and root mass at planting while
retaining living interception mass. On year 1 day 123, FILL and FOREST
start with 0.000143818 and 0.00756563 kg/m² of aboveground biomass.
Their roots reach 0.000678843 and 0.00998663 m. The day-258 date enables
senescence after the heat threshold. In year 3 this occurs on day 342.
On year 1 day 297 the incoming sediment deposits within OFE 3. Integrating
the deposition rate through that steep segment closes the numerical flux
check. The Charleston replay compares all 16 years against the selected
mixed-snow reference, with 17,532 daily OFE rows, 2,394 element rows and 441
outlet dates in each engine. On year 9 day 60, bare OFE 1 receives 35.50 mm
of rain. OFEs 2 and 3 each release 16.30 mm of stored snow, bringing liquid
input to 51.80 mm in both Rust and Forest b84898a. The historical b96bfced
executable reported 35.50 mm on those snow-covered OFEs.
At Rust d9316fc on year 10, August 17, road-surface sediment leaving OFE 1
was 3.281 kg/m against 6.900 kg/m in Forest.

For the [vendored diagnostic hillslopes](diagnostics/hillslopes/README.md), run
`python3 tools/replay_local.py ../wepp-forest NEW_DIR --archive diagnostics/hillslopes/cloud`.
Each manifest pins the project inputs and sidecars. The refuge P1 canopy
input is 89.0. Forest bounds that value before computing 0.493412 kg/m²
initial biomass. With the same bound, Rust completes the 2,192-day history,
including all 144 element records. Across P1, P165, P23 and P11 the scheduled
element reports reproduce Forest's precipitation column on all 1,539 keys.

Three production decks extend the geographic range of the local replay.
The climate labels below come from the archived CLIGEN station headers.
Precipitation and freezing-day statistics use the actual daily forcing for
the replay period. A freezing day has a daily minimum below 0 °C.

| Project and hillslope | Climate station | Replay period | Mean precipitation (mm/year) | June–August share | Freezing days/year |
| --- | --- | --- | ---: | ---: | ---: |
| Declassified-ruse P22 | Palma de Mallorca, Spain (39.56° N, 2.63° E) | Simulation years 1–30 | 421 | 8.1% | 0.5 |
| August-settler P130 | Tahoe, California (39.17° N, 120.15° W) | 1980–2023 | 1,442 | 2.5% | 179 |
| Plastic-bundling P1 | Middlebourne, West Virginia (39.48° N, 80.87° W) | Simulation years 1–120 | 1,147 | 29.8% | 119 |

At Rust `e8838c9` and Forest `421330687` all 70,857 daily keys matched.
On Palma P22, Rust and Forest both recorded nine outlet events, and the
largest daily runoff difference was 0.00002 mm. Tahoe P130 recorded 2,446
outlet events in Rust and 60 in Forest, with 52 shared dates. On October 16,
2016, Rust produced 91.23951 mm of runoff and Forest 17.33455 mm.
Middlebourne P1 recorded 69 outlet events in Rust and 77 in Forest. On
December 30 of simulation year 38, Rust produced zero runoff and Forest
18.22713 mm. Both Forest references gave the same daily runoff values on
these events.

At Forest `d90359b3c`, the Tahoe density correction restored matching
daily, element and outlet dates. With the archived density settings, the
first 1 mm snowfall now supplies 1 mm of water equivalent in both models.
October 16 runoff is 20.45136 mm in Forest and 20.451363 mm in Rust.
[Forest density regression and 44-year replay](https://github.com/wepp-in-the-woods/wepp-forest/blob/d90359b3c/docs/work-packages/20261211_snowfall_water_equivalent/package.md)

The local replay builds Forest `1ae4b17f0` for Tahoe and Middlebourne.
Both models now adjust the CLIGEN wind speed for snowmelt using a real
one-sixth exponent. On the Middlebourne event above, Forest releases 63.34 mm
of liquid and produces 10.54492 mm of runoff. At Rust `69874bc`, the corresponding values were
42.15422 mm and zero runoff. Resetting the perennial senescence-day counter
at the year boundary, as Forest CONTIN does, restores year 38 winter canopy
cover to 19.98%. Rust then gives 63.343605 mm of liquid and 10.544918 mm of
runoff. The two models match all 43,829 daily, 2,951 element and 75 outlet
keys. The largest daily runoff difference over 120 years is 0.000015 mm. Tahoe matches all 16,071 daily, 1,081 element and
29 outlet keys with this correction.
[Forest wind-height regression and Middlebourne replay](https://github.com/wepp-in-the-woods/wepp-forest/blob/1ae4b17f0/docs/work-packages/20261211_snowmelt_wind_height/package.md)

Four more original P1 decks use the same Forest snowmelt reference. The
precipitation column is the mean of the archived daily forcing over the
simulated period. Both models reproduced the same daily, element and outlet
dates on all four hillslopes.

| Project | CLIGEN station | Period | Precipitation (mm/year) | Outlet events | Largest daily runoff difference (mm) |
| --- | --- | --- | ---: | ---: | ---: |
| Addicted-reservist | Alpine, Arizona | Synthetic years 1–100 | 569 | 100 | 0.002367 |
| Shut-chlorofluorocarbon | Walden, Colorado | 1990–2010 | 662 | 0 | 0 |
| Warming-championship | Headworks Portland Water, Oregon | 1980–2003 | 3,295 | 221 | 0.000080 |
| Barred-pro | Alta, Utah | 1986–2024 | 1,140 | 222 | 0.000641 |

At Alpine, the largest difference occurred on synthetic year 5, day 215.
Forest reported 3.780760 mm of runoff and Rust reported 3.7831266 mm.

The 23 archived local hillslopes use three soil formats according to their
`.sol` headers: nine V7778, ten V9002 and four V9003. The separate
delicate-game P1 and P165 fixtures also exercise V9003.

| V9003 local deck | Soil conductivity adjustment | Period | Outlet events |
| --- | --- | --- | ---: |
| Apochromatic-eelgrass P23 | High-severity forest fire, enabled, 0.1 mm/h lower limit | 2020–2022 | 159 |
| Srivas42-polymorphous-wok P36 | High-severity forest fire, enabled, 0.1 mm/h lower limit | 2007–2022 | 277 |
| Backward-susurration P1 | Low-severity forest fire, disabled | 2020–2022 | 0 |
| Doubting-miscarriage P1 | Tall grass, disabled | 2020–2022 | 0 |

Both models matched all daily, element and outlet keys for these four
decks. The largest daily runoff difference was on P36 on May 15, 2014
(Forest 25.248620 mm, Rust 25.248596 mm).

Two other archived formats exposed limits of end-to-end coverage. Forest
completed the V7777 single-input-acceptance P1 run for 2020–2021. Rust
rejected a nonfinite dew point on December 10, 2025 in the longer climate
file. Forest completed the V9005 mipa-rap P1 run with its archived
`p1.cov` sidecar. Rust stopped at the unsupported soil conductivity
policy. Both probes used their original input data.

The [subsequent RAP implementation and seven paired replays](docs/work-packages/20261213_hillslope_support/rap_parity.md) cover continuous perennial management and V9005. Keep the cover, fire and mode sidecars beside the deck. The MIPA run now completes 1986–2020.

WEPPpy's [Forest2006 soil library](https://github.com/rogerlew/wepppy/tree/4f5088e1cdc4b06696f00887195446d9a30f8c69/wepppy/wepp/soils/soilsdb/data/Forest2006)
provides 32 V2006.2 files. Substituting each soil independently into the
Apochromatic-eelgrass P23 slope, climate and management gives 1,096 daily
Rust outputs per soil. These controlled substitutions supplement the 23
original decks.

With `High sev fire-sandy loam.sol` and its archived bed conductivity of
0.00036 mm/h, first-day deep percolation is 0.017279426 mm in Rust and
0.01727943 mm in corrected Forest. The
[restrictive-bed work-package](https://github.com/wepp-in-the-woods/wepp-forest/blob/aebc25480/docs/work-packages/20261211_legacy_restrictive_percolation/package.md)
documents the boundary calculation and its reproducer.

On 2021-04-02 both models received 21.68 mm of snowmelt. Correcting
refreezing of infiltrated water in frozen soil reduced the daily runoff gap
from 4.07474 mm to 0.06202 mm (Rust 16.084707 mm, Forest 16.02269 mm).
Across 1,096 days, cumulative runoff is 141.19538 mm in Rust and 140.57550 mm
in Forest. The largest remaining daily gap occurs on 2021-03-07, with
5.8741245 mm in Rust and 5.736631 mm in Forest. The
[refreezing work-package](https://github.com/wepp-in-the-woods/wepp-forest/blob/9abd7ac3a/docs/work-packages/20261211_frozen_zone_refreezing/package.md)
includes the March 29 fine-cell regression and replay instructions.

The April 2 single-cell experiment and the corrected full replay have
different starting states. The table gives daily runoff in mm when only
the indicated event inputs in Rust are replaced with the matching native
Forest values. Rust retained its meteorology and preceding simulation.

| Inputs supplied by Forest | Before refreezing fix, with one ice cell replaced | After refreezing fix |
| --- | ---: | ---: |
| No additional substitution | 20.234680 | 16.084707 |
| Effective conductivity | 20.228477 | 16.016277 |
| Matric suction | 20.207468 | 16.091064 |
| Both | 20.201141 | 16.022700 |
| Forest reference runoff | 20.201140 | 16.022690 |

In the historical experiment the top 20 cm contained 12.14467 mm of
available liquid in Rust and 9.22522 mm in Forest before the event.
Substituting the two Forest layer stocks reproduced its matric suction
(21.00573 mm). In the corrected replay, substituting the 20 Forest
fine-cell ice amounts solely for the conductivity calculation and the two
layer stocks solely for suction gave 16.022688 mm of routed runoff.
This localizes the difference to the soil state entering the event.
Tracing the corrected P23 replay from January 1 exposed a shared defect
in winter soil-water redistribution. On January 2, 2020 at hour 3, Forest
moved 0.453096 mm upward between 10 mm cells 4 and 3 of soil layer 1.
The receiving cell went from 0.145165592 to 0.190475196 m³/m³, while the
donor fell from 0.202175379 to 0.156865776 m³/m³ in the same pair update.
The two would meet after a transfer of just 0.285049 mm. To reproduce,
run the high-severity sandy-loam substitution above and inspect the pair
inside WATDST before it advances to the next cell. The limiter compares
the proposed receiver against the donor's **starting** concentration.
It can accept a transfer that reverses the moisture gradient.
[Forest WATDST pair update](https://github.com/wepp-in-the-woods/wepp-forest/blob/9abd7ac3a/src/watdst.for#L231-L282)

The first end-of-day layer-water difference above 0.01 mm occurred on
March 22, 2020 (layer 2, Rust 14.065674 mm, Forest 14.080047 mm).
On October 11 at hour 7, the two models took different branches at
cells 9 and 10 of layer 3. Forest averaged the pair. With the Rust
starting concentrations (0.18391675 and 0.23232502 m³/m³), native Forest
also accepted the full transfer, leaving 0.23216894 and 0.18407282 m³/m³.
Across all 28 redistribution calls on March 20, March 22 and October 11,
Rust supplied with Forest's entering cell states and soil coefficients
reproduced every outgoing concentration within 9 × 10⁻⁸ m³/m³.

Forcing just the October pair to average in Rust moved April 2, 2021
runoff from 16.084707 to 16.113184 mm (Forest 16.022690 mm). This
demonstrates sensitivity to the October redistribution. The share of
the April runoff difference attributable to that single decision cannot
be extrapolated to a full replay.

With the limiter corrected throughout the three-year history, April 2,
2021 runoff was 20.206017 mm in Rust and 20.195360 mm in Forest, a
0.010657 mm gap. The largest daily gap shifted to March 29, 2021
(Rust 0.5753338 mm, Forest 0.3991838 mm). The Rust test
`grand_lake_winter_pair_transfers_match_forest` checks the January and
October pairs, a downward transfer across unequal thicknesses, and the
donor dry-point limit. [Forest reproducer and replay results](https://github.com/wepp-in-the-woods/wepp-forest/blob/a99371e77/docs/work-packages/20261211_winter_pair_redistribution/package.md)

On Hangman P181, March 31, 2009 (day 90), legacy Forest 260803 routed
1.40132979e-12 nondimensional sediment load into enrichment at OFE 5,
segment 2, with zero incoming and interrill sediment. In class 1, positive
excess shear gave sigma 2.07994060e-4 but negative transport capacity.
The normalized transport coefficient was −5.29437720e-8. Replaying the
same inputs with the [stable Forest Yalin factor](https://github.com/wepp-in-the-woods/wepp-forest/commit/ba9f2ad91)
changed that coefficient to +2.53742996e-7. OFE 6 received zero sediment
and the 17-year replay completed with class-supply checks enabled.
Rust hillslope and channel capacity now share this stable evaluation;
the Rust Hangman check uses the captured sigma because the executable
does not support the full management schedule.

The local replay includes two further hillslopes with downstream OFEs. The
table records the largest observed differences for the indicated quantities
at Rust `1353a69` against Forest `522319df2`. The dated comparator used by
the local replay (`b96bfced`) gave the same values on these dates.

| Production deck | Date and location | Quantity | Rust | Forest |
| --- | --- | --- | ---: | ---: |
| Awake-versatility P1 (1986–2020, 2 OFEs) | 2006-02-04, OFE 2 | Liquid input (mm) | 6.789493 | 4.00 |
| Equestrian-bonheur P10 (2002–2023, 5 OFEs, low-severity fire soil) | 2023-03-09, OFE 5 | Daily runoff (mm) | 0.680108 | 0.059509 |
| Equestrian-bonheur P10 | 2004-12-09, hillslope outlet | Sediment delivery (kg/m) | 95.5373 | 113.1 |

Forest default-branch commit `421330687` corrected the P10 March 9 runoff
to 0.6801084 mm. The local replay checks that Rust delivers 1.00 mm of rain
plus each OFE's own opening snow water when the downstream packs empty.
[Forest work-package and P325 reproducer](https://github.com/wepp-in-the-woods/wepp-forest/blob/421330687/docs/work-packages/20261211_local_winter_release/package.md)

On December 9, 2004, the P10 rainfall-excess calculation produced 0.0702 mm
before depression storage and zero local storm runoff. Downstream runon and
soil-water return still supplied runoff. Forest IRS cleared the local excess
duration and used the 8.8-hour rain duration for the return-flow peak. Rust
had reused the excess intervals on the receivers and propagated a 1.297-hour
effective duration through the five connected OFEs. Using only intervals
that produced local storm runoff changes the last OFE's peak from 38.713 to
5.706 mm/h and its sediment from 95.537 to 113.105 kg/m. The replay checks
peak and sediment on all five OFEs. Across 2,180 outlet events the largest
remaining sediment difference is 0.04965 kg/m against Forest's one-decimal
outlet report.

The manifest pins the five original model inputs and six support files per
deck. Both models matched every daily OFE, element and outlet key. P1 added
25,568 daily OFE records and seven outlet events. P10 added 40,175 daily OFE
records and 2,180 outlet events.

Clogging-starch P11 and meaningful-starvation P35 replay the original local
WEPPcloud decks. Clogging-starch is the source project for the M3 P11
coefficient-ownership fixture, which combines three archived soil blocks.
With its own soil and support files, P11 now completes all 17,532 daily OFE
rows, 1,413 element records and 94 outlet events. Its 2015/017 OFE 3 had
previously stopped in the deposition flux check.

On meaningful-starvation P35, OFE 4 absorbs the flow from OFE 3 on
year 2/day 184. Forest IRS computes the group's peak using the previous
OFE's flow and the receiving OFE's ponding flag. Rust now gives 0.04356
mm/h for OFE 3, compared with 0.05753 before and 0.044 in Forest.
On 54/209 the two terminating groups give 0.13068 and 0.04356 mm/h at
OFEs 1 and 3 (Forest 0.131 and 0.044). The same selection changes the
M3 P11 control peak on 2003/066 from 15.58552 to 14.73180 mm/h, against
14.733. Charleston 7/173 OFE 2 reproduces 9.738 mm/h in the selected
local-winter reference.

P35 uses Forest b84898a for the OFE-local winter release, as do P325 and
Charleston. On year 1/day 104, OFE 3 is bare and OFE 4 receives 62.87 mm
of rainfall and local melt. The selected Forest comparator and Rust match
all 182,620 daily OFE keys, 21,320 element keys and 1,999 outlet keys.
The maximum daily runoff difference is 0.02421 mm on 29/211 at OFE 4.
On 28/137 Rust retains the CLIGEN 4.12 h rain duration on bare OFE 5.
In the selected reference, DISAG updates the shared duration to 13 h for
OFE 2's melt. The three subsequent bare OFEs inherit that duration and
its peak-intensity parameters. OFE 5 receives 12.5 mm of rain and zero
surface runon. Its 3.55754 mm of daily runoff peaks at 0.86348 mm/h in
Rust and 0.274 mm/h in Forest. `replay_local.py --mixed-snow-hill PATH` accepts the
verified b84898a executable. Both original decks retain separate input
SHA-256 manifests.

On P325, each OFE selects bare-ground rain or local winter release using
its own entering snowpack. On January 31, 2020 the bare planes receive 2.20 mm.
Snow-covered OFEs 4 and 5 receive 2.5285 and 6.3898 mm of liquid. All
10,960 OFE/day keys, 1,810 element keys and 233 outlet keys match the mixed-snow reference.
On September 18, 2021, IRS routes the connected 101.1 m plane. The dated
Forest executable gives a shared runoff duration of 238.652 s. Using that
plane's length and hydraulic coefficient reduces the Rust OFE 1 peak from
15.367 to 3.50235 mm/h against Forest's 3.502. On February 9, 2020 the
connected OFEs melt across five distinct hours, yielding an outlet peak
of 1.25734 mm/h against 1.257. On February 1 the outlet receives 4.223 mm
of late return water with zero erosion peak in both engines.

On November 4, 2023 the shortened flow path at OFE 5 gives an effective
conductivity of 1.74937e-5 m/s, above the maximum rainfall intensity of
9.03363e-6 m/s. Forest and Rust skip infiltration-excess runoff there.
On December 3 of that year, the erosion calculation uses the equivalent
plane's runoff depth and Rust exports 11.50045 kg/m against 11.500 kg/m.
The connected group enters HDRIVE with the previous
inverse-characteristic origin at 1,916.551 s. Rust now gives 97.97089 mm/h
on OFE 4. On December 18, 2025 GRNA copies the next forcing rate to the
inserted ponding endpoint. With that rate, OFE 3 effective rain intensity
is 8.494397e-6 m/s (Forest 8.494395e-6) and outlet delivery is 18.522527 kg/m
(Forest 18.522524). Across all 1,810 P325 element records the largest peak
difference is 0.00050018 mm/h and the largest delivery difference is
0.00047904 kg/m against the selected Forest b84898a executable.

The 45-year hand-to-mouth-drought P1 run exercises adjusted conductivity
and the hourly MIXPEAK calculation. On January 9, 2023 its rain excess is
0.00348 mm and its highest hourly return is 5.25416 mm. The combined
peak is 5.25428 mm/h in Rust and 5.254 mm/h in Forest. Both return
16,437 daily rows and 219 outlet events. On mdobre P1, the three-OFE run
reproduces all 603 element peaks within 0.00051 mm/h.

### Subtle-shipowner watershed

The local WEPPcloud archive has 37 hillslopes feeding 15 channels in their original left, right and top slots. The replay verifies the SHA-256 manifest of 316 source files, recreates all 37 binary passes with the dated Forest hillslope executable at `b96bfced`, and runs its matching watershed executable. Supply the original archive with `--source /path/to/wepp/runs` when it is outside the default `/wc1/runs/su/subtle-shipowner/wepp/runs`.

```sh
python3 tools/replay_subtle_network.py ../wepp-forest /tmp/subtle-network-new
```

Rust `pass-boundary` reads 202,723 distinct hill, receiving element and date combinations over 1986–2000. The replay compares each surface volume against the corresponding single-OFE WAT runoff depth times area, using WSHPAS's 1 mm surface-event threshold. There are 857 positive handoffs. The largest difference from the printed WAT fields is 0.001144 m³ on 1996 day 38 for hill 27 feeding element 41. The dated watershed produced 5,479 outlet dates, 3,101 positive daily volumes and 3,716.32 kg summed daily printed sediment. The boundary CSV contains the direct hillslope contributions to each element.
The watershed command routes all 15 channels, carrying timestep discharge,
soil drainage and five sediment classes through the confluences. With dated
Forest passes, Rust preserves every outlet date and every positive printed
sediment-export date. The producer loop records the first unsupported
management schedule separately for each Rust hillslope pass.

#### P1 winter-wheat herbicide disposition

**Corrected in Forest `9bc732337`.** In the third simulation year (1988),
yearly scenario 6 plants winter wheat on day 274. Its herbicide date, day
115, passed while scenario 5 was active. The former `src/ptgra.for` guard skipped growth on
every day later than a nonzero herbicide date, including days after the new
wheat planting. The guard was present in the initial tracked version
(`c70bad57b`, 2020) and reproduces at `b25af23d8`. Rust now accepts annual herbicide schedules and tracks termination through the next planting.

To reproduce, stage two copies of the Subtle Shipowner P1 inputs listed in
`tools/replay_local.py`, each with sibling `runs/` and `output/` directories.
Keep the archived management in the first copy. In the second copy's
`p1.man`, change only yearly scenario 6's residue management option from
1 to 6 and remove its following herbicide date (115). Keep scenario 5's
day-115 treatment in both. Run the same `b25af23d8` hillslope executable
with `wepp_hill < p1.run` from each `runs/` directory.

| Observation on P1, OFE 1 | Archived management | Scenario 6 control |
| --- | ---: | ---: |
| Nov 15, 1988 canopy cover (%) | 0.000 | 23.062 |
| Nov 15, 1988 live biomass (kg/m²) | 0.000 | 0.050 |
| Dec 29, 1988 runoff (mm) | 1.781 | 1.683 |

Both runs finish all 5,479 days. The first differing printed daily water
record is day 288 of 1988. Corrected Forest produces identical water, element, outlet and pass files for both schedules. Rust matches all 5,479 daily, 395 element and 37 outlet keys against corrected Forest and generates the binary pass. On November 15 it gives 23.0622% cover and 0.050477 kg/m² biomass. On December 29 it gives 1.683344 mm runoff. The largest remaining daily runoff difference is December 11, 1995, at 4.679610 mm in Rust and 4.996750 mm in Forest. [Forest work-package and model references](https://github.com/wepp-in-the-woods/wepp-forest/blob/9bc732337/docs/work-packages/20261211_annual_herbicide_replant/package.md)

### Fractious-injustice watershed

The original Pullman, Washington project has 145 hillslopes and 63 channels.
The replay stages 1,177 local inputs, including the archived chemical and management sidecars, from
`/wc1/runs/fr/fractious-injustice/wepp/runs` and verifies manifest SHA-256
`8b5eb8958ffdf27b645513366a039574f1195da42990545ea45ad65c6c954fb6`.
It generates both sets of hillslope passes and records producer failures
by hill. For a routing stop, `result.json` includes the actual error, the
next outlet date, and water, peak and sediment comparisons on the complete
preceding dates. The local project files stay outside the repository.

```sh
python3 tools/replay_fractious_network.py ../wepp-forest NEW_DIR --candidate-watershed /tmp/rec-fix-both
```

The dated Forest pair at `b96bfced` completed 1986–2024 with 14,245 outlet
dates at element 208, 14,192 positive daily volumes and 173 positive daily
printed sediment exports. The daily printed exports sum to 6,673,843.87 kg.
On 1992-07-19 native CHNRT entered CASE34 III at channel 11, element 156,
endpoint 11. All five downstream capacity values were at or below their
potential loads. The fifth capacity was zero. The other four capacities
were each 2.0958627e−31 lb/s. At Rust checkpoint `cb7b833` the same native
passes reached the matching stop in segment 10 after 2,391 outlet dates.
On the first date Rust routed 62.30 m³ at the outlet and Forest routed
61.30 m³. The two runs had the same 38 positive printed sediment days in
the common history. The largest daily printed export difference there was
0.07 kg on 1989-03-06. Supply `--require-complete` to make any incomplete
Rust history fail the command.

To repeat the branch measurement after staging the deck, run the dated
executable under GDB. At this binary address the count of downstream
capacities at or below potential load equals the number of particle classes.

```sh
(cd NEW_DIR/forest/runs && gdb -nx -batch ../../wepp_261207 \
    -ex 'break *0x40ef00' -ex 'run < pw0.run' -ex 'bt 3' \
    -ex 'print tcl(1:5)' -ex 'print potld(1:5)' -ex 'disable 1' \
    -ex finish -ex 'print cases' -ex continue)
```

### Palouse harvest daily channel peaks

The six-year `palouse-harvest-local-20261202` project sends hills 2, 3 and 1 into a single channel in that order. Its `chan.inp` selects the daily peak time and rate (`ichout=1`) at a 600 s routing interval. WSHCHR scans the positive-time samples first, then accepts the entering discharge if it is strictly greater. A day with zero discharge reports a peak time of 0 s.

```sh
python3 tools/replay_palouse_network.py ../wepp-forest /tmp/palouse-network-new --candidate-watershed /tmp/rec-fix-both
```

The replay verifies input manifest SHA-256 `eba24418ac0c1998040ccb4a06410b8a56beed22d26abc4f0abccdeb85f561be` from the local WEPPcloud archive, regenerates the three dated Forest passes, and compares all 2,192 days through 2013-12-31. Rust and both Forest watersheds sum to 0.27 kg in daily printed sediment. The unrounded Rust export is 0.268709 kg. On 2008-01-06 at 08:00, cold surface conditions contributed −13.81777 W/m² to a bottom thaw receiving 14.35958 W/m² from below. The signed MLTBTM heat balance increased Rust's end-of-day ice from 1.667 to 2.048 mm (Forest 2.07 mm). On the next day outflow moved from 43.69 to 46.44 m³ and loss from 10.58 to 7.73 m³, against 46.64 m³ and 7.51 m³ in both references. The largest remaining daily volume differences are 0.34 m³ against the candidate on 2012-12-10 and 0.47 m³ against the dated release on 2008-06-22. Across six years the sum of absolute outflow residuals against the candidate fell from 12.80 to 4.62 m³. On the P23 baseline the largest additional residual is 0.05 m³ on 3/344. The preceding frozen conductivity moved from 3.695e-8 to 1.389e-11 m/s, matching the candidate, while the amount of overflow from saturated soil still differs.

Palouse hillslopes 1 and 3 use the same established, uncut bromegrass management.
On January 1, 2008 the plant transfers 0.0495105 kg/m² of live biomass to
standing residue when mean minimum temperature falls below 1.1 °C. On day
139, cumulative heat crosses the 30 °C·day emergence threshold. At the
start of day 140, Rust and the dated Forest trace give 0.00127596 kg/m²
biomass, canopy fraction 0.0177048 and leaf area index 0.0421984.

Both Rust hillslopes generate six-year binary passes and preserve all 2,192
daily keys, 144 and 145 element keys, and one and two outlet events
respectively. On December 15, 2009 P1 runoff is 5.54335 mm against
5.54541 mm in Forest. P3 gives 8.33828 mm against 8.11942 mm. On that
date P3 enters GRNA with conductivity 3.07571e-10 m/s in Rust and
4.35476e-10 m/s in Forest. The largest soil-water differences are +2.03 mm
on P1 and +1.81 mm on P3 on October 22, 2008.

On February 15, 2012 at 24:00 the Palouse channel snow depth is exactly 1 mm
in Forest default REAL. At that depth FROSTN excludes snow from thermal
resistance. The candidate gives a surface temperature of −0.809505 °C and
heat flux of −283.327 W/m² over a 5 mm soil path. Both references print
2.09 mm of frozen water. The same threshold occurs in the P23 sediment
control on 3/52 hour 2 and 3/60 hour 10.

The P23 limited 2/88 replay now routes 79.70469 m³ at 0.009719603 m³/s.
Its second DETACH trial has excess 0.4695104. Holding water at the earlier
79.704895 m³ and 0.009719627 m³/s reproduces excess 0.4695545. Both trials
leave an accepted floor depth of 2952.583 ft and print 67.96 kg at the outlet.

Rust now produces all three original Palouse passes. The six-year run has
2,192 outlet keys with either producer. With Rust passes the Rust, release
and candidate watersheds each sum to 0.28 kg printed export. With Forest
passes all three sum to 0.27 kg. The corresponding Rust raw exports are
0.278467 and 0.268703 kg. The replay reports daily peak time, rate,
transmission loss, storage, signed water balance and sediment separately
for each producer/consumer pairing.

Two post-fire P1 archives exercise the V9002 saturation adjustment without
a lower conductivity limit. On January 1, 2002, incorporate-cerebrum enters
INFPAR at 4.1666676e-6 m/s and leaves at 1.5998314e-6 m/s. Rust computes
1.5998312e-6 m/s. All 8,035 daily and 1,517 outlet records match by date.
On mdobre-arcane-conformation, Forest's near-uniform melt distribution
produces a runoff event on February 13, 1991. Using Forest precision in
EQROOT and DBLEX restores that date and all 2,242 outlet keys across
1980–2024. On October 14, 1980 the Rust peak falls from 4.2883 to
2.9363 mm/h and sediment from 75.053 to 58.793 kg/m. The dated release
prints 2.935 mm/h and 58.763 kg/m.

The archived replay also compares transpiration, soil plus residue evaporation,
and deep percolation. Its `water_history` section uses millimetres over
each individual OFE. From the second day onward it sums precipitation and
runon, subtracts runoff leaving the OFE, lateral flow, evaporation,
transpiration and deep drainage, then subtracts the change in reported soil
and snow storage. This includes Forest irrigation and both models’ tile drainage when
present. Interception carry is outside these reported stores.

On May 11, 2022, P325 OFE 5 receives 2.50 mm of precipitation and exhausts
6.13828 mm of snow water. Rust routes 8.638279 mm of liquid and ends the
day with 947.1296 mm of soil water. The selected Forest reference prints
8.64 and 947.13 mm, respectively. Over six years the largest daily signed
soil-plus-snow residual on OFE 5 is +0.000308 mm in Rust and +0.020053 mm
in Forest's rounded WAT output.

### Forest channel defect regression coverage

The following tests cover the December 10 Forest work packages through `9a5d097fc` on the Rust watershed executable’s supported path (parabolic MC4, 600-second intervals). Run them with `cargo test --workspace --locked`. [Forest work packages and native reproduction drivers](https://github.com/wepp-in-the-woods/wepp-forest/tree/9a5d097fc/docs/work-packages)

| Forest correction | Rust regression and observation |
| --- | --- |
| Channel GRNA soil storage and drainage (`c020c3be8`) | `channel_storage_limits_match_forest_grna_control` checks 15 mm of surface excess at two contributing lengths. |
| Parabolic Manning cache, trace-flow convergence, perimeter and wave speed (`36cd464a6`, `6927a5116`, `414a79d98`, `710bda6dd`) | `manning_cache_tracks_exact_discharge_and_geometry` replays the three element 160 calls. `parabolic_trace_depth_and_perimeter_match_forest_controls` checks rating closure down to the smallest positive binary32 discharge. `parabolic_celerity_matches_manning_rating_curve` checks the derivative. |
| Water-surface width for the fixed-reference Cunge coefficient (`ec1cf4471`) | `native_parabolic_mc4_routes_late_pulse_through_midnight` compares the parabolic equivalent against native WSHCHR at six outlet samples and checks volume for all six days. The Forest work package also exercises a trapezoidal reach. |
| Initially undersaturated sediment in positive lateral inflow (`3e2f2bf3a`) | `top_fed_residual_events_at_matched_water` checks the corrected outlet sediment for two events. |
| Substep storm, partial final recession, and shallow exponential recession (`ec6e8af0f`, `81fa7c9ee`, `9a5d097fc`) | `interval_averages_preserve_event_support_and_return_flow` and `slow_interval_averages_match_native_forest` check delivered volume, sample timing and midnight handling. |

Six work packages address paths outside the Rust executable. Straight-bank depth (`a4b6caa2f`) and dry triangular wave speed (`48e9bf901`) need other cross sections. Dry-node storage (`5399a7214`), midnight peak (`22f588993`), and conservative cell storage and outlet publication (`67da34c4b`) address kinematic-wave routing. Rust checks the shared outlet convention for MC4 in `midnight_only_mc4_export_counts_half_an_interval` and `peak_time_preserves_the_wshchr_endpoint_tie_order`. The impoundment-to-channel handoff (`bfcf5b06d`) requires an impoundment release hydrograph.

For a hillslope feeding a pond directly, the Rust library adds lateral subsurface and tile drainage to inlet water and derives sediment mass from surface runoff. It also computes channel-fed pond inlet volume and peak, including trace flows and minute-sampled SCS hydrograph superposition. It also computes the five incoming sediment fractions and representative
diameters for channel-fed ponds using Forest's corrected WSHIMP calculation
(`f10a09592`). The regression `channel_order_preserves_clay_and_sand_loads`
covers swapped channels, an unequal third inflow and clear water. The library accumulates pond releases over accepted hydraulic steps and limits proposed steps at inlet shutoff and midnight. It also computes sediment-fill
markers and retains each pond’s first fill date. The watershed
executable still rejects impoundment decks pending pond hydraulic and settling
routing.

On the three-year M4 sediment deck (P1/P2/P23), both source modes produced 1,095 daily outlet records. The largest volume change from the prior Rust run occurred at element 4, simulation year 2, day 87. Point sampling changed from 0.26612094 to 0.21228656 m³ and interval averaging from 0.26704857 to 0.21321419 m³ with the same three HBP inputs. Use the M4 sediment replay above to assemble the deck.

MC4 daily storage now carries the sum of cell storage changes on the current routing grid. The native parabolic 100 m³ pulse test checks storage at midnight and export on the next day. Across the 1,095-day M4 sediment replay, the largest absolute printed water-balance residual fell from 0.61 to 0.30 m³ in point mode and from 0.69 to 0.20 m³ in interval-average mode. The outlet discharge and event files matched Rust revision `1a45796` byte for byte.

MC4 outlet transfer includes positive trace samples and accounts for the signed raw outlet and available storage before publishing the daily hydrograph. On the six-metre control, the 71.9999 mL pulse now transfers 31.7711 mL on day 2 and 40.2288 mL on day 3. The regression integrates the downstream samples and checks midnight continuity. On the M4 sediment replay the largest change from `0b28458` was at element 4, year 1, day 231. Outflow changed from 3.0930662 to 2.8893151 m³ in point mode and from 3.0727084 to 2.8686395 m³ in interval-average mode.

### Hourly lateral flow on disturbed hillslopes

Hourly drainage debits layers that contributed drainable water under Forest's
saturated-lateral-flow rule. On P59 (moderately burned tall grass, sandy loam),
OFE 1, 2000 day 11 hour 13, only the bottom layer qualifies. Forest and Rust
previously debited layer 2. The common-input regression reconstructs the six
layer stocks and checks that layer 6 supplies 0.007607 mm while the other five
retain their water. The existing frozen-layer regression checks the case where
an upper layer has saturated support and supplies the flow first.

In the 2000–2099 WEPPpy P59 replay, Rust runoff rose from 11579.596 to
11661.735 mm (parent `4af3d4e`). The largest daily change was +4.296195 mm
on January 1, 2011. Corrected Forest produced 11661.702 mm over the same
36,525 days and 28.66488 mm on that date. The captured deck and native
regression are in Forest's `20261211_hourly_lateral_donors` work-package.

### Roads deposition endpoint

The decreasing-flow solver in the hillslope sediment route bisects the interval
when its first trial has already crossed from deposition to detachment. On the
16-year Roads erosion-road-cap deck (year 8, day 352, OFE 2, segment 2), the
native first trial was x=0.0001. The crossing was x=0.0000466522652. The native
regression checks adjacent single-precision coordinates against an independent
high-precision rate equation. With matched coefficients, the Rust regression
checks the location and exported load against the native result.

Rust parent `a00d819` stopped on a class-supply deficit. The corrected run
completes all 17,532 OFE-days. On that day OFE 2 exports 0.00709597 kg/m in
Rust and 0.007 kg/m in Forest's three-decimal ELEMENT field. On the last OFE
the largest difference across printed ELEMENT dates is 11.001 kg/m (simulation
year 12, day 305, Forest 33.181 and Rust 22.18039). See Forest's
`20261211_roads_deposition_endpoint` work-package for the full-history inputs.

### Roads deposition between negative endpoint rates

On March 13, 2002, OFE 3 of the McMinnville generated-soil Roads fixture
entered a depositing segment with negative rates at both ends. The rate was
positive inside. The hourly replay uses the interior maximum of the
integrating-factor-weighted rate to bracket the first crossing. With the
captured native coefficients the first crossing is at x=0.00012001816 and
the outgoing nondimensional load is 0.00626309, within available supply.
Rust parent `3a5fa40` stopped in the class-supply check on this deck. The
corrected executable completes all 17,532 OFE-days. Across the 825 printed
outlet ELEMENT dates, Forest sediment sums to 78.870 kg/m and Rust to
72.58416 kg/m. See Forest's `20261211_roads_interior_endpoint` work-package.

### Return flow and the approximate peak

When hourly return flow augments an existing storm, the approximate peak and
the excess profile passed downslope now use the maximum augmented interval
rate. The regression replays the native inputs for McMinnville OFE 3 on
November 28, 2001 and December 17, 2015. The matched-input peaks are 60.383
and 45.662 mm/h. In the full 16-year replay Rust produces 60.382 and 6.508
mm/h on those dates. The second event enters peak routing with a different
profile in Rust. Forest's `20261211_return_flow_peak_rate` work-package
contains the native interval series and full-history comparison.

### McMinnville rainfall intensity at the GRNA entry test

On December 17, 2015 (day 351), the McMinnville road received 97.8 mm in
10.3 hours with a CLIGEN peak-to-average ratio of 5.3. Forest STMGET
multiplies this ratio by the mean rain rate before DISAG constructs the
intervals. IRS compared that peak (1.39789663e-5 m/s) with the equivalent
conductivity on OFE 3 (1.38297519e-5 m/s) and ran GRNA. Rust parent
`e936933` compared the largest interval-average intensity with conductivity
and skipped GRNA. The continuous rain branch now uses the STMGET peak
with native REAL rounding. Interval averages still drive infiltration after
the entry test.

Use the three-OFE input archive and staging commands in Forest
`79b90e26e`'s `20261211_return_flow_peak_rate` work-package. Replay the
release executable from day one with `run "$scratch/runs/p1.run" --trace 16 351`.
Over 17,532 OFE-days, the largest outlet peak and sediment changes both
occur on December 17, 2015. Rust peak changes from 6.507708 to 45.662415 mm/h
and sediment from 0.608964 to 4.162326 kg/m. Forest prints 45.662 mm/h and
4.162 kg/m. On the 825 matching outlet ELEMENT dates the sediment totals are
75.004899 kg/m for the Rust parent, 78.558261 for the correction and 80.762
for Forest. Runoff totals are 3811.093981, 3811.165103 and 3809.712 mm
respectively. The largest remaining daily outlet peak and sediment differences
are on January 29, 2004. Forest prints 69.325 mm/h and 0.860 kg/m against
28.040852 mm/h and 0.460024 kg/m in Rust. The P4, P59 and P60 100-year
control CSVs are byte-identical across the two Rust revisions.

### McMinnville perennial soil consolidation and runoff

The daily SOIL consolidation update applies to established perennial cropland
even on days without tillage. Rust parent `6fcc5a4` updated roughness on that
path but used the original layer porosity in INFPAR. The continuous driver now
uses the existing two-layer SoilState update for both perennial and annual
cropland. On November 12, 2008 (day 317), the McMinnville outlet's entering
top-layer stocks agreed to 1e−9 m. Its equivalent-plane suction was
0.00190517970 m in Forest and 0.0019042353 m in the Rust parent. The shared
update gives 0.0019051797 m in Rust and restores the active excess duration
from 632.04614 s to 631.85815 s (Forest 631.85791 s).

Use the three-OFE generated-soil Roads deck and full-history replay commands
in Forest `273fb50d0`'s `20261211_grna_continued_ponding` work-package.
Match WAT by OFE, calendar year and Julian day, and peaks on the outlet dates
printed by ELEMENT. Rust simulation year 1 is 2000.

| Outlet result | Forest | Rust parent | Shared soil update |
|---|---:|---:|---:|
| November 12, 2008 peak (mm/h) | 106.242 | 106.21321 | 106.24189 |
| November 22, 2001 runoff (mm) | 37.656970 | 37.656357 | 37.656963 |
| Total runoff over 5,844 days (mm) | 3811.184650 | 3811.177510 | 3811.184300 |

The largest remaining outlet depth difference is 0.000071 mm on December 8,
2004 (Forest 7.226702, Rust 7.226631). On the 835 printed outlet dates the
largest peak difference is 0.000566 mm/h on December 31, 2005 (Forest 1.244,
Rust 1.2434343). Forest prints peaks to 0.001 mm/h. Rust reports zero outlet
peak on all other dates. Across the 100-year P4 control, the maximum daily
runoff difference falls from 0.331120 mm to 0.000129 mm. P59 and P60 retain
maximum differences of 0.000351 and 0.000188 mm.

The focused test `established_perennial_consolidates_before_the_first_storm`
starts the bundled perennial example with loose soil and a warm first storm.
Both models receive the same management and rain. Forest prints 31.730 mm
of runoff and an 82.668 mm/h peak. The Rust parent gave 36.940 mm and
76.357 mm/h. The corrected executable matches both native printed values.

### Interrill sediment before the first routing grid point

On May 14, 2034 (year 35, day 134), the single-OFE P4 disturbed hillslope
had zero incoming sediment. The first slope segment crossed critical shear
at relative distance 0.00877123605, before the first output point at 0.01.
Below critical shear, the load increases at the interrill supply rate until
it reaches transport capacity. Forest EROD returned dimensionless load
0.0000447099337 at the crossing. Rust parent `14d1da7` returned zero because
the interval contained no grid point. Rust now carries this load into the
next interval, including when capacity is reached before the next grid point.
The bounded regression checks the native P4 inputs and a capacity crossing
inside an interval whose endpoints both support the incoming supply.

Stage P4 (high-severity burned forest on clay loam), P59 and P60 with WEPPpy
`06a458221`'s disturbed matrix. Use the 2000–2099 McKenzie climate, generated
V9002 soils, original management, pmetpara.txt and hourly balance sidecar.
Build with `cargo build --release --locked`. Replay each native and Rust
hillslope from day one. Compare ELEMENT SedLeave, printed to 0.001 kg/m, with
daily CSV sed_leave_kg_m by OFE, calendar year and Julian day (year 1 is
2000). Forest reference is `273fb50d0`.

| P4 sediment (kg/m) | Forest | Rust parent | Corrected Rust |
|---|---:|---:|---:|
| May 14, 2034 | 29.310 | 29.163562 | 29.309530 |
| Sum on all 5,769 printed dates | 6859.791 | 6859.470250 | 6859.765208 |

The largest remaining P4 difference is 0.005131 kg/m on December 31, 2060
(Forest 16.753, Rust 16.747869). The largest P59 difference is 0.000391
kg/m. P60 and the three-OFE McMinnville Roads deck agree to Forest's printed
precision on all matched sediment rows. On McMinnville's 835 printed outlet
dates Forest sums to 78.555 kg/m and Rust to 78.552332 kg/m.
