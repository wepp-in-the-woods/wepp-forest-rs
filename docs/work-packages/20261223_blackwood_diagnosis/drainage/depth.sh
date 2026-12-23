#!/usr/bin/env bash
set -euo pipefail
runs=$(realpath "$1")/P25/full/distributed/runs
work=$(realpath "$2")/depth
mkdir "$work"
git archive fd74808543b620dd1bed8b90b78678e1c182919e Cargo.toml Cargo.lock src third_party examples \
  docs/work-packages/20261212_alfalfa_frost docs/work-packages/20261212_tile_inlet \
  docs/work-packages/20261213_hourly_tile docs/work-packages/20261213_sediment_precision |
  tar -x -C "$work"
cat "$(dirname "$0")/depth.rs" >> "$work/src/continuous/soil.rs"
ln -s "$runs" "$work/runs"
cd "$work"
cargo test --locked --lib -j 4 calibrated_layer_mapping -- --nocapture --test-threads=1 > trace
{
    echo 'model,hill,ofe,layer,depth_m,k,k_unit,vertical'
    sed -n 's/^.*DEPTH,//p' trace
} > ../mapped.csv
