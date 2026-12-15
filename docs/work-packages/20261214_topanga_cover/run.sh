#!/usr/bin/env bash
# Run from the Rust checkout with the completed mutation workspace as argument.
set -euo pipefail
pkg=$(cd "$(dirname "$0")" && pwd)
census=$(realpath "${1:?pass the previous mutation study workspace}")
test -s "$census/pairs.parquet"
forest=${FOREST_REPO:-/workdir/wepp-forest}
py=${PYTHON:-/workdir/wepppy/.venv/bin/python}
jobs=${JOBS:-24}
work=$(mktemp -d "${WORK_ROOT:-/home/workdir}/topanga-cover.XXXXXXXX")
echo "$work"
export TMPDIR="$work" MPLCONFIGDIR="$work/mpl"
mkdir "$work/native"
git -C "$forest" archive 23918d27f54dde8e45ee55b244080f1091fec517 src fpm-src | tar -x -C "$work/native"
git archive 2c8435c567f2a988ddc3a4b2ca19b6c58bcfce4b Cargo.toml Cargo.lock src examples third_party | tar -x -C "$work"
(
    export PATH=/usr/bin:/bin:$PATH FC=/usr/bin/gfortran
    cd "$work/native/src"
    patch --fuzz=0 -p1 < "$pkg/../20261214_topanga_mutations/observer.patch"
    patch --fuzz=0 -p1 < "$pkg/forest.patch"
    patch --fuzz=0 -p1 < "$pkg/event.patch"
    make -j8 wepp_hill
    "$FC" "$pkg/eqroot.f90" eqroot_hill.o -o "$work/roots"
    "$work/roots" > "$work/roots.txt"
) > "$work/build.log" 2>&1
"$py" -B "$pkg/native.py" "$work" "$census" "$jobs" > "$work/native.log" 2>&1 &
native_pid=$!
(
    cd "$work"
    export CARGO_TARGET_DIR="$work/target"
    cargo build --release --locked
    cp target/release/wepp-forest-rs plain
    patch --fuzz=0 -p1 < "$pkg/rust.patch"
    cargo build --release --locked
)
"$py" -B "$pkg/probe.py" "$work" "$census" "$jobs" "$work/plain"
wait "$native_pid"
"$py" -B "$pkg/study.py" "$work" "$census"
"$py" -B "$pkg/plot.py" "$work"
for name in directions events histories intervention parity tails return-only; do
    cmp "$pkg/$name.csv" "$work/$name.csv"
done
cat "$work/parity.csv"
