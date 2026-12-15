#!/usr/bin/env bash
# From the Rust checkout, use the original mutation study's scratch directory.
set -euo pipefail
pkg=$(cd "$(dirname "$0")" && pwd)
census=$(realpath "${1:?pass the original Topanga mutation workspace}")
test -s "$census/pairs.parquet"
forest=${FOREST_REPO:-/workdir/wepp-forest}
py=${PYTHON:-/workdir/wepppy/.venv/bin/python}
jobs=${JOBS:-24}
work=$(mktemp -d "${WORK_ROOT:-/home/workdir}/topanga-timing.XXXXXXXX")
echo "$work"
export TMPDIR="$work" MPLCONFIGDIR="$work/mpl"
unset TIMING START OBSERVE CAPACITY MATCHED
mkdir "$work/native"
git -C "$forest" archive 23918d27f54dde8e45ee55b244080f1091fec517 src fpm-src | tar -x -C "$work/native"
git archive 83c9e5d4fbb6ddd6254f8e16d7a3bb4d7bf72dc4 Cargo.toml Cargo.lock src examples third_party | tar -x -C "$work"
(
    export PATH=/usr/bin:/bin:$PATH FC=/usr/bin/gfortran
    cd "$work/native/src"
    patch --fuzz=0 -p1 < "$pkg/../20261214_topanga_mutations/observer.patch"
    patch --fuzz=0 -p1 < "$pkg/../20261214_topanga_cover/forest.patch"
    patch --fuzz=0 -p1 < "$pkg/forest.patch"
    make -j8 wepp_hill
) > "$work/build-forest.log" 2>&1
"$py" -B "$pkg/replay_timing.py" forest "$work" "$census" "$jobs" > "$work/forest.log" 2>&1 &
native_pid=$!
(
    cd "$work"
    export CARGO_TARGET_DIR="$work/target"
    cargo build --release --locked
    cp target/release/wepp-forest-rs plain
    patch --fuzz=0 -p1 < "$pkg/../20261214_topanga_cover/rust.patch"
    patch --fuzz=0 -p1 < "$pkg/rust.patch"
    patch --fuzz=0 -p1 < "$pkg/matched.patch"
    cargo build --release --locked
)
"$py" -B "$pkg/replay_timing.py" rust "$work" "$census" "$jobs"
wait "$native_pid"
"$py" -B "$pkg/analyze_timing.py" "$work" "$census" "$jobs"
"$py" -B "$pkg/focus.py" "$work" "$census"
"$py" -B "$pkg/matched.py" "$work" "$census" "$jobs"
"$py" -B "$pkg/figure.py" "$work"
for table in balances peaks cover events hourly parity histories matched; do
    cmp "$pkg/$table.csv" "$work/$table.csv"
done
