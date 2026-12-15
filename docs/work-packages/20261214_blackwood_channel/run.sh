#!/usr/bin/env bash
# From the Rust checkout. FOREST_BIN is the native HBP 2.1 watershed executable.
set -euo pipefail
pkg=$(dirname "$(realpath "$0")")
work=$(mktemp -d "${WORK_ROOT:-/home/workdir}/bwchannel.XXXXXXXX")
echo "$work"
export TMPDIR="$work" MPLCONFIGDIR="$work/mpl" OPENBLAS_NUM_THREADS=1
py=${PYTHON:-/workdir/wepppy/.venv/bin/python}
hydro="$pkg/../20261214_blackwood_hydrology"
if [[ -z ${FOREST_BIN:-} ]]; then
    bash "${FOREST_ROOT:?set FOREST_ROOT or FOREST_BIN}/tools/build_wepp_wq_pair.sh" "${WQ_ROOT:?set WQ_ROOT}" "$work/bin"
    FOREST_BIN="$work/bin/wepp"
fi
cargo build --release --locked
if [[ $# == 0 ]]; then
    "$py" -B "$hydro/stage.py" "$work/base"
    grep '^rock25 ' "$hydro/selected.txt" | bash "$hydro/grid.sh" "$work/base" "$work/full"
    deck="$work/full/rock25"
else
    deck=$(realpath "$1")
fi
mkdir "$work/observer"
cp -r Cargo.toml Cargo.lock src examples third_party "$work/observer/"
(
    cd "$work/observer"
    patch -p1 < "$pkg/observe.patch"
    cargo build --release --locked
)
"$py" -B "$pkg/replay.py" "$deck" "$work" "$FOREST_BIN" rust forest trace
"$py" -B "$pkg/budget.py" "$work" "$work/report"
"$py" -B "$pkg/score.py" "$work" "$work/report"
"$py" -B "$pkg/check.py" "$work/report"
"$py" -B "$pkg/figure.py" "$work/report"
for result in "$work/report/"*.csv; do
    cmp "$result" "$pkg/$(basename "$result")"
done
