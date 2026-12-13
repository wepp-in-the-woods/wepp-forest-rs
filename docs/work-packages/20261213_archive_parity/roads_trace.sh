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
    patch --fuzz=0 -p2 <"$pkg/roads_trace.diff"
    make -j12 wepp_hill
    make prepare_watershed_includes
) >"$work/build.log" 2>&1
for name in roads-broad-site_cap roads-daily-erosion_road_cap; do
    deck="$work/$name"
    python3 -B tools/stage_hillslope.py "roads/$name/p1.run" "$deck"
    mkdir -p "$deck/observed/output"
    cp -r "$deck/runs" "$deck/observed/"
    (cd "$deck/runs" && "$work/native" <p1.run >../log)
    (cd "$deck/observed/runs" && "$work/src/wepp_hill" <p1.run >../log)
    for field in wat element; do
        cmp "$deck/output/H1.$field.dat" "$deck/observed/output/H1.$field.dat"
    done
    awk '$1~/^(FRC|SURP|RAW|FORCING|DRIVE|TIM|SAMPLE|UNCLAMPED|GROUP)$/ {$1=$1;print}' \
        "$deck/observed/log" >"$deck/peak.log"
    grep -E '^(FORCING|UNCLAMPED|GROUP) ' "$deck/peak.log"
done
