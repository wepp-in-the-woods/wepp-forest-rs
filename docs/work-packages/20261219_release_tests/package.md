# Keep routine release checks bounded

**December 19, 2026 UTC.** The [routine test scope](../../dev-infrastructure.md#routine-test-scope)
applies to Linux CI and the Linux job of the native build matrix. Keep the
workspace tests, packaged examples, target comparisons and Cargo checks.
Review step timings after changes that add substantial work to a gate.

## Why split the Python suite?

The [1.2.2 build](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/50457721015)
spent 131 seconds in the Linux Python step. Its three native jobs spent
only 4–5 seconds each staging and exercising the candidate pairs. The
[subhourly diagnostic](../../subhourly.md#maintain-and-verify-the-harness)
compiles a patched copy of Git HEAD and exercises a century of hourly
history. Setting the CLI path saves a baseline build, but the diagnostic
still needs its own executable.

Starting from `e04d156`, the five model replays moved to
[`subhourly_replays.py`](../../../tools/subhourly_replays.py). The
[discovered tests](../../../tools/test_subhourly.py) cover cache tampering,
invalid steps and existing destinations. The direct harness command retains
all seven checks. Changes to clock or erosion timing, breakpoint handling
or the diagnostic itself warrant running the replays explicitly.

## Local verification

From the Git checkout root with the debug and release CLIs built, run

```sh
cargo test --workspace --locked
cargo build --release --locked
WEPP_FOREST_TEST_BIN="$PWD/target/debug/wepp-forest-rs" python3 -B -m unittest discover -s tools
export WEPP_FOREST_TEST_BIN="$PWD/target/release/wepp-forest-rs"
python3 -B -m unittest discover -s tools
python3 -B tools/subhourly_replays.py -v
python3 -B tools/test_subhourly.py -v
```

Both discovery runs passed 42 tests with a rejecting Cargo stub first on
PATH. Neither invoked it. The debug and release runs took 9.36 and 3.56
seconds respectively. The five replays and the full seven checks also
passed with cached builds. The workspace passed 588 tests including all
four Rust clock tests. Four external histories remained ignored. Timings
describe these runs only. No test asserts elapsed time.

## Hosted results

At `99811ee`, [PR CI](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/50460034953)
finished in 88 seconds and [native qualification](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/50460032748)
in 318 seconds. Both Linux Python steps took three seconds and discovered
42 tests with one documentation tooling skip. Windows finished last.
[Main CI](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/50460565624)
passed in 79 seconds at `58d1369`. See [release test governance](../../release-test-governance.md)
for how to use these timings when reviewing future additions.

## Local Python environment

The [uv setup](../../python.md) uses Python 3.12 and a dependency-free
default. With uv 0.9.5 and CPython 3.12.3 on Linux x86-64,
`uv lock --check` passed and `uv sync --locked` installed no third-party
packages. Routine discovery passed all 42 checks with both debug and
release binaries. The hosted workflows still use the standard library
directly.

Each optional group was synced individually and exercised. The connected
storm audit checked 365 days and 79 fields. The 261219 figure script
rendered five PDFs from the tracked CSVs in scratch. Rasterio round-tripped
a small in-memory GeoTIFF and cffconvert validated `CITATION.cff`.
`uv sync --locked --all-groups` followed by `uv pip check` passed.

On Forest, importing DuckDB 2.0.1 raised SIGILL. DuckDB 1.5.6 passed the
same import, a query and the report audit. Repeat these checks on Forest
before widening the dependency range. Keep pinned downstream extensions
and historical study environments separate.
