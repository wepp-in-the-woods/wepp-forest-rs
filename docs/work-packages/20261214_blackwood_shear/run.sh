#!/usr/bin/env bash
# Pass the corrected-width workspace with rust/t19.
set -euo pipefail
pkg=$(dirname "$(realpath "$0")")
base=$(realpath "${1:?provide the Blackwood corrected-width workspace}")
work=$(mktemp -d "${WORK_ROOT:-/home/workdir}/bwshear.XXXXXXXX")
echo "$work"
export TMPDIR="$work" MPLCONFIGDIR="$work/mpl" OPENBLAS_NUM_THREADS=1
py=${PYTHON:-/workdir/wepppy/.venv/bin/python}
cargo build --release --locked
"$py" -B "$pkg/route.py" "$base/rust/t19" "$work"
"$py" -B "$pkg/score.py" "$work"
"$py" -B "$pkg/check.py" "$work"
"$py" -B "$pkg/figure.py" "$work"
for file in "$work/"*.csv; do
    cmp "$file" "$pkg/$(basename "$file")"
done
