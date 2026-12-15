#!/usr/bin/env bash
# From the Rust root. Optional first argument is an interval-package scratch root.
set -euo pipefail
pkg=$(dirname "$(realpath "$0")")
w=$(mktemp -d "${WORK_ROOT:-/home/workdir}/blackwood-fit.XXXXXXXX")
echo "$w"
py=${PYTHON:-/workdir/wepppy/.venv/bin/python}
bin=$PWD/target/release/wepp-forest-rs
export LC_ALL=C OPENBLAS_NUM_THREADS=1 MPLCONFIGDIR="$w/mpl"
cargo build --locked --release
if [[ $# == 1 ]]; then
    ln -s "$(realpath "$1/bw")" "$w/bw"
else
    hydro=$pkg/../20261214_blackwood_hydrology
    "$py" -B "$hydro/stage.py" "$w/base"
    # Stage the rock25 edits only. Bypass the older script's Forest-source runs.
    "$py" -B - "$hydro" "$w" <<'STAGE'
from pathlib import Path
import sys
sys.path.insert(0, sys.argv[1])
import simulate
root = Path(sys.argv[2]).resolve()
simulate.run.hills = simulate.run.route = lambda *_: None
simulate.trial(root / "base", root / "bw", 0.65, 0.0, 0.25, 0.04, 13, 6)
STAGE
    export bin w
    seq 1 586 | xargs -n1 -P16 bash -c '"$bin" write-pass "$w/bw/runs/p$1.run" "$1" > "$w/bw/output/H$1.hbp"' _
fi
libs=(target/release/deps/libopenwepp_input_contract-*.rlib)
rustc --edition=2024 -O "$pkg/../20261215_watershed_hourly_review/check.rs" -o "$w/check" -L dependency=target/release/deps \
    --extern openwepp_input_contract="$(ls -t "${libs[@]}" | head -1)"
"$w/check" "$w"/bw/output/H*.hbp > "$w/bw.csv" 2> "$w/bw.none"
"$py" -B "$pkg/inputs.py" "$w"
"$py" -B "$pkg/route.py" "$w/bw" "$w" daily
"$py" -B "$pkg/refine.py" "$w" > "$w/refine.txt"
mapfile -t refine < "$w/refine.txt"
"$py" -B "$pkg/route.py" "$w/bw" "$w" daily "${refine[@]}"
score() {
    "$py" -B "$pkg/score.py" "$w" "$1" --fit
    "$py" -B "$pkg/score.py" "$w" "$1"
}
score daily
"$py" -B "$pkg/robustness.py" "$w"
"$py" -B "$pkg/supply.py" "$w/bw" "$w"
"$py" -B "$pkg/observe.py" "$w"
"$py" -B "$pkg/budget.py" "$w"
"$py" -B "$pkg/remove.py" "$w"
"$py" -B "$pkg/widths.py" "$w/bw" "$w/corrected"
"$py" -B "$pkg/extra.py" > "$w/widths.txt"
cat "$w/refine.txt" >> "$w/widths.txt"
mapfile -t corrected < "$w/widths.txt"
"$py" -B "$pkg/route.py" "$w/corrected" "$w/fixed" daily 1,19 "${corrected[@]}"
ln -s "$w/fixed/daily" "$w/widths"
score widths
"$py" -B "$pkg/armor.py" "$w"
"$py" -B "$pkg/october.py" "$w"
if [[ -z ${FOREST_BIN:-} ]]; then
    # Extract the compared revision without changing any Forest checkout.
    mkdir "$w/forest"
    git -C "${FOREST_ROOT:-/workdir/wepp-forest}" archive \
        a5f02931ca89433b8d3fd4cb1b79784edaabffb1 src fpm-src \
        tools/build_wepp_wq_pair.sh tools/build_wepp_wq_library.sh | tar -x -C "$w/forest"
    env -u WQ_RESEARCH_REV bash "$w/forest/tools/build_wepp_wq_pair.sh" \
        "${WQ_ROOT:-/workdir/WEPP-WQ}" "$w/bin"
    FOREST_BIN="$w/bin/wepp"
fi
"$py" -B "$pkg/native.py" "$w" "$FOREST_BIN"
"$py" -B "$pkg/parity.py" "$w"
if [[ $# == 1 ]]; then
    mkdir -p "$w/hourly/k1_s19"
    ln -s "$w/daily/k1_s19/runs" "$w/hourly/k1_s19/runs"
    ln -s "$(realpath "$1/runs/hourly")" "$w/hourly/k1_s19/routed"
else
    "$py" -B "$pkg/route.py" "$w/bw" "$w" hourly 1,19 --threads 12
fi
"$py" -B "$pkg/inputs_hourly.py" "$w" > "$w/hourly.txt"
mapfile -t timed < "$w/hourly.txt"
"$py" -B "$pkg/route.py" "$w/bw" "$w" hourly "${timed[@]}" --threads 10 --jobs 3
score hourly
"$py" -B "$pkg/check.py" "$w"
"$py" -B "$pkg/ranges.py" "$w"
"$py" -B "$pkg/plot.py" "$w/report"
for file in "$w/report/"*.csv; do diff -u "$pkg/$(basename "$file")" "$file"; done
