#!/usr/bin/env bash
# Run in wepp-forest-rs. All sources, interventions and traces stay in scratch.
set -euo pipefail
pkg=$(realpath "$(dirname "$0")")
work=$(realpath -m "${1:?new scratch directory}")
forest=$(realpath "${2:?Forest checkout}")
mkdir "$work"
unset TILE1605_JAN14
export PATH=/usr/bin:/bin:$PATH FC=/usr/bin/gfortran TMPDIR="$work"
git -C "$forest" archive cf5f9ddac6ffef8ef74bdda574194024524b6591 src fpm-src | tar -xC "$work"
(
    cd "$work/src"
    make clean
    make -j12 wepp_hill
    cp wepp_hill ../native
    patch --fuzz=0 -p2 <"$pkg/tile1605_native.diff"
    patch --fuzz=0 -p2 <"$pkg/hoytville_native.diff"
    make -j12 wepp_hill
) >"$work/build.log" 2>&1

replay() {
    python3 -B "$pkg/run.py" "$work/$1" "$2" "$2" "$CARGO_TARGET_DIR/release/wepp-forest-rs" --only 1605
    python3 -B "$pkg/compare.py" "$work/$1" --only 1605
    echo "$1"
    grep -E '^1605,(runoff_mm|soil_water_total_mm|tile_mm),' "$work/$1/metrics.csv"
}

check_revision() {
    local mode=$1 src="$work/$1-src"
    export CARGO_TARGET_DIR="$src/target"
    mkdir "$src"
    git archive "$2" Cargo.toml Cargo.lock src examples third_party | tar -xC "$src"
    (cd "$src" && cargo build --release --locked) >>"$work/build.log" 2>&1
    replay "$mode-clean" "$work/native"
    (
        cd "$src"
        patch --fuzz=0 -p1 <"$pkg/hoytville_rust.diff"
        cargo build --release --locked
    ) >>"$work/build.log" 2>&1
    replay "$mode" "$work/src/wepp_hill"
    local base="$work/$mode-clean/1605" file
    for file in "$base/rust/daily.csv" "$base/forest/output/"*.{wat,element}.dat; do
        cmp "$file" "$work/$mode/1605/${file#"$base/"}"
    done
}

check_revision parent 054b5c4616b990730fde66da6d10e17e9e3fdcfb
TILE1605_JAN14=1 replay jan14 "$work/src/wepp_hill"
check_revision air 0f50a0ce0c40345d7e9435a90697bbf6734f2ae0
check_revision revised 6950b2f151117b8617f751b9a8efaad2a9dc29a2
python3 -B "$pkg/hoytville.py" "$work"
