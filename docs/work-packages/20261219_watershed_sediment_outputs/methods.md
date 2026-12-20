# Execution and measurement

Build from repository root with `cargo build --release --locked --bin wepp-forest-rs`. Use a separate checkout and Cargo target directory per variant. Copy the finished binaries into a scratch directory under the labels below.

| Label | Source |
| --- | --- |
| baseline (A) | `bdee4d2`, optimized 1.3.1 watershed routing |
| B | `a9d3d4f` with `src/interchange/schema.rs` and `src/interchange/watershed.rs` from `5bc0715` for the final typed daily schema |
| C1 | `5bc0715` with the [annual checksum patch](annual-checksum.patch) applied using `git apply`. The accumulated outlet mass for each hill and year is consumed in ID order. |
| D1 | `5bc0715` with both production reports |
| P | `5bc0715` with the separate [source occupancy probe](occupancy.patch) applied using `git apply` |

The nominal and wide fixtures are the [connected 1,000- and 50,000-hill histories](../20261219_hbp_read_ahead/annual-scan.md#three-year-scale-decks). For the daily comparison, stage the nominal project in scratch with identical inputs and append `[routing]` and `sediment_mode='daily'` to the watershed TOML. The long case is the [archived extensional-deepness history](../20261219_extensional_routing/package.md). Inputs are identified by the [deck and recursive input hashes](input-digests.txt). `input_identity.py` hashes the TOML and the relative name and content digest of each input in sorted order.

Run the [benchmark](benchmark.py) into a fresh root on local storage. The example below assumes `pkg` points to this package, `bin` contains the builds above and `nominal` names the watershed TOML. Run the same command for the daily deck with a distinct case name.

    python3 "$pkg/benchmark.py" final-hourly "$nominal" "$bin" "$dest" \
      --models baseline B C1 D1 --threads 8 --cpu-list 16-23 --pass-mib 512

For the long and wide controls and candidates, select `--models baseline D1 --repeat 1 --threads 16 --cpu-list 0-15`. Use 1,024 MiB for the long archive and 4,096 MiB for the wide fixture. Use fresh output directories, shared filesystem cache and no cache eviction. The nominal trials alternate forward and reverse order. CPU affinity is constant within each comparison. Separate series can overlap on distinct physical cores of the same host, which shares memory bandwidth, storage and other users' workload. Treat small time differences within the observed run-to-run spread accordingly.

Use the [artifact check](check.py) with the two run directories and the resolved mode. Add `--checksum-stderr` with the corresponding C1 stderr on the nominal runs. The check reads all rows of both new reports, compares existing artifacts and terminal diagnostics by hash, compares the two denominators with LOSS and verifies R3 stock closure. It also checks total attributed hillslope mass against supplied sediment minus terminal bed and suspension on decks without an optional storage CSV.

    python "$pkg/check.py" "$dest/final-hourly-baseline-1" "$dest/final-hourly-D1-1" hourly \
      --checksum-stderr "$dest/final-hourly-C1-1/stderr"
    python "$pkg/rollover.py" "$bin/D1"
    python "$pkg/layouts.py" "$bin/D1" "$historical_hbp_fixture_directory"

The rollover fixture uses a separate January storm on the channel footprint and a zero loose-bed pickup threshold. These controlled inputs allow material to remobilize after a year boundary with zero contemporary hillslope export. The layouts script uses the hourly and SRC3 shards from the [HBP fixture manifest](../20261216_wepppyo3_hbp22/fixtures.sha256). Both scripts stage private copies. Run the Rust workspace and Python tool tests with the current debug CLI.
