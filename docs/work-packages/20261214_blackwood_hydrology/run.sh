#!/usr/bin/env bash
# Run from the Rust checkout with the archived WEPPcloud inputs mounted.
set -euo pipefail
pkg=$(dirname "$(realpath "$0")")
work=$(mktemp -d "${WORK_ROOT:-/home/workdir}/bwhydro.XXXXXXXX")
echo "$work"
export TMPDIR="$work" MPLCONFIGDIR="$work/mpl" OPENBLAS_NUM_THREADS=1
py=${PYTHON:-/workdir/wepppy/.venv/bin/python}
cargo build --release --locked
"$py" -B "$pkg/stage.py" "$work/base"
for phase in first second; do
    bash "$pkg/grid.sh" "$work/base" "$work/train" < "$pkg/$phase.txt"
done
"$py" -B "$pkg/score_flow.py" "$work/train" first.txt second.txt
cmp "$work/train/training.csv" "$pkg/training.csv"
cat "$pkg/full.txt" "$pkg/selected.txt" | bash "$pkg/grid.sh" "$work/base" "$work/full"
"$py" -B "$pkg/hills.py" "$work/full"/{control,k65,rock25,k65M1}
"$py" -B "$pkg/report.py" "$work" "$work/report"
"$py" -B "$pkg/check.py" "$work/report"
"$py" -B "$pkg/figure.py" "$work/report"
for result in "$work/report/"*.csv; do
    cmp "$result" "$pkg/$(basename "$result")"
done
