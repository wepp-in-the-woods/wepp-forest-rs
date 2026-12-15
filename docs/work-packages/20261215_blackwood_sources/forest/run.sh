#!/usr/bin/env bash
# Usage: bash run.sh CAL ORDER_WORK NEW_RUN
# CAL and ORDER_WORK come from the calibration and order studies respectively.
set -euo pipefail
pkg=$(dirname "$(realpath "$0")")
cal=$(realpath "$1")
observer=$(realpath "$2/build/target/release/wepp-forest-rs")
dest=$(realpath -m "$3")
cd "$pkg/../../../.."
py=${PYTHON:-/workdir/wepppy/.venv/bin/python}
export OPENBLAS_NUM_THREADS=1
cargo build --release --locked
"$py" -B "$pkg/assign.py" "$cal/bw" "$dest"
diff -u "$pkg/assignment.csv" "$dest/assignment.csv"
export dest
seq 1 586 | xargs -P 16 -n 1 bash -ec '
    target/release/wepp-forest-rs write-pass "$dest/runs/p$1.run" "$1" > "$dest/output/H$1.hbp"
' _
target/release/wepp-forest-rs watershed "$dest/runs/pw0.run" "$dest/routed" --threads 4
"$cal/check" "$dest"/output/H*.hbp > "$dest/bw.csv" 2> "$dest/bw.none"
REACH_TRACE="$dest/trace.csv" "$observer" watershed "$dest/runs/pw0.run" "$dest/traced" --threads 4
diff -rq "$dest/traced" "$dest/routed"
"$py" -B "$pkg/score.py" "$cal" "$dest"
for file in "$dest/report/"*.csv; do diff -u "$pkg/$(basename "$file")" "$file"; done
