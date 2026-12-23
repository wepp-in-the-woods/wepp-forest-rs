#!/bin/bash
# From the Rust repo, pass a fresh scratch directory and an output CSV path.
set -euo pipefail
mkdir -p "$1"
git archive 82b081a8 Cargo.toml Cargo.lock src third_party examples \
  docs/work-packages/20261212_alfalfa_frost docs/work-packages/20261212_tile_inlet \
  docs/work-packages/20261213_hourly_tile docs/work-packages/20261213_sediment_precision |
  tar -x -C "$1"
cat "$(dirname "$0")/coweeta.rs" >> "$1/src/continuous/soil.rs"
(cd "$1" && cargo test --locked --lib boll_coweeta_column -- --nocapture --test-threads=1 > trace)
test "$(grep -c 'BOLL,' "$1/trace")" -eq 56
{
    echo 'solver,case,depth_mm,threshold,days,onset_hour,onset_day,opening_m,supply_m,lateral_m3,fraction_first_5,last_day_mm,return_mm,residual_mm,first_donor,next_st_over_ul,bottom_st_over_ul,layer1_mm,layer2_mm'
    sed -n 's/^.*BOLL,//p' "$1/trace"
} > "$2"
{
    echo 'solver,layer1_mm,layer2_mm,hour,opening2_m,direct2_m,down1_m,down2_m,up2_m,closing2_m,capacity2_m,fc2_m,lateral_m'
    sed -n 's/^.*STEP,//p' "$1/trace"
} > "$(dirname "$2")/coweeta-steps.csv"
