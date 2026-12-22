#!/usr/bin/env bash
# From repository root, with project Python and local pinned Git objects.
set -euo pipefail
d=docs/work-packages/20261222_coupled_pulses
p=.venv/bin/python
w=$(mktemp -d)
echo "$w"
"$p" -B "$d/build.py" "$w/lab"
"$p" -B "$d/run.py" "$w/lab" "$w/results"
"$p" -B "$d/run.py" "$w/lab" "$w/results" upwind
"$p" -B "$d/check.py" "$w/results"
for table in events origins zones timing classes exposure solids upwind trace; do
    cmp "$d/$table.csv" "$w/results/$table.csv"
done
