#!/usr/bin/env bash
# Manual GW6 only. Run from the repository root with the GW0 and GW5 archives.
set -euo pipefail
F=$(realpath "${1:?GW0 directory}")
A=$(realpath "${2:?GW5 directory}")
T=$(realpath "${3:?fresh scratch directory}")
P=$PWD/docs/work-packages/20261228_groundwater
G=$P/gw6
C=$T/code
py=$PWD/.venv/bin/python
mkdir -p "$T"
mkdir "$C"
export TMPDIR=$T
git archive 25c48186 Cargo.lock Cargo.toml src third_party examples | tar -x -C "$C"
for f in docs tests README.md tools diagnostics; do ln -s "$PWD/$f" "$C/$f"; done
ln -s "$F/baseline" "$T/baseline"
(
 cd "$C"
 git apply "$P/gw5/writer.patch"
 cp "$P/gw5/projection.rs" src/continuous/parquet/
 git apply "$G/connect.patch"
 cp "$G"/{connected,groundwater_reports,groundwater_restart}.rs src/
 cargo fmt --all --check
 cargo build --locked --release
 cp target/release/wepp-forest-rs "$T/candidate"
 cargo test --locked --workspace
 cargo test --locked --lib gw6_ -- --nocapture --test-threads=1 > "$T/probes.log"
)
WEPP_FOREST_TEST_BIN=$T/candidate "$py" -B -m unittest discover -s tools
"$py" -B "$G/stage.py" "$F/scale/runs" "$T"
"$A/candidate" hillslopes "$T/output" "$T"/runs/hill*.toml --threads 14 2>"$T/hill.log"
"$A/candidate" hillslopes "$T/paired" "$T"/runs/legacy*.toml --threads 14 2>"$T/legacy.log"
"$py" -B "$G/receipt.py" "$T" "$A/candidate"
"$py" -B "$G/passes.py" "$T"
"$py" -B "$G/cases.py" "$T" "$A/candidate"
(
 cd "$C"
 git apply "$P/gw4/hourly.patch"
 cargo build --locked --release
 cp target/release/wepp-forest-rs "$T/hour"
 git apply -R "$P/gw4/hourly.patch"
)
for i in 1 2 3; do
 "$T/hour" write-pass "$T/runs/hill$i.toml" > "$T/hour-$i.hbp" 2>"$T/hour-$i.log"
 cmp "$T/hour-$i.hbp" "$T/output/H$i.hbp"
done
"$py" -B "$G/diagnostics.py" "$T"
"$py" -B "$G/bench.py" "$T" "$F"
"$py" -B "$G/analyze.py" "$T" "$F"
for file in dry-limit timing sources balances comparison control-spill pulse-spill; do
 cmp "$G/$file.csv" "$T/$file.csv"
done
