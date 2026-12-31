#!/usr/bin/env bash
set -euo pipefail
s=$(realpath "$(dirname "$0")")
d=$(dirname "$s")/d5
w=$(realpath "$1")
py=$PWD/.venv/bin/python
"$py" -B "$d/diagnosis.py" "$w/recheck"
"$py" -B - "$d" "$w/recheck" <<'PY'
import sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from refine import compare
compare(Path(sys.argv[2]))
PY
for stem in profile increments daily event_steps;do cmp "$d/$stem.csv" "$w/recheck/$stem.csv";done
