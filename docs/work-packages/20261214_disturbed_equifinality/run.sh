#!/usr/bin/env bash
# Run from the Rust root with the indicated WEPPpy checkout and a Forest clone.
set -euo pipefail
pkg=$(dirname "$(realpath "$0")")
wp=${WEPPPY:-/workdir/wepppy}
fr=${FOREST_REPO:-/workdir/wepp-forest}
py=${PYTHON:-$wp/.venv/bin/python}
export PYTHON="$py" OPENBLAS_NUM_THREADS=1
work=$(mktemp -d "${WORK_ROOT:-/home/workdir}/equif.XXXXXXXX")
echo "$work"
export TMPDIR="$work" MPLCONFIGDIR="$work/mpl"
cargo build --release --locked
mkdir "$work/probe" "$work/default"
cp -r Cargo.toml Cargo.lock src examples third_party "$work/probe/"
(cd "$work/probe" && patch --fuzz=0 -p1 < "$pkg/probe.patch" && cargo build --release --locked)
git -C "$fr" archive 23918d27f54dde8e45ee55b244080f1091fec517 src fpm-src | tar -xf - -C "$work/default"
PATH=/usr/bin:/bin:$PATH make -C "$work/default/src" -j12 wepp_hill > "$work/build.log" 2>&1
old="$wp/wepp_runner/bin/wepp_260430_hill"
echo "3b2fdd2b7a9e264b84f1e7b161dfb0730d49d3cb652218139efeb3ba17d7a160  $old" | sha256sum -c -
"$py" -B "$pkg/stage.py" "$wp" "$work"
cmp "$work/cases.csv" "$pkg/cases.csv"
runs="$work/canonical/runs"
"$py" -B "$pkg/native.py" "$runs" "$old" "$work/april"
"$py" -B "$pkg/native.py" "$runs" "$work/default/src/wepp_hill" "$work/forest-now"
bash "$pkg/mix.sh" "$work" "$fr"
"$py" -B "$pkg/run.py" "$work" "$work" "$runs"
"$py" -B "$pkg/run.py" "$work" "$work" "$runs" current
"$py" -B "$pkg/check.py" "$work"
"$py" -B "$pkg/score.py" "$work"
"$py" -B "$pkg/plot.py" "$work/report"
for f in "$work/report/"*.csv; do cmp "$f" "$pkg/$(basename "$f")"; done
mkdir "$work/timing"
cp -r Cargo.toml Cargo.lock src examples third_party "$work/timing/"
(cd "$work/timing" && patch --fuzz=0 -p1 < "$pkg/timing.patch" && cargo build --release --locked)
"$py" -B "$pkg/hourly.py" "$work"
"$py" -B "$pkg/peaks.py" "$work"
"$py" -B "$pkg/distribution.py" "$work"
"$py" -B "$pkg/storms.py" "$work"
for f in "$work/report/"*.csv; do cmp "$f" "$pkg/$(basename "$f")"; done
