#!/usr/bin/env bash
# From the Rust repo root. An existing frost-off base0.12 directory is optional.
set -euo pipefail
src=$(realpath "${1:?Cedar snapshot}")
mkdir "${2:?new workspace}"
work=$(realpath "$2")
here=$(dirname "$(realpath "$0")")
pkg=$(dirname "$here")
py=${PYTHON:-python3}
export TMPDIR="$work" OPENBLAS_NUM_THREADS=1 MPLCONFIGDIR="$work/mpl" LC_ALL=C
unset WQ_RESEARCH_REV
(cd "$src"; sha256sum *.run *.sol *.slp *.cli *.man *.txt *.inp pw0.str pw0.chn pw0.imp | sha256sum)
"$py" -B "$here/enable.py" "$src" "$work/source"
bash "$pkg/replay.sh" "$work/source" "$work/results" --rust-only
sha256sum "$work/results/gauge.csv"
if [[ -n ${3:-} ]]; then
    ref=$(realpath "$3")
else
    ref="$work/previous"
    "$py" -B "$pkg/run.py" "$src" "$ref" 1 .12 0 16 8 1.1 .25
fi
"$py" -B "$here/states.py" "$work/results/base0.12" "$work/results/on.csv" 12
"$py" -B "$here/states.py" "$ref" "$work/results/off.csv" 12
"$py" -B "$here/compare.py" "$work/results"
