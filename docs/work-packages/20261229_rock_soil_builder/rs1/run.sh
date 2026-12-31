#!/usr/bin/env bash
# From the Forest-RS root. Arguments are the RS0 scratch, isolated RS1 scratch,
# output directory, API 1 library with rosetta-ptf 0.1.0 and GeoPackage.
set -euo pipefail
here=$(realpath "$(dirname "$0")")
source_dir=$(realpath "$1")
work=$(realpath "$2")
out=$(realpath "$3")
mkdir -p "$work" "$out"
ln -sf "$(realpath "$4")" "$work/forest_soils.so"
py="$PWD/.venv/bin/python"
"$py" -B "$here/prepare.py" "$source_dir" "$work"
"$py" -B "$here/match.py" "$work"
PYTHONPATH="$work" "$py" -B "$here/native.py" "$source_dir" "$work" "$out"
"$py" -B "$here/score.py" "$work" "$out"
"$py" -B "$here/summary.py" "$work" "$out"
"$py" -B "$here/boundaries.py" "$source_dir" "$work" "$out"
PYTHONPATH="$work" "$py" -B "$here/verify.py" "$5" "$work" "$out"
