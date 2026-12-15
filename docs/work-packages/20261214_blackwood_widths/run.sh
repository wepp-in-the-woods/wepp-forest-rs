#!/usr/bin/env bash
# Run from the Rust checkout. An existing full/rock25 deck can be supplied.
set -euo pipefail
pkg=$(dirname "$(realpath "$0")")
work=$(mktemp -d "${WORK_ROOT:-/home/workdir}/bwwidth.XXXXXXXX")
echo "$work"
export TMPDIR="$work" MPLCONFIGDIR="$work/mpl" OPENBLAS_NUM_THREADS=1
py=${PYTHON:-/workdir/wepppy/.venv/bin/python}
hydro="$pkg/../20261214_blackwood_hydrology"
channel="$pkg/../20261214_blackwood_channel"
archive=/wc1/runs/th/throbbing-sylvan
peridot=${PERIDOT_BIN:-/workdir/wepppy/wepppy/topo/peridot/bin/wbt_abstract_watershed}
wb=${WBT_BIN:-/workdir/areaup-wb/WBT/whitebox_tools}
mkdir -p "$work/dem/wbt" "$work/watershed" "$work/report"
cp "$archive/dem/wbt/"{bound,flovec,chnjnt,netw0,strahler,relief,floaccum,fvslop,netful,netful0,taspec}.tif "$archive/dem/wbt/outlet.geojson" "$work/dem/wbt/"
cp "$archive/dem/dem.tif" "$work/dem/"
(
    cd "$work/dem/wbt"
    "$wb" -r=HillslopesTopaz --wd="$PWD/" --dem=relief.tif --d8_pntr=flovec.tif --streams=netw0.tif --pour_pts=outlet.geojson --watershed=bound.tif --chnjnt=chnjnt.tif --order=strahler.tif --subwta=subwta.tif --netw=netw.tsv
    cd "$work"
    "$peridot" "$work" --ncpu 4 --bieger2015-widths --skip-flowpaths > pd.log 2>&1
    "$py" -B "$pkg/geometry.py" "$archive"
    cmp blackwood_widths.csv "$pkg/blackwood_widths.csv"
)
if [[ -z ${FOREST_BIN:-} ]]; then
    bash "${FOREST_ROOT:?set FOREST_ROOT or FOREST_BIN}/tools/build_wepp_wq_pair.sh" "${WQ_ROOT:?set WQ_ROOT}" "$work/bin"
    FOREST_BIN="$work/bin/wepp"
fi
cargo build --release --locked
if [[ $# == 0 ]]; then
    "$py" -B "$hydro/stage.py" "$work/base"
    grep '^rock25 ' "$hydro/selected.txt" | bash "$hydro/grid.sh" "$work/base" "$work/full"
    deck="$work/full/rock25"
else
    deck=$(realpath "$1")
fi
for variant in observer probe; do
    mkdir "$work/$variant"
    cp -r Cargo.toml Cargo.lock src examples third_party "$work/$variant/"
done
(cd "$work/observer" && patch -p1 < "$channel/observe.patch" && cargo build --release --locked)
"$py" -B "$pkg/route_widths.py" "$deck" "$work" "$FOREST_BIN"
(cd "$work/probe" && patch -p1 < "$pkg/held_width.patch" && bash "$pkg/probe.sh" "$work")
"$py" -B "$pkg/calibrate.py" "$work" "$work/report"
"$py" -B "$channel/budget.py" "$work" "$work/report"
"$py" -B "$pkg/compare.py" "$work" "$work/report"
"$py" -B "$pkg/check.py" "$work/report"
"$py" -B "$pkg/figure.py" "$work/report" "$work/blackwood_widths.csv"
for file in "$work/report/"*.csv; do
    cmp "$file" "$pkg/$(basename "$file")"
done
