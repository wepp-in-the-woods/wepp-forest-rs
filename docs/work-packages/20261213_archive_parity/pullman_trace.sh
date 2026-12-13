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
    patch --fuzz=0 -p2 <"$pkg/pullman_trace.diff"
    make -j12 wepp_hill
    make prepare_watershed_includes
) >"$work/build.log" 2>&1
for lane in clean observed; do
    deck="$work/$lane"
    python3 -B tools/stage_hillslope.py cloud/su/subtle-shipowner/wepp/runs/p16.run "$deck"
    binary="$work/native"
    if [[ $lane == observed ]]; then binary="$work/src/wepp_hill"; fi
    (cd "$deck/runs" && "$binary" <p16.run >../log)
    grep -q 'WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY' "$deck/log"
done
for field in wat element; do
    cmp "$work/clean/output/H16.$field.dat" "$work/observed/output/H16.$field.dat"
done
python3 - "$work/observed/log" <<'PY'
import math
import sys

crossings = []
impossible = []
with open(sys.argv[1]) as stream:
    for line in stream:
        row = line.split()
        if not row or row[0] not in {"BTMIN", "BTMSMALL", "BTMOUT"}:
            continue
        key = tuple(map(int, row[1:6]))
        if row[0] == "BTMIN":
            start = row
            small = None
            continue
        assert row[1:6] == start[1:6]
        if row[0] == "BTMSMALL":
            small = row
            continue
        if small is None:
            continue
        dz, frozen, ice, theta, por, flux, elapsed, reserve = map(float, start[6:])
        final_depth, final_ice, final_theta, seconds = map(float, row[6:])
        if theta <= por < final_theta:
            crossings.append(key)
        if theta <= 1 < final_theta:
            impossible.append(key)
        if key in [(1986, 43, 22, 1, 5), (1990, 361, 24, 1, 6)]:
            assert reserve == elapsed == 0 and frozen == final_depth and seconds == 3600
            melt = flux * seconds / 335e6
            assert math.isclose(ice - final_ice, melt, abs_tol=2e-10)
            assert math.isclose(theta + melt / (dz - frozen), final_theta, abs_tol=2e-7)
            for record in (start, small, row):
                print(*record)
assert crossings[0] == (1986, 43, 22, 1, 5)
assert impossible[0] == (1990, 361, 24, 1, 6)
print("Crossings from within porosity", len(crossings))
print("Crossings from at most one to above one", len(impossible))
PY
