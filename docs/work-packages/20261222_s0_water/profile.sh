#!/usr/bin/env bash
set -euo pipefail
w=$(realpath "$1")
i=$2
d="$w/perf-$i"
mkdir "$d"
cp -r "$w/water/check/$i/runs" "$d/"
cd "$d"
taskset -c 6 perf record -e cycles:u -F 997 -o perf.data -- "$w/water/model" hillslopes out runs/hill.toml --threads 1 2>log
diff -qr "$w/water/check/$i/out" out
perf report --stdio --no-children --sort dso,symbol --show-total-period -i perf.data -t '|' >report.txt
