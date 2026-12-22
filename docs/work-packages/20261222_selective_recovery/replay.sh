#!/usr/bin/env bash
# Manual study only. From the repository root, using local Git objects.
set -euo pipefail
d=docs/work-packages/20261222_selective_recovery
p=.venv/bin/python
w=$(mktemp -d)
echo "$w"
"$p" -B "$d/compile_selective.py" "$w/lab"
"$p" -B "$d/matrix.py" "$w"
"$p" -B "$d/matrix.py" "$w" --reserve
"$p" -B "$d/check.py" "$w/complete" --reduce
for name in plateau weights runs balance samples history; do
    cmp "$d/$name.csv" "$w/complete/$name.csv"
done
