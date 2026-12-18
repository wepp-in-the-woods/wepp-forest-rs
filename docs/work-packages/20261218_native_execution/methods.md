# Reproducing the native execution checks

[Results](package.md) · [Supervisor contract](../../run-files/v1/batch.md)

## Verification

Run in the campaign worktree with Bash, Linux, Cargo, Python 3, a C compiler and the adjacent Forest Git objects. Keep scratch on a local filesystem. The recorded parent was built at clean checkout and saved as `target/parent` before editing. The archive commands below make another independent parent. Absolute paths, toolchain and build flags can affect local binary hashes.

```bash
set -euo pipefail
mkdir -p target
s=$(mktemp -d "$PWD/target/qualification.XXXXXXXX")
p=$PWD/docs/work-packages/20261218_native_execution
py=/home/workdir/wepppy/.venv/bin/python
forest=/home/workdir/wepp-forest
mkdir "$s/base"
git archive 8c0b4a398dea1ea19add5a02f408e53e3ebe7803 | tar -xC "$s/base"
(cd "$s/base" && cargo build --release --locked --bin wepp-forest-rs)
base="$s/base/target/release/wepp-forest-rs"
cargo fmt --all -- --check
cargo test --locked --test run_files --test parquet
cargo test --workspace --locked
cargo build --release --locked --bin wepp-forest-rs
python3 -B -m unittest discover -s tools
target/release/wepp-forest-rs capabilities --json
bin=$PWD/target/release/wepp-forest-rs
sha256sum "$base" "$bin"
python3 -B "$p/baseline.py" "$base" "$s/before"
python3 -B "$p/baseline.py" "$bin" "$s/after"
```

The 46 Python tests passed. During verification the spacing fixture intermittently missed different same-sized contents. On the untouched parent archive, two of four invocations of `python3 -B -m unittest discover -s tools -p test_short_storm.py` failed at the same assertion. An isolated pair of writes with identical mtime gave a stale true result from `filecmp.cmp(..., shallow=False)` and false immediately after clearing its cache. Test-only commit 1847c32 clears the cache between the two simulated invocations. Ten consecutive focused runs and the full Python suite passed. The diagnostic implementation and its acceptance condition were unchanged.

## Scientific and interruption matrix

Use the [revision 3](../20261218_water_quality/package.md) fixtures from Forest 4c46152ccd91a7de8a55fc417b9dbc20814c527e. Both binaries support WQ v2. Reuse the revision 3 helpers for paired files, rotations, fixture rendering, arithmetic and coverage. Its historical expectation that the parent rejects WQ output selection applies only to its original revision.

```bash
python3 -B tools/replay_wq.py "$forest" "$s/wq0" --binary "$base" --washington
python3 -B tools/replay_wq.py "$forest" "$s/wq1" --binary "$bin" --washington
"$py" -B "$p/compare.py" "$base" "$bin" "$s/wq0" "$s/wq1" "$s/checks" >"$s/check.log"
awk '/^inputs /{print $3"  "$2}' "$s/check.log" | diff "$p/../20261218_water_quality/inputs.sha256" -
d=target/release/deps
contract=$(echo "$d"/libwepp_forest_input_contract-*.rlib)
rustc --edition 2024 -O "$p/passes.rs" -L "$d" --extern openwepp_input_contract="$contract" -o "$s/passes"
for mode in parent default one two four repeat; do
    run="$s/checks/$mode"
    "$s/passes" "$run"/{examples/run-files/output,output}/*.hbp >"$run/readback"
    diff "$s/checks/parent/readback" "$run/readback"
done
python3 -B "$p/recovery.py" "$bin" "$s/checks/parent" "$s/recovery"
```

Use a clean target for the single contract rlib above. The mixed fixture uses ID 1 Pullman for a long first hill, ID 3 for a second pesticide, ID 7 daily, ID 8 off without a pass and ID 11 with OFE and layer detail. The HBP reader visits 366 slots per simulated year. Check actual dates in the tables. Readback columns are ID, version, OFE count, years and visited slots.

```text
1 2.2 1 1 366
1 2.2 1 30 10980
11 2.2 3 3 1098
3 2.2 1 3 1098
7 2.0 1 3 1098
```

[recovery.py](recovery.py) compiles a test-only shared object in scratch and preloads it only for specific disposable subprocesses. It uses real write and link calls, a forced crash and signal delivery. It intentionally leaves partial working files for inspection. No production environment setting activates these faults. [consumer.py](consumer.py) drains stdout and stderr, checks framing and counts and challenges each advance with a duplicate. Its offline event lists and captured logs are test evidence. A worker can process records incrementally and retain maxima per active hill.

## Manual Blackwood

Follow the [archive procedure](../20261218_hydrograph_routing/methods.md#blackwood). Verify both digests and every archived entry. Only copy runs. Regenerate passes in private directories with the current syntax and reverse lexical input order for candidates. Do not add this replay to CI.

```bash
archive=$(realpath ../wepp-forest-rs-remobilization-r3-candidate/target/outcrop/current)
(cd "$archive"
 echo '9cb5aebe2517058ed55430944ea21481ec51fd033d18a8171ece2a1aad94c3d9  SHA256SUMS' | sha256sum -c -
 sha256sum --quiet -c SHA256SUMS
 cd runs
 test "$(find . -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum | sha256sum | cut -d' ' -f1)" = 6157316233376f02cb191826f016b75763dcd13dbfc7637b6a7480fd2f7e14aa)
for n in 0 8 16 1; do
    mkdir "$s/b$n"
    cp -r "$archive/runs" "$s/b$n/"
    (cd "$s/b$n"
     if [ "$n" = 0 ]; then
        /usr/bin/time -v -o time "$base" hillslopes output runs/p[0-9]*.run.toml >stdout 2>stderr
     else
        python3 -B "$p/consumer.py" "$bin" --threads "$n" --progress-json
        diff -qr output "$s/b0/output"
     fi)
done
"$py" -B "$p/compare.py" "$s/b0/output" "$s/b8/output"
rustc --edition 2024 -O "$p/../20261218_hydrograph_routing/decode.rs" -L "$d" \
  --extern openwepp_input_contract="$contract" -o "$s/decode"
for n in 0 8; do
    exe=$bin
    if [ "$n" = 0 ]; then exe=$base; fi
    (cd "$s/b$n"
     "$s/decode" output/H*.hbp | sha256sum >decoded
     /usr/bin/time -v -o route-time "$exe" watershed runs/pw0.run.toml reports --threads 6 >route-out 2>route-err)
done
diff "$s/b0/decoded" "$s/b8/decoded"
diff -qr "$s/b0/reports" "$s/b8/reports"
cmp "$s/b0/route-err" "$s/b8/route-err"
python3 -B "$p/bench.py" "$bin" "$s/b8/runs" "$s/checks/parent" "$s/bench"
```

Wall time starts before process launch. The Linux consumer records peak RSS from wait4 and logical output bytes from the resulting files. Diagnostic CSVs are counted separately. Measure advance gaps from monotonic receipt times, comparing increasing counters for the same stage and hill, and successive new table names for finalization. File paths change event byte counts. Scheduling changes wait counts.
