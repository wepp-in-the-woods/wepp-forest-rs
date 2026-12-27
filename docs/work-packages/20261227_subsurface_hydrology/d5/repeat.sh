#!/usr/bin/env bash
# Manual after D1. Use a fresh scratch root. Retain failed histories separately.
set -eu
d=$(realpath "$(dirname "$0")")
w=$(realpath "${1:?campaign root}")
p=.venv/bin/python
snow=docs/work-packages/20261226_hourly_snowpack
stages=(1-8 2-8 1-4 1-16 1-60 1-120)
mkdir "$w"/{d5,d5b,d5c,legacy}
"$p" -B "$snow/lateral/build.py" "$w/legacy/model"
sh "$snow/lateral/pulse.sh" "$w/legacy"
"$p" -B "$snow/invariance/probes.py" /workdir/scratch/forest-spacing.q7giDE/final "$w/d5c"
rustc --edition 2024 -O "$d/pulse.rs" -o "$w/d5c/pulse"
"$w/d5c/pulse" >"$w/d5c/pulse.csv"
# Reconstruct the two superseded kernels without modifying any checkout.
for name in d5 d5b d5c; do
    out="$w/$name"
    code="$d"
    if [[ $name != d5c ]]; then
        mkdir "$out/recipe"
        cp -R "$d" "$out/recipe/d5"
        for earlier in d1 d2 d4; do
            ln -s "$(realpath "$d/../$earlier")" "$out/recipe/$earlier"
        done
        code="$out/recipe/d5"
        sed -i '/^    guard(path/d' "$code/build_column.py"
        if [[ $name == d5 ]]; then
            patch "$code/column.rs" <"$d/direct.patch"
        fi
    fi
    /usr/bin/time -v "$p" -B "$code/build_column.py" "$out" "${stages[@]}" >"$w/build$name.log" 2>&1
    awk 'length($1)==64 {print $1 "  " $2}' "$w/build$name.log" >"$out/binaries.sha256"
    test "$(wc -l <"$out/binaries.sha256")" -eq 6
    sha256sum -c "$out/binaries.sha256"
    /usr/bin/time -v "$p" -B "$d/planes_run.py" "$out" >"$w/replay$name.log" 2>&1
    if [[ $name == d5 ]]; then
        grep '^FAILED' "$w/replay$name.log"
        continue
    fi
    grep '^24 24$' "$w/replay$name.log"
    stage=before
    if [[ $name == d5c ]]; then stage=after; fi
    bash "$d/receiver.sh" "$out" >"$w/cold-$stage.log" 2>&1
    "$p" -B "$d/inspect_planes.py" "$out"
done
"$p" -B "$d/half.py" "$w/d5c"
"$p" -B "$d/half.py" "$w/d5c" reduce
"$p" -B "$d/refine.py" "$w/d5c"
"$p" -B "$d/diagnosis.py" "$w/d5c"
"$p" -B "$d/swap.py" "$w/d5c"
"$p" -B "$d/swap_results.py" "$w/d5c"
