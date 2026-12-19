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
