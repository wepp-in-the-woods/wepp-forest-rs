# wepp-forest-rs

A translation-first Rust port of WEPP Forest. The executable runs the delicate-game P1 and P23 hillslopes and the three-OFE P11 hillslope from day one. It reports daily water balance, rill width and event sediment delivery.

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

## Continuous hillslope replay

Run these commands from the Rust checkout. The Python comparator requires Linux x86-64 and a local Forest clone containing the reference commit. Give it a fresh destination for each run.

```sh
cargo build --release --locked
target/release/wepp-forest-rs run examples/delicate-game/p1.run > p1-daily.csv
python3 tools/replay_continuous.py ../wepp-forest /tmp/wepp-rs-m2-results
target/release/wepp-forest-rs run /tmp/wepp-rs-m2-results/p23/runs/p23.run --trace 1 94 > p23-daily.csv 2> day94.trace
python3 tools/replay_event.py
cargo test --workspace --locked
```

The comparator extracts both full decks, their side files and the pinned executable from Forest Git. Each reference simulation has its own run and output directories. Rust reads only the inputs. The comparator checks the complete set of (OFE, simulation year, Julian day) keys, finite values, positive-Q dates and the day 94 event intervals. Add `--require-match` to make a field outside tolerance return a failing exit status.

### M3 erosion and multi-OFE replay

Run `python3 tools/replay_m3.py ../wepp-forest /tmp/wepp-rs-m3-results` with a fresh destination. Inside it, each deck has a separate Forest output directory and Rust daily, element and outlet CSVs. Run a deck directly with `wepp-forest-rs run DECK.run --output daily|element|outlet` (choose one output). The element view includes all OFEs on hillslope event dates and on the first and fifteenth of each month. Outlet records retain kg/m precision even when Forest EBE rounds to zero. The replay checks the September 2013 water transfers and all three element sediment values, and reports full-history differences. Add `--require-match` to enforce every numerical tolerance.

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

P23, OFE 1, year 1, day 94 receives 4.20 mm precipitation. The openWEPP adapter reads that day from the original climate deck. Forest DISAG selects the captured winter melt distribution for infiltration. Five equal melt hours produce a constant intensity. IDAT subtracts residue interception and IRS enters GRNA because the melt intensity exceeds effective conductivity. Depression storage clamps to zero. NEWTON solves the ponded intervals. REID accumulates the positive excess duration and QINF reduces 0.239420682 mm storm runoff to 0.04380913 mm daily WAT Q. The IR_WB_PRE and IR_WB_POST observations agree.

The comparator checks interval times to 0.0001 s and each depth to 0.00005 mm, allowing several 1e-8 m NEWTON bracket widths for default REAL arithmetic. It reads the interval and daily references separately from the entering operands in `examples/p23-day94/state.rs`.

To regenerate the reference, run `bash tools/capture_p23.sh /path/to/wepp-forest /tmp/p23-capture` with a new destination. The script extracts Forest b96bfced, builds with gfortran, runs both hillslope executables from day one, and compares their target WAT rows. In `wepp_hill.log`, the MELT through ROUTE records for the event give the operands and interval depths. The complete run uses `tests/fixtures/delicate_game_pw0/runs/p23.run`. The Rust fixture retains its climate header and April 4 record.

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

The Forest reference and the four example input files are pinned to the upstream default branch at `b96bfced25b7388e930100693f5549df93375a99`. Its `newton.for` uses bracket expansion and bisection despite its historical name. The Rust solver preserves the numerical branches and omits the optional Fortran warning-file probe. [Forest source](https://github.com/wepp-in-the-woods/wepp-forest/tree/b96bfced25b7388e930100693f5549df93375a99/src)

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

The command builds with Cargo, copies only the inputs into a new directory, simulates three hillslopes, and routes their passes. The individual commands are `wepp-forest-rs write-pass p3.run 3 > ../output/H3.hbp` and `wepp-forest-rs watershed pw0.run NEW_OUTPUT_DIR`. The binary writes schema 2.0 zlib blocks with 366 slots per year. The router reads physical dates, orders the left, right and top hills by the structure file, and writes daily channel water balance, timestep discharge and `water_events.csv`. The CSV contains unrounded outlet volume, peak and sediment, plus inlet sediment and channel exchange. Water volumes are in m³, flow rates in m³/s and sediment masses in kg.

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

**Supported channel.** The two decks use element 4, MC4, a 600 s timestep and Forest's default shape override. Water routing uses the parabolic Manning section, interval and exponential hillslope inflows, and carryover of interior discharge across grid changes. Sediment routing distributes the lateral load over ten segments and checks class transport capacity and critical shear. The pinned P23 probe found zero detachment or material deposition in those segments. On year 3/day 153 all five outlet classes exited through case IV. The Rust command reports an error for channel bed detachment or sediment overload. General eroding or depositing channels require separate validation.
