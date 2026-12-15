#!/usr/bin/env bash
# Run from the Rust root. All modified sources and staged decks go to fresh scratch.
set -euo pipefail
pkg=$(realpath "$(dirname "$0")")
w=$(mktemp -d "${WORK_ROOT:-/home/workdir}/interval-channel.XXXXXXXX")
echo "$w"
py=${PYTHON:-/workdir/wepppy/.venv/bin/python}
bin=$PWD/target/release/wepp-forest-rs
"$py" -B tools/run_m4.py --case sediment "${FOREST:-/workdir/wepp-forest}" "$w/m4"
"$py" -B "$pkg/../20261214_hourly_event/route.py" "$w" "$bin" diagnostics/hillslopes/roads/mcminnville
mkdir "$w/alter"
cp -r Cargo.toml Cargo.lock src examples third_party "$w/alter/"
cp -r "$w/m4" "$w/delay"
(
    cd "$w/alter"
    sed -i '/for series in \[water, sediment\]/i\            let mut probe = *sediment; if r.year == 2 \&\& r.day == 219 {probe.swap(0,1);} let sediment = \&probe;' src/continuous/hbp.rs
    cargo build --locked --release
    target/release/wepp-forest-rs write-pass "$w/delay/runs/p3.run" 3 > "$w/delay/output/H3.hbp"
)
cmp -s "$w/m4/output/H3.hbp" "$w/delay/output/H3.hbp" && exit 1
"$bin" watershed "$w/delay/runs/pw0.run" "$w/delay/changed"
diff -rq "$w/m4/routed" "$w/delay/changed"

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
libs=(target/release/deps/libopenwepp_input_contract-*.rlib)
rustc --edition=2024 -O "$pkg/../20261215_watershed_hourly_review/check.rs" -o "$w/check" -L dependency=target/release/deps \
    --extern openwepp_input_contract="$(ls -t "${libs[@]}" | head -1)"
"$w/check" "$w"/bw/output/H*.hbp > "$w/bw.csv" 2> "$w/bw.none"
runs="$w/runs"
mkdir "$runs"
for case in m4 delay road_route; do
    for mode in runoff hourly; do
        "$bin" watershed "$w/$case/runs/pw0.run" "$runs/${case}_$mode" --threads 1 --sediment "$mode"
    done
done
# Optional native producer, built with WQ and hourly HBP support.
if [[ -n ${FOREST_HILL:-} ]]; then
    forest_hill=$(realpath "$FOREST_HILL")
    mkdir -p "$w/f_m4/output"
    cp -r "$w/m4/runs" "$w/f_m4/"
    (
        cd "$w/f_m4/runs"
        for i in 1 2 3; do
            "$forest_hill" < "p$i.run" > "../hill$i.log" 2>&1
            grep -q 'COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY' "../hill$i.log"
        done
    )
    for mode in daily runoff hourly; do
        "$bin" watershed "$w/f_m4/runs/pw0.run" "$runs/f_m4_$mode" --threads 1 --sediment "$mode"
    done
fi

# Run the exact same watershed and HBP files with independent bed histories.
pids=()
for mode in daily runoff hourly; do
    "$bin" watershed "$w/bw/runs/pw0.run" "$runs/$mode" --threads 12 --sediment "$mode" &
    pids+=("$!")
done
for pid in "${pids[@]}"; do wait "$pid"; done
"$py" "$pkg/sensitivity.py" "$w"
"$py" "$pkg/controls.py" "$w" "$runs" "$w/results"
"$py" "$pkg/analyze.py" "$w" "$runs" "$w/results"
"$py" "$pkg/plot.py" "$w/results"
for file in "$w/results/"*.csv; do diff -u "$pkg/$(basename "$file")" "$file"; done
