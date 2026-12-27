#!/usr/bin/env bash
set -euo pipefail
p=docs/work-packages/20261226_hourly_snowpack
u="$p/surface"
py=.venv/bin/python
planes=/workdir/scratch/forest-spacing.q7giDE/final
fine=/workdir/scratch/forest-et-grid.dGvfXQ
field=/workdir/scratch/forest-drainage.OxzfJB/extra
archive=/workdir/scratch/forest-surface.FgN3yv
test -x "$py"
for dir in "$planes" "$fine" "$field" "$archive"; do
    test -d "$dir"
done
for csv in "$u"/*.csv; do
    cmp "$csv" "$archive/$(basename "$csv")"
done
work=$(realpath "${1:?fresh scratch directory}")
printf 'Campaign scratch %s\n' "$work"
out="$work/d1"
mkdir "$out"
for name in cedar blackwood field; do
    test -d "$archive/$name"
    ln -s "$archive/$name" "$out/$name"
done
deps="$archive/model/target/release/deps"
libs=("$deps"/libwepp_forest_input_contract-*.rlib)
test "${#libs[@]}" -eq 1
test -f "${libs[0]}"
rustc --edition 2024 -O "$u/hourly.rs" -L "dependency=$deps" \
    --extern "openwepp_input_contract=${libs[0]}" -o "$out/hourly"
"$py" -B "$u/results.py" "$planes" "$fine" "$field" "$out"
"$py" -B "$u/boundary.py" "$out"
"$py" -B "$u/clock.py" "$out" "$fine"
"$py" -B "$u/switch.py" "$out"
for stem in runs events differences hourly antecedent boundary clock switch layers; do
    cmp "$u/$stem.csv" "$out/$stem.csv"
done

d=docs/work-packages/20261227_subsurface_hydrology/d1
mkdir "$work/management" "$work/gradient" "$work/stock"
cp "$p/roots/audit.csv" "$work/management/"
"$py" -B "$p/roots/management.py" "$work/management"
cmp "$p/roots/exceptions.csv" "$work/management/exceptions.csv"
for b in cedar blackwood field; do
    cp -rL "$archive/$b" "$work/gradient/"
done
"$py" -B "$u/reduce.py" "$work/gradient"
cmp "$u/gradient.csv" "$work/gradient/gradient.csv"

git archive 6a39076a Cargo.toml Cargo.lock src third_party examples | tar -x -C "$work/stock"
(cd "$work/stock" && cargo build --release --locked -j 12)
for b in cedar blackwood; do
    for m in D S; do
        h="$work/stock/$b/$m"
        mkdir -p "$h"
        "$work/stock/target/release/wepp-forest-rs" hillslopes "$h/output" \
            "$field/$b/$m-room/runs/p421.run.toml" --threads 1 >"$h/log" 2>"$h/err"
    done
done
for t in 2 1; do
    /usr/bin/time -v "$py" -B "$d/observe.py" "$work/trace$t" "$t" >"$work/log$t" 2>&1
done
for step in paired reserve manifest ledger; do
    "$py" -B "$d/$step.py" "$work"
done
mkdir "$work/lineage"
"$py" -B "$p/n5/stage.py" "$work/lineage" /workdir/blackwood-three-TOsLHmyQ/P25/base \
    /workdir/warming-rrinit-20261006/snapshot /workdir/cedar-frost-buah7wjg
cmp "$p/n5/inputs.csv" "$work/lineage/inputs.csv"
cmp "$p/n5/inversions.csv" "$work/lineage/inversions.csv"
