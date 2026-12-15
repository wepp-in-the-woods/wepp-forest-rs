#!/usr/bin/env bash
# Usage: bash run.sh BLACKWOOD_FOREST_RUN NEW_WORK
set -euo pipefail
pkg=$(dirname "$(realpath "$0")")
black=$(realpath -e "$1")
work=$(realpath -m "$2")
test -s "$black/routed/water_events.csv"
mkdir "$work"
ln -s "$black" "$work/black"
cd "$pkg/../../.."
py=${PYTHON:-/workdir/wepppy/.venv/bin/python}
export TMPDIR="$work" MPLCONFIGDIR="$work/mpl" OPENBLAS_NUM_THREADS=1
unset CARGO_TARGET_DIR
for var in "${!WEPP_@}"; do unset "$var"; done
cargo build --release --locked
"$py" -B "$pkg/build.py" "$work"
CARGO_TARGET_DIR="$work/target" cargo test --manifest-path "$work/build/Cargo.toml" \
    --release --locked --bin wepp-forest-rs channel::
"$py" -B "$pkg/bull.py" "$work"
"$py" -B "$pkg/cases.py" "$work" 0 0.25 0.5 1 2 4 8 16
"$py" -B "$pkg/stress.py" "$work"
"$py" -B "$pkg/sweep.py" "$work"
"$py" -B "$pkg/fit.py" "$work"
"$py" -B "$pkg/score.py" "$work" --transfer
"$py" -B "$pkg/topanga.py" "$work"
"$py" -B "$pkg/plot.py" "$work"
"$py" -B "$pkg/verify.py" "$work"
for f in "$work"/report/*.csv; do diff -u "$pkg/$(basename "$f")" "$f"; done
