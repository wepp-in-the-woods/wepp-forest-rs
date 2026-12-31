#!/bin/sh
set -eu
here=$(dirname "$0")
work=$1
mkdir -p "$work/stock"
git archive 69ba651b Cargo.toml Cargo.lock src examples third_party docs/work-packages/20261212_alfalfa_frost docs/work-packages/20261212_tile_inlet docs/work-packages/20261213_hourly_tile docs/work-packages/20261213_sediment_precision | tar -x -C "$work/stock"
cat "$here/stock.rs" >> "$work/stock/src/continuous/driver.rs"
cd "$work/stock"
cargo test --locked --lib --target-dir "$work/pulse/target" -j 12 isolated_lateral_debit -- --nocapture
