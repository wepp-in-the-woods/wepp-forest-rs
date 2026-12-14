#!/usr/bin/env bash
# Run from the Rust root with a fresh scratch path.
set -euo pipefail
pkg=$(realpath "$(dirname "$0")")
work=$(realpath -m "${1:?new scratch directory}")
forest=$(realpath "${2:?Forest checkout}")
mkdir "$work"
export PATH="/usr/bin:/bin:$PATH" FC=/usr/bin/gfortran TMPDIR="$work"
export CARGO_TARGET_DIR="$work/target"
unset P580_CONTROL
git -C "$forest" archive 156049ba192c9fd08190735b5ceaf55d9bd10d31 src fpm-src | tar -xC "$work"
mkdir "$work/rs"
git archive bc8cf3d9d5721a15b685034092423dc759daccf5 Cargo.toml Cargo.lock examples src third_party | tar -xC "$work/rs"
(cd "$work/rs" && cargo build --release --locked)
replay() {
    local exe="$work/src/wepp_hill"
    python3 -B "$pkg/run.py" "$work/$1" "$exe" "$exe" \
        "$CARGO_TARGET_DIR/release/wepp-forest-rs" --only 1328
    python3 -B "$pkg/compare.py" "$work/$1" --only 1328
    grep -E '^1328,(runoff_mm|peak_mm_h|sed_leave_kg_m),' "$work/$1/metrics.csv"
}
(cd "$work/src" && make clean && make -j12 wepp_hill) >"$work/build.log" 2>&1
replay clean
(
    cd "$work/src"
    patch --fuzz=0 -p2 <"$pkg/p580_native.diff"
    make -j12 wepp_hill
) >>"$work/build.log" 2>&1
replay obs
for file in rust/daily.csv forest/output/H580.{wat,element}.dat; do
    cmp "$work/clean/1328/$file" "$work/obs/1328/$file"
done
export P580_CONTROL=1
replay control
python3 -B "$pkg/p580.py" "$work"
