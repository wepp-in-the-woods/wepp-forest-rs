#!/usr/bin/env bash
# First argument is the completed 20261214_disturbed_hourly_peak workspace.
set -euo pipefail
data=$(realpath "$1")
pkg=$(dirname "$(realpath "$0")")
repo=$(realpath "$pkg/../../..")
prev="$pkg/../20261214_disturbed_equifinality"
wp=${WEPPPY:-/workdir/wepppy}
py=${PYTHON:-$wp/.venv/bin/python}
work=$(mktemp -d "${WORK_ROOT:-/home/workdir}/wb16.XXXXXXXX")
echo "$work"
export OPENBLAS_NUM_THREADS=1 TMPDIR="$work" MPLCONFIGDIR="$work/mpl"
mkdir "$work/rust"
git -C "$repo" archive 911211cb69a78e3b01c6ff0db097057118678f30 Cargo.toml Cargo.lock src third_party examples docs tests/fixtures | tar -C "$work/rust" -xf -
cd "$work/rust"
cargo build --release --locked
cp target/release/wepp-forest-rs "$work/baseline"
patch -p1 --fuzz=0 < "$pkg/trial.patch"
cp "$pkg/hourly.rs" src/continuous/
cargo test --locked --lib
cargo build --release --locked
echo "d8ea3a07a29ef1e754c5362bd7931cc3a93486d75faa32df5c5f2e821c22d698  $wp/wepp_runner/bin/wepp_261010_hill" | sha256sum -c -
echo "210d48da09ff60707ba2404dd32af1f0a74e95437d2cb900c5408121141a1936  $wp/wepp_runner/bin/wepp_261029_hill" | sha256sum -c -
for v in 261010 261029; do
    "$py" -B "$prev/native.py" "$data/distinct" "$wp/wepp_runner/bin/wepp_${v}_hill" "$work/$v"
done
"$py" -B "$pkg/run.py" "$work" "$data"
"$py" -B "$pkg/analyze.py" "$work" "$data"
"$py" -B "$pkg/sources.py" "$work" "$data"
"$py" -B "$pkg/plot.py" "$work"
for f in "$work/report/"*.csv; do cmp "$f" "$pkg/$(basename "$f")"; done
