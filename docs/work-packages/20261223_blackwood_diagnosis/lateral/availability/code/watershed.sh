#!/usr/bin/env bash
set -euo pipefail
root=$1
cal=$2
ratio=$3
case "$ratio" in
  10) inputs="$cal/final/p100_t0";;
  25) inputs="$cal/lateral/K25/base";;
  *) exit 2;;
esac
"$root/.venv/bin/python" -B "$root/docs/work-packages/20261223_blackwood_diagnosis/spring/replay.py" "$inputs" "$PWD/C$ratio/full" distributed --workers 22 --threads 16
