#!/bin/sh
set -eu
here=$(dirname "$0")
work=$1
mkdir -p "$work/pulse"
cp -R "$work/model/src" "$work/model/third_party" "$work/model/Cargo.toml" "$work/model/Cargo.lock" "$work/model/examples" "$work/pulse/"
cat "$here/pulse.rs" >> "$work/pulse/src/continuous/driver.rs"
git archive 69ba651b docs/work-packages/20261212_alfalfa_frost docs/work-packages/20261212_tile_inlet docs/work-packages/20261213_hourly_tile docs/work-packages/20261213_sediment_precision | tar -x -C "$work/pulse"
cd "$work/pulse"
echo partial > study-arm
for arm in same share wait both; do
    echo "$arm" > inflow
    cargo test --locked --lib -j 6 donor_experiment
done
