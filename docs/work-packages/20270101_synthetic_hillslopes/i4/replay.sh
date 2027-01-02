#!/bin/bash
# Replay from the repository root in a new directory outside the tree.
set -euo pipefail
here=$(realpath "$(dirname "$0")")
i0="$here/../i0"
py="$(git rev-parse --show-toplevel)/.venv/bin/python"
mkdir "$1"
work=$(realpath "$1")
mkdir "$work/source"
mapfile -t support < "$i0/support.txt"
git archive 5c75d64c4f20d8e7b5697cc0b5924af0a33a6f99 Cargo.toml Cargo.lock src third_party examples "${support[@]}" | tar xf - -C "$work/source"
cd "$work/source"
cargo build --locked --release --offline
"$py" -B - "$i0" "$work/stock" <<'PY'
import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from pilot import launch
launch(Path(sys.argv[2]), {"stock": Path("target/release/wepp-forest-rs").resolve()}, 6)
PY
cmp "$work/stock/manifest.json" "$i0/manifest.json"
"$py" -B "$i0/observe.py"
"$py" -B "$here/../i1/trace.py" trace
for mode in trace fixed
do
    if [[ "$mode" == fixed ]]; then "$py" -B "$here/fixed.py"; fi
    cargo build --locked --release --offline
    cp target/release/wepp-forest-rs "$work/$mode"
    "$py" -B "$here/run.py" "$work" "$mode"
done
"$py" -B "$here/analyze.py" "$work" > "$work/audit.log"
for file in daily classes differences balances totals sections hourly profiles solves
do
    cmp "$work/results/$file.csv" "$here/$file.csv"
done
"$py" -B "$here/render.py" "$work/results" "$work/simplification.html"
cmp "$work/simplification.html" "$here/../simplification.html"
