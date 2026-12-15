#!/usr/bin/env bash
# STUDY is the completed armoring study including its no_detach control.
set -euo pipefail
pkg=$(dirname "$(realpath "$0")")
study=$(realpath -e "$1")
out=$(realpath -m "$2")
cd "$pkg/../../.."
py=${PYTHON:-/workdir/wepppy/.venv/bin/python}
threads=${THREADS:-8}
mkdir "$out"
export MPLCONFIGDIR="$out/mpl" OPENBLAS_NUM_THREADS=1
unset CARGO_TARGET_DIR
for var in "${!WEPP_@}"; do unset "$var"; done
cargo build --release --locked
black="$study/black"
zero="$study/decks/black_no_detach"
bull="$study/bull"
run_case() {
    local bin=target/release/wepp-forest-rs
    if [[ "$2" == *hourly* ]]; then bin="$out/legacy/target/release/wepp-forest-rs"; fi
    "$bin" watershed "$1/runs/pw0.run" "$out/$2" --sediment "$3" --threads "$threads"
}
run_case "$black" daily daily
run_case "$zero" daily0 daily
diff -rq "$black/routed" "$out/daily"
diff -rq "$study/black_no_detach" "$out/daily0"
"$py" -B "$pkg/../20261215_channel_armoring/flow/delivery.py" "$study" "$out"
diff -u "$pkg/../20261215_channel_armoring/flow/delivery.csv" "$out/delivery.csv"
# The ten-section hourly comparator predates the storage model.
mkdir "$out/legacy"
git archive fa2d8a371cdccb4abfd1366c36e5608a3b18e50b Cargo.toml Cargo.lock examples src third_party | tar -C "$out/legacy" -xf -
(cd "$out/legacy" && cargo build --release --locked)
run_case "$black" hourly hourly
run_case "$zero" hourly0 hourly
run_case "$bull" bull_hourly hourly
run_case "$black" mobile hourly
run_case "$zero" mobile0 hourly
run_case "$bull" bull_mobile hourly
"$py" -B "$pkg/controls.py" "$out" "$black"
"$py" -B "$pkg/allocation.py" "$out" "$black"
"$py" -B "$pkg/analyze.py" "$study" "$out" "$out/report"
"$py" -B "$pkg/spatial.py" "$study" "$out" "$out/report"
"$py" -B "$pkg/geometry.py" "$black" "$out/report"
"$py" -B "$pkg/plot.py" "$out/report"
