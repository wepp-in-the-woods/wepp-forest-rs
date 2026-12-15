#!/usr/bin/env bash
# Supply full hydrology histories, the corrected t19 run and the Disturbed workspace.
set -euo pipefail
pkg=$(dirname "$(realpath "$0")")
eqpkg="$pkg/../20261214_disturbed_equifinality"
full=$(realpath "$1")
t19=$(realpath "$2")
eq=$(realpath "$3")
wp=${WEPPPY:-/workdir/wepppy}
py=${PYTHON:-$wp/.venv/bin/python}
work=$(mktemp -d "${WORK_ROOT:-/home/workdir}/bwflood.XXXXXXXX")
echo "$work"
export TMPDIR="$work" MPLCONFIGDIR="$work/mpl" OPENBLAS_NUM_THREADS=1
cargo build --release --locked
mkdir "$work/observer"
cp -r Cargo.toml Cargo.lock src examples third_party "$work/observer/"
(cd "$work/observer" && patch --fuzz=0 -p1 < "$pkg/../20261214_blackwood_channel/observe.patch" && cargo build --release --locked)
"$py" -B "$pkg/route.py" "$full" "$t19" "$work/observer/target/release/wepp-forest-rs" "$work"
"$py" -B "$eqpkg/native.py" "$full/rock25/runs" "$wp/wepp_runner/bin/wepp_260430_hill" "$work/april"
"$py" -B "$eqpkg/run.py" "$eq" "$work" "$full/rock25/runs"
"$py" -B "$pkg/floods.py" "$full" "$work"
"$py" -B "$pkg/plot.py" "$work/report"
for f in "$work/report/"*.csv; do cmp "$f" "$pkg/$(basename "$f")"; done
