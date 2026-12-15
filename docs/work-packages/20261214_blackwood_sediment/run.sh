#!/usr/bin/env bash
# From the Rust checkout, optionally pass the calibrated hydrology full/ directory.
set -euo pipefail
pkg=$(dirname "$(realpath "$0")")
hydro="$pkg/../20261214_blackwood_hydrology"
work=$(mktemp -d "${WORK_ROOT:-/home/workdir}/bwsed.XXXXXXXX")
echo "$work"
export TMPDIR="$work" MPLCONFIGDIR="$work/mpl" OPENBLAS_NUM_THREADS=1
py=${PYTHON:-/workdir/wepppy/.venv/bin/python}
cargo build --release --locked
if [[ $# == 0 ]]; then
    full="$work/full"
    "$py" -B "$hydro/stage.py" "$work/base"
    grep -hv '^k55 ' "$hydro"/{full,selected}.txt | bash "$hydro/grid.sh" "$work/base" "$full"
else
    full=$(realpath "$1")
fi
"$py" -B "$pkg/route.py" "$full" "$work"
"$py" -B "$pkg/boundary.py" "$full" "$work"
"$py" -B "$pkg/analyze.py" "$full" "$work" "$work/report"
"$py" -B "$pkg/check.py" "$work/report"
"$py" -B "$pkg/figure.py" "$work/report"
for result in "$work/report/"*.csv; do
    cmp "$result" "$pkg/$(basename "$result")"
done
