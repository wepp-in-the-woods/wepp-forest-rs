#!/bin/bash
# Reuse the R4c field comparison against the exact passes in each routed generation.
set -eu
script=$(realpath "$(dirname "$0")/../r4c")
x=$(realpath "$1")
w=$(realpath "$2")
mkdir -p "$w/daycheck/before" "$w/daycheck/results"
cd "$w/daycheck"
ln -s "$w/code" srcbase
git -C "$script" show e6593dd4:src/pass_store.rs >before/pass_store.rs
cp "$script/build_probe.sh" .
sed 's/0\.\.1728/0..2592/;s/i\.\.1728/i..2592/;s/if j % 2 == 0 { "A" } else { "D0" }/["A", "D0", "D1"][j % 3]/;s/(1 + j \/ 2)/(1 + j \/ 3)/;s/{h}\/pass.hbp/output\/H{h}.hbp/' "$script/probe.rs" >probe.rs
mkdir A D0 D1
# Use the original R4c build procedure without copying the original probe back over it.
sed -i '/^cp .*probe.rs/d' build_probe.sh
bash build_probe.sh "$PWD"
./probe "$x" "$PWD" carryover
cmp results/carryover.csv "$script/results/carryover.csv"
./probe "$x/network" "$PWD" 16
