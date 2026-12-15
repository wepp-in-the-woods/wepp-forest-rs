#!/usr/bin/env bash
# Use the completed hourly runoff and Disturbed comparison workspaces.
set -euo pipefail
previous=$(realpath "$1")
data=$(realpath "$2")
pkg=$(dirname "$(realpath "$0")")
repo=$(realpath "$pkg/../../..")
hour="$pkg/../20261214_hourly_runoff_trial"
py=${PYTHON:-/workdir/wepppy/.venv/bin/python}
work=$(mktemp -d "${WORK_ROOT:-/home/workdir}/hoursed.XXXXXXXX")
echo "$work"
export OPENBLAS_NUM_THREADS=1 TMPDIR="$work" MPLCONFIGDIR="$work/mpl"
mkdir "$work/rust"
git -C "$repo" archive 911211cb69a78e3b01c6ff0db097057118678f30 Cargo.toml Cargo.lock src third_party examples docs tests/fixtures | tar -C "$work/rust" -xf -
cd "$work/rust"
patch -p1 --fuzz=0 < "$hour/trial.patch"
cp "$hour/hourly.rs" src/continuous/
patch -p1 --fuzz=0 < "$pkg/probe.patch"
cp "$pkg/study.rs" "$pkg/wave.rs" src/continuous/
cargo test --lib --locked
cargo build --release --locked
for feed in day travel byhour both uniform tail; do
    "$py" -B "$pkg/run.py" "$work" "$previous" "$data" 16 "$feed"
done
for cells in 8 32; do
    "$py" -B "$pkg/run.py" "$work" "$previous" "$data" "$cells" day
done
"$py" -B "$pkg/analyze.py" "$work" "$previous" "$data"
"$py" -B "$pkg/plot.py" "$work"
for f in "$work/report/"*.csv; do cmp "$f" "$pkg/$(basename "$f")"; done

# Optional second pass with the pinned donor's hourly aggregation.
if [[ -n ${OPENWEPP:-} ]]; then
    mkdir -p "$work/donor-check/rust"
    cp -r "$work/rust"/{src,Cargo.*,docs,examples,third_party,tests} "$work/donor-check/rust/"
    "$py" -B "$pkg/check_fold.py" "$work/donor-check/rust" "$OPENWEPP"
    (cd "$work/donor-check/rust" && cargo build --locked --release)
    "$py" -B "$pkg/run.py" "$work/donor-check" "$previous" "$data" 16 day
    for f in "$work/day16/"*.parquet; do cmp "$f" "$work/donor-check/day16/$(basename "$f")"; done
fi
