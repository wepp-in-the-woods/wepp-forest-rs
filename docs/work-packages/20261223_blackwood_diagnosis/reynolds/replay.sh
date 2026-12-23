#!/usr/bin/env bash
# Run from the Rust repository root with a new scratch directory.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
old=$here/../../20261222_s8_blackwood/calibration/enhanced
python=$PWD/.venv/bin/python
mkdir "${2:?new directory}"
work=$(realpath "$2")
"$python" -B "$old/extract.py" "${1:?openWEPP checkout}" "$work"
cp "$old/probe.rs" "$here/check.rs" "$work/"
(
  cd "$work"
  rustc --edition=2024 --test friction.rs -o tests
  ./tests
  rustc --edition=2024 -O probe.rs -o original
  ./original > original.txt
  cmp original.txt "$old/kernel-check.txt"
  rustc --edition=2024 -O check.rs -o check
  ./check
)
"$python" -B "$here/analysis.py" "$work"
if [ "$#" -eq 3 ]; then
  "$python" -B "$here/area.py" "$work" "$3"
fi
"$python" -B "$here/render.py" "$work"
