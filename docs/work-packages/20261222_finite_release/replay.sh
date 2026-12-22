#!/usr/bin/env bash
# Manual scratch replay. Run at the repository root.
set -euo pipefail
d=docs/work-packages/20261222_finite_release
p=.venv/bin/python
w=$(mktemp -d)
echo "$w"
"$p" -B "$d/build_release.py" "$w/lab"
"$p" -B "$d/run_release.py" "$w"
"$p" -B "$d/flush.py" "$w"
mv "$w/flush.csv" "$w/results/"
"$p" -B "$d/verify.py" "$w/results" --reduce
for file in results peaks balance restart gross controls water paired refinement flush; do
    cmp "$d/$file.csv" "$w/results/$file.csv"
done
