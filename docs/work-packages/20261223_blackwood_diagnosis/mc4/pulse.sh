#!/usr/bin/env bash
# Run from the repository root with a fresh scratch directory.
set -euo pipefail
repo=$PWD
here=$(cd "$(dirname "$0")" && pwd)
old=$repo/docs/work-packages/20261222_s8_blackwood/calibration/mc4/isolated
rev=4587bff76786f90c2289cb1a80aa50fc3dafd5de
mkdir "${1:?pass a new directory}"
cp -r "$old" "$1/probe"
cd "$1/probe"
for input in width.slp pw0.str pw0.chn; do gzip -dc "$input.gz" > "$input"; done
sha256sum -c inputs.sha256
sed '/^fn run_case(/,$d' "$old/src/main.rs" > src/main.rs
cat "$here/pulse.rs" >> src/main.rs
cp "$here/volume.rs" "$here/check.rs" src/
echo 'method,case,n,crest,rise_s,step_s,input_m3,out_m3,stock_m3,residual_m3,lag_s,peak,peak600,us' > ../pulses.csv
for step in 600 120 60 30 15 10 5; do
    "$repo/.venv/bin/python" -B extract.py "$repo" "$rev" "$step"
    cmp production.sha256 "$old/production.sha256"
    cargo run --release --offline --locked >> ../pulses.csv
done
