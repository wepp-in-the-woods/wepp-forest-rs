#!/usr/bin/env bash
# Run from the Rust root. All modified sources and staged decks go to fresh scratch.
set -euo pipefail
pkg=$(realpath "$(dirname "$0")")
w=$(mktemp -d "${WORK_ROOT:-/home/workdir}/hourly-review.XXXXXXXX")
echo "$w"
py=${PYTHON:-/workdir/wepppy/.venv/bin/python}
pin=ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2
mkdir "$w/open"
git -C "${OPENWEPP:-/workdir/openWEPP}" archive "$pin" Cargo.toml Cargo.lock crates tests/fixtures/infile docs/specifications | tar x -C "$w/open"
(
    cd "$w/open"
    tests=crates/openwepp-watershed-orchestrator/src/lib_mod/kernel/hourly_tests.rs
    cargo test --locked -p openwepp-watershed-orchestrator --lib wshedw11
    sed -i '$d' "$tests"
    printf '    include!("%s/probe.rs");\n}\n' "$pkg" >> "$tests"
    cargo test --locked -p openwepp-watershed-orchestrator --lib wscompare -- --nocapture |
        grep -E '^length=|^probe |^hours ' | sed 's/ *$//' > "$w/probe.txt"
    diff -u "$pkg/probe.txt" "$w/probe.txt"
)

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
"$bin" watershed "$w/bw/runs/pw0.run" "$w/bw/point" --threads 12
"$bin" watershed "$w/bw/runs/pw0.run" "$w/bw/average" --threads 12 --interval-average
cp src/continuous/hbp.rs "$w/alter/src/continuous/"
(
    cd "$w/alter"
    patch -p1 < "$pkg/observe.patch"
    cargo build --release --locked
    target/release/wepp-forest-rs watershed "$w/bw/runs/pw0.run" "$w/bw/obs" --threads 12 2>"$w/bw/diag"
)
diff -rq "$w/bw/point" "$w/bw/obs"
libs=(target/release/deps/libopenwepp_input_contract-*.rlib)
rustc --edition=2024 -O "$pkg/check.rs" -o "$w/check" -L dependency=target/release/deps \
    --extern openwepp_input_contract="$(ls -t "${libs[@]}" | head -1)"
for case in bw m4 road_route; do
    "$w/check" "$w/$case"/output/H*.hbp > "$w/$case.csv" 2> "$w/$case.none"
done
"$py" "$pkg/analyze.py" "$w" | tee "$w/summary.txt"
diff -u "$pkg/windows.csv" "$w/windows.csv"
diff -u "$pkg/summary.txt" "$w/summary.txt"
