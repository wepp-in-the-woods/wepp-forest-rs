#!/usr/bin/env bash
# Manual replay from repository root with project Python and local Git objects.
set -euo pipefail
d=docs/work-packages/20261222_mineral_fate
p=.venv/bin/python
w=$(mktemp -d)
echo "$w"
"$p" -B "$d/assemble.py" "$w/lab"
"$p" -B "$d/sweep.py" "$w"
"$p" -B "$d/collect.py" "$w"
"$p" -B "$d/check.py" "$w/results"
for file in results balance history water peaks local paired refinement; do
    cmp "$d/$file.csv" "$w/results/$file.csv"
done
