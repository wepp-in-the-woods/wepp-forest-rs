# Production CLI and environment governance · 18 December 2026

**Implemented and verified on `short-storm-peaks`.** Parent
`fdebd3994bdb491050bc398b9433fe29cc34c9fa`. Diagnostic separation
`8b15fcb`. Production implementation and maintained callers
`e2cde1a887980336384712c13665717793669e8a`. No release or deployment.

## Decision

A run file, its referenced inputs and the model revision determine the
science, identifiers and products of each simulation. Use one key per
choice. Reject unknown and duplicate keys and remove superseded arguments
even when the values agree. There is no precedence order. Keep defaults
and validation in the typed readers. See [agent guidance](../../../AGENTS.md#production-cli-and-environment-governance)
and the [v1 contracts](../../run-files/v1/README.md).

Use arguments for commands, paths and destinations. The standalone
`infiltration` calculation takes its four operands directly and has no
run file. The complete production flag list follows.

| Scope | Accepted flags | Effect |
| --- | --- | --- |
| Executable | `--help`, `-h`, `--version`, `-V` | Print usage or version and exit |
| `capabilities` | `--json` | Print machine-readable capabilities |
| `run` | `--trace YEAR JULIAN_DAY` | Print diagnostics for one simulation date to stderr |
| `watershed` | `--threads N` | Schedule work on 1–16 workers, default available CPUs capped at eight |

Other commands accept no flags. A new flag needs an operational purpose,
no corresponding run-file field and tests showing identical scientific
outputs. Avoid runtime environment variables. The executable does not
consult them for model behavior, diagnostics, report selection or scratch
placement. Build settings, test fixtures, archived executables and
standalone diagnostic options are outside that interface.

## Migration

**Chemistry is off unless the hillslope has a `[water_quality]` table.**
Update environment-only launchers before using the new build. Old
variables are ignored, including when valid. Obsolete CLI forms fail.
The optional keys extend TOML v1. Pin the executable when replaying an
old invocation since prior readers can reject the new keys.

| Previous control | Current location or command |
| --- | --- |
| Positional hill IDs in batches and `write-pass` | Hillslope `hillslope_id`. Use `hillslopes DIR FILE ...` or `write-pass FILE > H1.hbp` |
| `hillslopes --write-pass` | Set `outputs.pass = "H1.hbp"` for hill 1. Omit for tables alone. The streaming command always emits its pass on stdout |
| `run --parquet DIR ID` | Use `hillslopes DIR FILE` and omit `outputs.pass` for the same tables |
| `run --output VIEW` | Hillslope `outputs.csv_view`, default `daily` |
| `--forest-sources` on writers | Hillslope `outputs.pass_layout = "forest_sources"`, default `standard` |
| `--forest-sources` on readers | Watershed `inputs.pass_layout = "forest_sources"` for SRC3. Omission uses producer detection with standard fallback |
| `watershed --interval-average` | `routing.source_sampling = "interval_average"`, default `point` |
| `watershed --sediment MODE` | `routing.sediment_mode` accepts `auto` (default), `daily`, `runoff` or `hourly`. Explicit SRC3 requires daily sediment |
| `watershed --parquet` | Watershed `outputs.format = "parquet"` (default) or `"text"` |
| `WEPP_WQ_CONFIG` | Hillslope `water_quality.config`, required when the table is present |
| `WEPP_WQ_BUDGET_FILE`, `WEPP_WQ_LAYER_FILE`, `WEPP_WQ_CARBON_FILE`, `WEPP_WQ_SURFACE_FILE` | `budget`, `layers`, `carbon`, `surface` under `[water_quality]`, respectively |
| `WEPP_MC_TRACE`, `WEPP_CHANNEL_SEDIMENT_TRACE`, `WEPP_CHANNEL_FROST_TRACE`, `WEPP_CHANNEL_RECESSION_TRACE` | Boolean `mc4`, `sediment`, `frost`, `recession` under watershed `[outputs.trace]`, all default false |
| `TMPDIR` for pass storage | Scratch files use the output filesystem |
| Experimental watershed `[short_storm]` | Remove the table. Use [the diagnostic](../../short-storms.md) with `--seconds`, `--check-spacing` and `-o` or `--output` |

Use distinct new WQ report files for each hillslope and run. Resolve
these paths against the hillslope TOML directory. The default ledger is
beside the manifest with extension `.wq.csv`. See the
[Indian Head example](../../user-guide.md#water-quality-on-continuous-hillslopes).
The water-quality manifest retains its own relative input paths.

## Verification

Run from the candidate checkout with Cargo and Python with PyArrow.
The [comparison](compare.py) uses a temporary directory and staged deck
copies. Give it the two release binaries in parent, candidate order.

```sh
work=$(mktemp -d)
mkdir "$work/parent"
git archive fdebd3994bdb491050bc398b9433fe29cc34c9fa | tar -x -C "$work/parent"
(cd "$work/parent" && cargo build --release --locked --bin wepp-forest-rs)
cargo build --release --locked --bin wepp-forest-rs
parent="$work/parent/target/release/wepp-forest-rs"
bin="$PWD/target/release/wepp-forest-rs"
python3 -B docs/work-packages/20261218_production_cli/compare.py "$parent" "$bin"
cargo fmt --all -- --check
cargo test --workspace --locked
python3 -B -m unittest discover -s tools
python3 -B tools/test_subhourly.py -v
```

- Rust passed 572 tests with four ignored. All 46 Python tests passed,
  including the seven subhourly checks. Regression coverage includes
  stale arguments, invalid and duplicate keys, conflicting pass layouts,
  trace isolation and inherited chemistry variables.
- Grand Lake ran a full year with one parent worker and eight candidate
  workers. The candidate inherited invalid values for all ten retired
  variables. Default routing used the 20 mm, 120 s pulse at 540 s.
  Daily, runoff, hourly and SRC3 with interval averaging used the ordinary
  example. All five comparisons were byte-identical across passes, tables,
  manifests, requested reports, boundary CSV and watershed stderr. The
  hillslope trace left the daily CSV unchanged.
- Indian Head 2017, source Forest `4c46152ccd91a7de8a55fc417b9dbc20814c527e`,
  produced identical daily, budget and layer files with 365, 730 and
  7,300 data rows. `tools/replay_wq.py` with the parent as baseline,
  `tools/replay_surface.py` and default `tools/replay_coupled_decks.py`
  passed on the pinned histories. The numeric reader permits the documented
  empty `peak_5min_mm_h` field and checks the remaining values for finiteness.
- The [short-storm replay](../20261218_short_storm_peaks/package.md#replay)
  with `--check-spacing` matched `52313835a679d771accaf5dee5877b4519953d2b`
  byte for byte on the 540 s case at 600 s, 10 s and 10 s with twice the
  cell limit. Only `run.txt` build and runtime metadata differed.

## Existing comparison limits

- `python3 -B tools/replay_m4.py ../wepp-forest NEW_DIR` stops in
  `baseline-rust-forest`. Forest `wepp_261207` at
  `b96bfced25b7388e930100693f5549df93375a99` rejects the HBP 2.2 minor
  version on H1. Both Rust revisions wrote identical H1–H3 passes and
  reproduced that rejection. Routing those passes in Rust with one
  worker and text output matched all three years of reports and all
  21,021 lines of frost and recession traces.
- Running `tools/replay_coupled_decks.py ../wepp-forest NEW_DIR --calibration docs/work-packages/20261212_coupled_calibration/wheat.toml`
  reaches the historical root-carbon assertion. On Indian Head spray,
  OFE 1, 2017 day 241, both Rust revisions give 367.063707 kg C/ha
  across layers against 367.032160 expected by the check. Daily, carbon,
  budget and layer files match byte for byte. The historical assertion
  remains intact. Investigate the earlier change in the calibrated
  history separately before updating that reference.

**Next action.** Use the migration table when updating external launchers
and preparing the next release. Check chemistry activation explicitly.
Keep historical comparisons tied to their recorded revisions.
