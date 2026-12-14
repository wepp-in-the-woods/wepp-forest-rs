#!/usr/bin/env bash
# Run from the Rust root. All instrumented sources stay in scratch.
set -euo pipefail
pkg=$(realpath "$(dirname "$0")")
work=$(realpath -m "${1:?new scratch directory}")
forest=$(realpath "${2:?Forest checkout}")
mkdir "$work"
export PATH="/usr/bin:/bin:$PATH" FC=/usr/bin/gfortran TMPDIR="$work"
export CARGO_TARGET_DIR="$work/target"
unset P126_CONTROL
git -C "$forest" archive 156049ba192c9fd08190735b5ceaf55d9bd10d31 src fpm-src | tar -xC "$work"
mkdir "$work/rs"
git archive 46e7b8d9fc94f82d9772948fb9e8ebda0bba171a Cargo.toml Cargo.lock examples src third_party | tar -xC "$work/rs"
gfortran -O2 -std=legacy -fno-align-commons -mcmodel=medium -I "$work/src" \
    "$pkg/p126.for" "$work/src/covcal.for" -o "$work/p126"
"$work/p126"
replay() {
    local exe="$work/src/wepp_hill"
    python3 -B "$pkg/run.py" "$work/$1" "$exe" "$exe" \
        "$CARGO_TARGET_DIR/release/wepp-forest-rs" --only 726
    python3 -B "$pkg/compare.py" "$work/$1" --only 726
    grep -E '^726,(runoff_mm|evaporation_mm|soil_water_total_mm),' "$work/$1/metrics.csv"
}
(cd "$work/src" && make clean && make -j12 wepp_hill) >"$work/build.log" 2>&1
(cd "$work/rs" && cargo build --release --locked)
replay clean
(
    cd "$work/src"
    patch --fuzz=0 -p2 <"$pkg/p126_native.diff"
    make -j12 wepp_hill
) >>"$work/build.log" 2>&1
(
    cd "$work/rs"
    patch --fuzz=0 -p1 <"$pkg/p126_rust.diff"
    cargo build --release --locked
)
replay obs
for file in rust/daily.csv forest/output/H126.{wat,element}.dat; do
    cmp "$work/clean/726/$file" "$work/obs/726/$file"
done
export P126_CONTROL=1
replay control
grep -E '^ *(C|I|X) +2020 +(32|35|76|80) ' \
    "$work/obs/726/forest/log" "$work/"{obs,control}/726/rust/log
