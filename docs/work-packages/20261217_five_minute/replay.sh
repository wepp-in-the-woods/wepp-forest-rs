#!/usr/bin/env bash
# Run from a checkout containing the work package. No production files change.
set -euo pipefail
pkg=$(dirname "$(realpath "$0")")
root=$(realpath "$pkg/../../..")
work=$(mktemp -d "${WORK_ROOT:-/tmp}/five-minute.XXXXXXXX")
echo "$work"
py=${PYTHON:-python3}
export MPLCONFIGDIR="$work/mpl" OPENBLAS_NUM_THREADS=1
# Common ancestor of the release and main with identical model and Cargo inputs.
pin=9a9733e85a90837362feabff84e39e7aa9df7b09
git -C "$root" archive "$pin" Cargo.toml Cargo.lock src third_party examples docs/run-files tests/fixtures | tar -C "$work" -xf -
export CARGO_TARGET_DIR="$work/target"
(cd "$work" && cargo build --release --locked)
"$py" -B "$pkg/run.py" "$work" base
(cd "$work" && patch --fuzz=0 -p1 < "$pkg/probe.patch")
git -C "$root" show "$pin:docs/work-packages/20261214_hourly_sediment/wave.rs" > "$work/src/continuous/wave.rs"
cat "$pkg/clock.rs" "$pkg/probe.rs" >> "$work/src/continuous/erosion.rs"
(cd "$work" && cargo build --release --locked)
"$py" -B "$pkg/run.py" "$work" probe
"$py" -B "$pkg/analyze.py" "$work"
"$py" -B "$pkg/plot.py" "$work/results"
echo "Results in $work/results"
