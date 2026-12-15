#!/usr/bin/env bash
# Run once with the completed parent scratch and this folder's flow outputs.
set -euo pipefail
study=$(realpath -e "$1")
pkg=$(dirname "$(realpath "$0")")
py=${PYTHON:-/workdir/wepppy/.venv/bin/python}
"$py" -B "$pkg/no_detach.py" "$study"
"$py" -B "$pkg/delivery.py" "$study" "$study/flow"
"$py" -B "$pkg/sources.py" "$study/flow"
for f in delivery sources pairs; do diff -u "$pkg/$f.csv" "$study/flow/$f.csv"; done
