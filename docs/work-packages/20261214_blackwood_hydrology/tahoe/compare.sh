#!/usr/bin/env bash
set -euo pipefail
pkg=$(dirname "$(realpath "$0")")
work=$(mktemp -d "${WORK_ROOT:-/home/workdir}/blackwood-tahoe.XXXXXXXX")
echo "$work"
export TMPDIR="$work" MPLCONFIGDIR="$work/mpl" OPENBLAS_NUM_THREADS=1
py=${PYTHON:-/workdir/wepppy/.venv/bin/python}
cargo build --release --locked
cd "$work"
cp "$pkg/archives" .
mkdir refs
ssh wepp1 'hostname; pwd; date -Is'
# Fetch just the existing outlet files. Keep the other simulation inputs local.
{
  sed 's|$|/wepp/output/chanwb.out|' archives
  head -1 archives | sed 's|$|/wepp/output/ebe_pw0.txt|'
} | ssh wepp1 'cd /geodata/weppcloud_runs && tar -czf - -T -' | tar -xzf - -C refs
curl -fsSL 'https://api.waterdata.usgs.gov/ogcapi/v1/collections/daily/items?monitoring_location_id=USGS-10336660&parameter_code=00060&statistic_id=00003&datetime=1990-01-01/2016-12-31&limit=10000&f=json' -o daily.json
"$py" -B "$pkg/../stage.py" "$work/base"
bash "$pkg/../grid.sh" "$work/base" "$work/long" < "$pkg/grid"
"$py" -B "$pkg/extract.py" "$pkg/.." > sources.txt
"$py" -B "$pkg/score_tahoe.py" combined.csv scores.csv
"$py" -B "$pkg/plot.py"
