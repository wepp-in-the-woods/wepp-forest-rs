#!/usr/bin/env bash
# From the Rust root, with a new scratch directory and a Forest checkout.
set -euo pipefail
pkg=$(realpath "$(dirname "$0")")
work=$(realpath -m "${1:?new scratch directory}")
forest=$(realpath "${2:?Forest checkout}")
mkdir "$work"
export PATH="/usr/bin:/bin:$PATH" FC=/usr/bin/gfortran TMPDIR="$work"
git -C "$forest" archive 156049ba192c9fd08190735b5ceaf55d9bd10d31 src fpm-src | tar -xC "$work"
gfortran -O2 -std=legacy -fcheck=all -ffpe-trap=invalid,zero,overflow \
    -fno-align-commons -mcmodel=medium -I "$work/src" \
    "$pkg/p56.for" "$work/src"/{erod,runge,depeqs}.for -o "$work/p56"
"$work/p56"
(
    cd "$work/src"
    make clean
    make -j12 wepp_hill
    cp wepp_hill ../native
    patch --fuzz=0 -p2 <"$pkg/p56_native.diff"
    make -j12 wepp_hill
) >"$work/build.log" 2>&1

replay() {
    local out="$work/$1" exe="$2"
    python3 -B "$pkg/run.py" "$out" "$exe" "$exe" \
        "$CARGO_TARGET_DIR/release/wepp-forest-rs" --only 543
    python3 -B "$pkg/compare.py" "$out" --only 543
    grep -E '^543,(sed_leave_kg_m|runoff_mm|peak_mm_h),' "$out/metrics.csv"
}

check_revision() {
    local src="$work/$1-src"
    export CARGO_TARGET_DIR="$src/target"
    mkdir "$src"
    git archive "$2" Cargo.toml Cargo.lock examples src third_party | tar -xC "$src"
    (cd "$src" && cargo build --release --locked)
    replay "$1" "$work/native"
    (
        cd "$src"
        patch --fuzz=0 -p1 <"$pkg/p56_rust.diff"
        cargo build --release --locked
    )
    replay "$1-obs" "$work/src/wepp_hill"
    for file in rust/daily.csv forest/output/H56.{wat,element}.dat; do
        cmp "$work/$1/543/$file" "$work/$1-obs/543/$file"
    done
}
check_revision parent 5ee51754d8cf5adff044b8b934abb58d246489dc
check_revision revised cfa97c5329b4ae20dd949cf95a8b3d28aef2c62e
python3 -B "$pkg/p56.py" "$work"
