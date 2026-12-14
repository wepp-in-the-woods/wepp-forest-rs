#!/usr/bin/env bash
# Run from wepp-forest-rs. These probes assume one OFE with ten soil layers.
set -euo pipefail
pkg=$(realpath "$(dirname "$0")")
work=$(realpath -m "${1:?new scratch directory}")
forest=$(realpath "${2:?Forest checkout}")
mkdir "$work"
export PATH=/usr/bin:/bin:$PATH FC=/usr/bin/gfortran TMPDIR="$work"
git -C "$forest" archive cf5f9ddac6ffef8ef74bdda574194024524b6591 src fpm-src | tar -xC "$work"
(
    cd "$work/src"
    make clean
    make -j12 wepp_hill
    cp wepp_hill ../native
    patch --fuzz=0 -p2 <"$pkg/mccall_native.diff"
    make -j12 wepp_hill
) >"$work/build.log" 2>&1

replay() {
    python3 -B "$pkg/run.py" "$work/$1" "$2" "$2" "$CARGO_TARGET_DIR/release/wepp-forest-rs" --only 53 71 87
    python3 -B "$pkg/compare.py" "$work/$1" --only 53 71 87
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
        patch --fuzz=0 -p1 <"$pkg/mccall_rust.diff"
        cargo build --release --locked
    ) >>"$work/build.log" 2>&1
    replay "$mode" "$work/src/wepp_hill"
    local id base file
    for id in 53 71 87; do
        base="$work/$mode-clean/$id"
        for file in "$base/rust/daily.csv" "$base/forest/output/"*.{wat,element}.dat; do
            cmp "$file" "$work/$mode/$id/${file#"$base/"}"
        done
    done
}

check_revision parent 0874bef9a2689e16c0076a1dbc9f96b45a91cf0c
check_revision snow 0b89c22441bf6348e96c5893c73128e0d20dbc65
check_revision revised 016a86f1f18c7a2d1dcacc4539894932d59fdd33
python3 -B "$pkg/mccall.py" "$work"
