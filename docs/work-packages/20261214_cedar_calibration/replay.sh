#!/usr/bin/env bash
# From the Rust repository root, with a fresh output directory.
set -euo pipefail
src=$(realpath "${1:?Cedar snapshot}")
mkdir "${2:?new workspace}"
work=$(realpath "$2")
pkg=$(dirname "$(realpath "$0")")
py=${PYTHON:-python3}
export TMPDIR="$work" OPENBLAS_NUM_THREADS=1 MPLCONFIGDIR="$work/mpl"
export LC_ALL=C
unset WQ_RESEARCH_REV
(cd "$src"; sha256sum *.run *.sol *.slp *.cli *.man *.txt *.inp pw0.str pw0.chn pw0.imp |sha256sum)
cargo build --release --locked
"$py" -B "$pkg/gauge.py" "$work"
"$py" -B "$pkg/climate.py" "$src" "$work"

cases=()
trial() {
    local name=$1 k=$2
    shift 2
    "$py" -B "$pkg/run.py" "$src" "$work/$name" 1 "$k" 0 16 8 "$@"
    cases+=("$name")
}
trial control .04
trial et1.1 .04 1.1
trial et1.0 .04 1.0
trial rock0.5 .04 1.1 .5
trial rock0.25 .04 1.1 .25
trial base0.02 .02 1.1 .25
trial base0.08 .08 1.1 .25
trial base0.12 .12 1.1 .25
"$py" -B "$pkg/score.py" "$work" "${cases[@]}"
"$py" -B "$pkg/report.py" "$work" --rust-only
"$py" -B "$pkg/hydrographs.py" --csv "$work/daily.csv" --output "$work/hydrographs"
if [[ ${3:-} == --rust-only ]]; then exit 0; fi
selected=$(cat "$work/selection.txt")
[[ "$selected" == base0.12 ]] || { echo "Check changed selection before native validation"; exit 1; }
mkdir "$work/native"
git -C ../wepp-forest archive 076cfc22597e92e5ba6fd8151b5cc6797dfd05ba \
    src fpm-src tools/build_wepp_wq_library.sh tools/build_wepp_wq_pair.sh | tar -x -C "$work/native"
bash "$work/native/tools/build_wepp_wq_pair.sh" ../WEPP-WQ "$work/bin"
"$py" -B "$pkg/forest.py" route "$work" control &
control=$!
"$py" -B "$pkg/forest.py" route "$work" "$selected" &
calibrated=$!
"$py" -B "$pkg/forest.py" hills "$work" reference "$src" 16 .04
"$py" -B "$pkg/boundary.py" "$work" --extract
mkdir "$work/selected"
ln -s "$work/bin" "$work/selected/bin"
ln -s "$work/$selected" "$work/selected/control"
"$py" -B "$pkg/forest.py" hills "$work/selected" reference "$src" 16 .12 1.1 .25
"$py" -B "$pkg/boundary.py" "$work/selected" --extract
wait "$control"
wait "$calibrated"
"$py" -B "$pkg/report.py" "$work"
