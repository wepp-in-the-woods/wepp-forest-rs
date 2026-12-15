#!/usr/bin/env bash
# From the Rust checkout with the local archives. Optional argument is
# the workspace produced by the preceding residue validation.
set -euo pipefail
pkg=$(dirname "$(realpath "$0")")
work=$(mktemp -d "${WORK_ROOT:-/home/workdir}/sed-fit.XXXXXXXX")
echo "$work"
export TMPDIR="$work" OPENBLAS_NUM_THREADS=1 MPLCONFIGDIR="$work/mpl"
export PYTHON=${PYTHON:-/workdir/wepppy/.venv/bin/python}
if [[ -n ${1:-} ]]; then
    base=$(realpath "$1")
else
    base="$work/base"
    mkdir -p "$base/srcbuild"
    git archive 83c9e5d4fbb6ddd6254f8e16d7a3bb4d7bf72dc4 Cargo.toml Cargo.lock src examples third_party | tar -x -C "$base/srcbuild"
    (
        cd "$base/srcbuild"
        export CARGO_TARGET_DIR="$PWD/target"
        cargo build --release --locked
        cp target/release/wepp-forest-rs ../current
    )
    for site in 10336660 14139800; do
        "$PYTHON" -B - "$pkg" "$base" "$site" <<'PY'
from pathlib import Path
import sys
sys.path.insert(0,str(Path(sys.argv[1]).parent/'20261214_residue_validation'))
from sediment import replay
replay(Path(sys.argv[2]),sys.argv[3],'current')
PY
    done
fi
bash "$pkg/hydro.sh" "$base" "$work"
for site in 10336660 14139800; do
    "$PYTHON" -B "$pkg/shear.py" "$base" "$work" "$site"
done
"$PYTHON" -B "$pkg/control.py" "$base" "$work"
"$base/current" watershed "$work/10336660/control10/runs/pw0.run" "$work/negative-verify" --threads 8 --forest-sources
cmp "$work/10336660/control10/routed/water_events.csv" "$work/negative-verify/water_events.csv"
mkdir "$work/report"
"$PYTHON" -B "$pkg/fit.py" "$base" "$work" "$work/report"
"$PYTHON" -B "$pkg/check.py" "$work/report"
"$PYTHON" -B "$pkg/figure.py" "$work/report"
for table in "$pkg"/*.csv; do
    cmp "$table" "$work/report/$(basename "$table")"
done
