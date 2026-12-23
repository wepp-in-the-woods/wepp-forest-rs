#!/usr/bin/env bash
# Calibrated replay in the same scratch directory as the original-weather study.
set -euo pipefail
root=$1
cal=$2
p=$root/.venv/bin/python
ulimit -c 0
bash code/calibrated.sh "$root" "$cal" >calibrated.log 2>&1 & rust=$!
"$p" -B code/native25.py "$root" "$cal" >native25.log 2>&1 & native=$!
wait "$rust"
"$p" -B code/validate.py "$root" "$cal" P25
wait "$native"
"$p" -B code/matched.py "$root" "$cal"
"$p" -B code/compare.py "$root" "$cal"
"$p" -B code/calview.py "$root" "$cal"
/workdir/wepppy/.venv/bin/python -B code/calbrowser.py
