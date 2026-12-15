#!/usr/bin/env bash
# Argument 1 is the parent study scratch after run.sh and capacity.sh.
set -euo pipefail
study=$(realpath -e "$1")
cap=$(realpath -e "${2:-$study/capacity}")
pkg=$(dirname "$(realpath "$0")")
work=$study/flow
py=${PYTHON:-/workdir/wepppy/.venv/bin/python}
mkdir "$work"
export MPLCONFIGDIR="$work/mpl" OPENBLAS_NUM_THREADS=1
"$py" -B "$pkg/trace.py" "$work" "$study/black"
"$py" -B "$pkg/analyze.py" "$study" "$work" "$cap"
"$py" -B "$pkg/plot.py" "$work"
for f in events distribution core window_days; do diff -u "$pkg/$f.csv" "$work/$f.csv"; done
