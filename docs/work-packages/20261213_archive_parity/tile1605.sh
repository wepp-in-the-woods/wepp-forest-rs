#!/usr/bin/env bash
# Run from wepp-forest-rs. Traces and the single-stock control stay in scratch.
set -euo pipefail
pkg=$(realpath "$(dirname "$0")")
work=$(realpath -m "${1:?new scratch directory}")
forest=$(realpath "${2:?Forest checkout}")
mkdir "$work"
unset TILE1605_STOCK
export PATH=/usr/bin:/bin:$PATH FC=/usr/bin/gfortran TMPDIR="$work" CARGO_TARGET_DIR="$work/target"
git -C "$forest" archive cf5f9ddac6ffef8ef74bdda574194024524b6591 \
    src fpm-src docs/work-packages/20261213_hourly_tile/probe.for | tar -xC "$work"
mkdir "$work/rs"
git archive 3982f26423193f4f58d5f047c0f54e3bc95a7aba Cargo.toml Cargo.lock src examples third_party | tar -xC "$work/rs"
(
    cd "$work/src"
    make clean
    make -j12 wepp_hill
    cp wepp_hill ../native
    patch --fuzz=0 -p2 <"$pkg/tile1605_native.diff"
    make -j12 wepp_hill
    gfortran -O2 -cpp -fcheck=all -ffpe-trap=invalid,zero,overflow \
        -fno-align-commons -mcmodel=medium -no-pie -I . drain.for \
        ../docs/work-packages/20261213_hourly_tile/probe.for -o ../drain_native
    cd ../rs
    cargo build --release --locked
    lib="$CARGO_TARGET_DIR/release"
    cp "$lib/wepp-forest-rs" ../clean_rs
    rustc --edition 2024 -O "$pkg/tile1605.rs" -L "dependency=$lib/deps" \
        --extern wepp_forest_rs="$lib/libwepp_forest_rs.rlib" -o ../drain_rs
    patch --fuzz=0 -p1 <"$pkg/tile1605_rust.diff"
    cargo build --release --locked
) >"$work/build.log" 2>&1

for mode in clean trace stock; do
    native="$work/src/wepp_hill"
    rust="$CARGO_TARGET_DIR/release/wepp-forest-rs"
    ids=(1605 419)
    if [[ $mode == clean ]]; then
        native="$work/native"
        rust="$work/clean_rs"
    elif [[ $mode == stock ]]; then
        ids=(1605)
        # Input column 22 is layer 3 storage. Row 864 is 2016/134.
        TILE1605_STOCK=$(awk '$1=="I" && ++n==864 {print $23}' "$work/trace/1605/forest/log")
        export TILE1605_STOCK
    fi
    python3 -B "$pkg/run.py" "$work/$mode" "$native" "$native" "$rust" --only "${ids[@]}"
    python3 -B "$pkg/compare.py" "$work/$mode" --only "${ids[@]}"
    echo "$mode"
    grep -E '^(419|1605),(runoff_mm|soil_water_total_mm|tile_mm),' "$work/$mode/metrics.csv"
done
cd "$work"
for id in 1605 419; do
    for file in "clean/$id/rust/daily.csv" "clean/$id/forest/output/"*.{wat,element}.dat; do
        cmp "$file" "trace/${file#clean/}"
    done
done
python3 "$pkg/tile1605.py"
