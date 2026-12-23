#!/usr/bin/env bash
# Manual S13 replay from the repository root. Supply an empty scratch directory
# or one containing the original NOAA and USGS downloads.
set -euo pipefail
study=$(dirname "$0")
project=$1
archive=$2
work=$3
mkdir -p "$work"
sha256sum --quiet -c "$study/aso.sha256"
(cd "$project" && sha256sum --quiet -c -) < "$study/terrain.sha256"
fetch_record() {
    if [[ ! -f $1 ]]; then
        curl --fail --silent --show-error --location --retry 2 "$2" -o "$1.part"
        mv "$1.part" "$1"
    fi
}
while read -r digest name; do
    case "$name" in
        SNODAS_201701*) folder=2017/01_Jan ;;
        SNODAS_201804*) folder=2018/04_Apr ;;
        *) exit 1 ;;
    esac
    fetch_record "$work/$name" "https://noaadata.apps.nsidc.org/NOAA/G02158/masked/$folder/$name"
done < "$study/snodas.sha256"
(cd "$work" && sha256sum --quiet -c -) < "$study/snodas.sha256"
for start in 2017-01-07 2018-04-06; do
    if [[ $start == 2017* ]]; then end=2017-01-10; else end=2018-04-09; fi
    fetch_record "$work/USGS_$start.json" "https://waterservices.usgs.gov/nwis/iv/?format=json&sites=10336660&startDT=$start&endDT=$end&parameterCd=00060,00010,00065&siteStatus=all"
done
.venv/bin/python -B "$study/stocks.py" "$archive" "$work/stocks.npz"
.venv/bin/python -B "$study/depth.py" "$archive" "$work"
uv run --locked --isolated --group analysis --group geo python -B "$study/compare.py" "$project" "$archive" "$work" "$work/check"
for file in "$study"/*.csv; do
    cmp "$file" "$work/check/${file##*/}"
done
