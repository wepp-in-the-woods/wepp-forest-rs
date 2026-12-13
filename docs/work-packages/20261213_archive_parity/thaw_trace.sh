#!/usr/bin/env bash
# From the Rust repository, supply a new output directory and a Forest clone.
set -euo pipefail
pkg=$(cd "$(dirname "$0")" && pwd)
work=$(realpath -m "${1:?provide a fresh directory}")
forest=$(realpath "${2:?provide a Forest clone}")
export PATH=/usr/bin:/bin:$PATH FC=/usr/bin/gfortran
mkdir "$work"
git -C "$forest" archive 61bcd8a83c079102be01b9ae9f0ffd0ee5ee490e src fpm-src | tar -xC "$work"
(
    cd "$work/src"
    make clean
    make -j12 wepp
    make -j12 wepp_hill
    cp wepp_hill ../native
    patch --fuzz=0 -p2 <"$pkg/thaw_trace.diff"
    patch --fuzz=0 -p2 <"$pkg/marker_trace.diff"
    make -j12 wepp_hill
    make prepare_watershed_includes
) >"$work/build.log" 2>&1
for lane in native observed zero; do
    deck="$work/$lane-deck"
    python3 -B tools/stage_hillslope.py forest2006/bed-0.00000036/p23.run "$deck"
    (
        cd "$deck/runs"
        binary="$work/src/wepp_hill"
        case "$lane" in
            native) binary="$work/native" ;;
            zero) touch zero_marker ;;
        esac
        "$binary" <p23.run >../log
    )
    grep -q 'WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY' "$deck/log"
    if [[ $lane != native ]]; then
        awk '$1~/^(CELL|HEAT|MELT|RESULT)$/ {$1=$1;print}' "$deck/log" > "$deck/thaw.log"
        grep -E '^(CELL 4 |MELT |RESULT )' "$deck/thaw.log"
    fi
done
for field in wat element; do
    cmp "$work/native-deck/output/H23.$field.dat" "$work/observed-deck/output/H23.$field.dat"
done

python3 - "$work" <<'PY'
import math
import sys
from pathlib import Path

for lane in ("observed", "zero"):
    trace = Path(sys.argv[1]) / (lane + "-deck") / "thaw.log"
    rows = [line.split() for line in trace.read_text().splitlines()]
    inputs = [row for row in rows if row[0] == "CELL"]
    flux = [row for row in rows if row[0] == "MELT"]
    results = [row for row in rows if row[0] == "RESULT"]
    assert len(inputs) == 10 and inputs[3][2] == "2"
    assert (float(inputs[3][4]) == 0) == (lane == "zero")
    assert [int(row[2]) for row in flux] == [3, 4, 10]
    assert [int(row[2]) for row in results] == [3, 4, 10]
    assert float(results[1][3]) == 1 and float(results[1][4]) == 0
    seconds = 3600 - float(results[0][3]) - float(results[1][3])
    melt = float(flux[2][5]) * seconds / 335e6
    remaining = float(inputs[9][4]) - melt
    assert math.isclose(remaining, float(results[2][4]), abs_tol=1e-9)
    assert math.isclose(remaining, 1.86747668e-4, abs_tol=1e-9)
PY

for lane in native observed empty cleared; do
    deck="$work/marker-$lane"
    python3 -B tools/stage_hillslope.py forest2006/young-forest-clay-loam/p23.run "$deck"
    (
        cd "$deck/runs"
        binary="$work/src/wepp_hill"
        case "$lane" in
            native) binary="$work/native" ;;
            empty) touch empty ;;
            cleared) touch empty clearflag ;;
        esac
        "$binary" <p23.run >../log
    )
    grep -q 'WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY' "$deck/log"
    if [[ $lane != native ]]; then
        awk '$1~/^(FINE|DEPTH)$/ {$1=$1;print}' "$deck/log" > "$deck/marker.log"
        grep -E '^(FINE 1 1 |DEPTH )' "$deck/marker.log"
    fi
done
for field in wat element; do
    cmp "$work/marker-native/output/H23.$field.dat" "$work/marker-observed/output/H23.$field.dat"
done

python3 - "$work" <<'PY'
import math
import sys
from pathlib import Path

def read(lane):
    trace = Path(sys.argv[1]) / ("marker-" + lane) / "marker.log"
    rows = [line.split() for line in trace.read_text().splitlines()]
    cells = [list(map(float, r[1:])) for r in rows if r[0] == "FINE"]
    depths, = [list(map(float, r[1:])) for r in rows if r[0] == "DEPTH"]
    return cells, depths

native, front = read("observed")
empty, marked = read("empty")
cleared, plain = read("cleared")
assert native[0][4] > 0 and empty[0][4] == 0
assert native[0][2] == empty[0][2] == 2 and cleared[0][2] == 0
assert native[1:] == empty[1:] == cleared[1:]
assert empty[0][3:] == cleared[0][3:]
assert math.isclose(native[0][4] + native[0][5] * .01, empty[0][5] * .01, abs_tol=1e-10)
assert front == marked
gap = .07 - native[6][3]
assert marked[:2] == [0, 0] and math.isclose(marked[2], gap, abs_tol=1e-8)
assert plain[1:3] == [0, 0] and math.isclose(plain[0], gap, abs_tol=1e-8)
for depths in (plain, marked):
    assert math.isclose(depths[3], .28, abs_tol=5e-8)
    assert math.isclose(depths[4], .28 - gap, abs_tol=5e-8)
PY
