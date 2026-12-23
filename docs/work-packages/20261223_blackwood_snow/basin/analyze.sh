#!/usr/bin/env bash
# Manual check from repository root. Use completed simulations and S13 extracts.
set -euo pipefail
study=$(realpath "$(dirname "$0")")
archive=$1
work=$2
original=$3
project=$4
grids=$5
python=.venv/bin/python
sha256sum --quiet -c tests/fixtures/snow.sha256
sha256sum --quiet -c "$study/../spatial/aso.sha256"
(cd "$project" && sha256sum --quiet -c -) < "$study/../spatial/terrain.sha256"
(cd "$grids" && sha256sum --quiet -c -) < "$study/../spatial/snodas.sha256"
for mode in D S; do
    "$python" -B "$study/hills.py" "$work" "$archive" "$mode"
done
uv run --locked --isolated --group analysis --group geo python -B \
    "$study/maps.py" "$project" "$grids" "$work/analysis"
"$python" -B "$study/evaluate.py" "$work" "$archive" "$original"
"$python" -B "$study/partition.py" "$archive" "$work"
for file in "$study"/*.csv "$study"/*.sha256; do
    cmp "$file" "$work/analysis/${file##*/}"
done
"$python" -B "$study/../render.py" "$original/snow" "$work/blackwood.html"
cmp "$study/../blackwood.html" "$work/blackwood.html"
"$python" -B "$study/render.py" "$work/analysis" "$work/phase.html"
cmp "$study/phase.html" "$work/phase.html"
