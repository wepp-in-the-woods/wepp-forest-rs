#!/usr/bin/env bash
# Manual, from repository root. Verify and analyze already completed outputs.
set -euo pipefail
archive=$1
original_hp=$2
root=$3
project=$4
grids=$5
study=$(realpath "$(dirname "$0")")
python=.venv/bin/python
sha256sum --quiet -c tests/fixtures/snow.sha256
sha256sum --quiet -c "$study/../spatial/aso.sha256"
(cd "$project" && sha256sum --quiet -c -) < "$study/../spatial/terrain.sha256"
(cd "$grids" && sha256sum --quiet -c -) < "$study/../spatial/snodas.sha256"
"$python" -B "$study/../baseline.py"

for mode in S D; do
    "$python" -B "$study/verify_hills.py" "$archive" "$root" "$mode"
done
"$python" -B "$study/verify_hills.py" "$archive" "$root" partition --workers 16
for rule in RST HP; do
    uv run --locked --isolated --group analysis --group geo python -B \
        "$study/../basin/maps.py" "$project" "$grids" "$root/$rule/analysis"
done
"$python" -B "$study/compare.py" "$archive" "$original_hp" "$root"
for file in "$study"/*.csv; do
    cmp "$file" "$root/results/${file##*/}"
done
"$python" -B "$study/render.py" "$root/results" "$root/watershed.html"
cmp "$study/watershed.html" "$root/watershed.html"
