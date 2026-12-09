# wepp-forest-rs

A translation-first Rust port of WEPP Forest. The executable reads hillslope inputs, builds daily storm forcing and replays the P23 runoff event from captured winter and soil state.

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

The audited openWEPP default branch is the ecohydrology reset. Its own plan distinguishes active baseline qualification from the later work preserved on archived main. The three imported crates contain 25,852 lines of Rust including their tests, and their sources are unmodified at the pin. License and attribution travel with them under `third_party/openwepp`. [openWEPP source](https://github.com/rogerlew/openWEPP/tree/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/crates) · [Reset and archive history](https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/docs/specifications/ecohydrology-incremental-delivery.md) · [Bun rewrite](https://bun.com/blog/bun-in-rust) · [Bun implementation PR](https://github.com/oven-sh/bun/pull/30412)

## Roadmap

The next target is a continuous single-OFE hillslope that generates the entering state for P23. [Translation roadmap](ROADMAP.md)

The Forest reference and the four example input files are pinned to the upstream default branch at `b96bfced25b7388e930100693f5549df93375a99`. Its `newton.for` uses bracket expansion and bisection despite its historical name. The Rust solver preserves the numerical branches and omits the optional Fortran warning-file probe. [Forest source](https://github.com/wepp-in-the-woods/wepp-forest/tree/b96bfced25b7388e930100693f5549df93375a99/src)

## Compare with the running Fortran model

On Linux x86-64, point the helper at a WEPP Forest clone containing the pinned commit and give it a new output directory.

```sh
python3 tools/replay_p1.py ../wepp-forest /tmp/wepp-rs-p1-first-run
```

This runs the pinned release binary `wepp_261207_hill` (SHA-256 `3679bc0e6b9d33338d1e6f7ca3cc6799e6f3c4f41692b4c922874fda961e2ef7`) on the same four inputs with the original run control and side files. It joins Rust forcing to the legacy WAT rows in calendar order and checks precipitation at WAT's printed precision (0.01 mm). The initial replay matched all 1,095 dates. The helper retains both outputs, including the legacy runoff, soil-water and erosion files for subsequent translations. Storm duration and peak intensity currently have Rust output only.
