#!/usr/bin/env bash
# Arguments are the forest-assignment Blackwood project and a new scratch path.
set -euo pipefail
pkg=$(dirname "$(realpath "$0")")
base=$(realpath -e "$1")
work=$(realpath -m "$2")
py=${PYTHON:-/workdir/wepppy/.venv/bin/python}
cd "$pkg/../../../.."
mkdir "$work"
mkdir "$work/tmp"
export TMPDIR="$work/tmp" MPLCONFIGDIR="$work/mpl" OPENBLAS_NUM_THREADS=1
unset CARGO_TARGET_DIR
cargo build --release --locked
cp target/release/wepp-forest-rs "$work/model"
"$py" -B "$pkg/precip.py" "$base" "$work" 105 110 115 120 125 130
"$py" -B "$pkg/flow.py" "$base" "$work"
"$py" -B "$pkg/grid.py" "$base" "$work"
"$py" -B "$pkg/grid.py" "$base" "$work" joint
"$py" -B "$pkg/evaluate.py" "$base" "$work"
"$py" -B "$pkg/check.py" "$base" "$work"
"$py" -B "$pkg/replay.py" "$work"
"$py" -B "$pkg/sources.py" "$work"
"$py" -B "$pkg/stability.py" "$work"
"$py" -B "$pkg/plot.py" "$work"
