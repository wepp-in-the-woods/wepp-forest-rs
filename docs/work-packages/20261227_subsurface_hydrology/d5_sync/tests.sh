#!/usr/bin/env bash
set -euo pipefail
z=$(realpath "$(dirname "$0")")
work=$(realpath "$1")
dest="$work/checks"
mkdir "$dest"
cp -R "$work/model"/{src,third_party,Cargo.toml,Cargo.lock,examples} "$dest"
cat "$z/tests.rs" >>"$dest/src/continuous/coupled_soil.rs"
git archive 69ba651b docs/work-packages/{20261212_alfalfa_frost,20261212_tile_inlet,20261213_hourly_tile,20261213_sediment_precision} | tar -x -C "$dest"
cd "$dest"
echo partial >study-arm
echo room >trial
cargo test --locked --lib -j 4 -- sync_ --nocapture --test-threads=1 >test.log 2>&1
grep '2 passed; 0 failed' test.log
{ echo bottom_mm,fin_m,frozen,basal_m,return_m,excess_m,error_m; sed -n 's/^.*CASE,//p' test.log; } >"$work/receiver.csv"
test "$(wc -l <"$work/receiver.csv")" = 33
