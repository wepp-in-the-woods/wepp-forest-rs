#!/usr/bin/env bash
# Manual archive-only replay from repository root. No simulations or modifications to inputs.
set -euo pipefail
here=$(dirname "$0")
python=.venv/bin/python
archive=$1
storm=$2
out=$3
mkdir -p "$out"
sha256sum --quiet -c tests/fixtures/snow.sha256
"$python" -B "$here/baseline.py"
"$python" -B "$here/balance/extract.py" "$archive/P25/full" "$out/balance"
"$python" -B "$here/snow/compare.py" "$out/balance" "$out/snow"
"$python" -B "$here/snow/field.py" "$out/snow"
"$python" -B "$here/soil/compare.py" "$archive/P25/full" "$storm" "$out/soil"
"$python" -B "$here/outlet/basin.py" "$archive" "$out/outlet" --s9 "$storm"
"$python" -B "$here/snow/summary.py" "$out/snow" "$out/outlet"
"$python" -B "$here/forest/compare_forest.py" "$archive" "$out"
for study in balance snow soil outlet forest; do
    for table in "$here/$study"/*.csv; do
        cmp "$table" "$out/$study/${table##*/}"
    done
    echo "$study tables reproduced."
done
