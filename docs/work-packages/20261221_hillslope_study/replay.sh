#!/usr/bin/env bash
# From the repository root after uv sync --locked. Reserve the archive for A06.
set -euo pipefail
a=docs/work-packages/20261221_hydrology_architecture
w=docs/work-packages/20261221_conservative_water_state
j=docs/work-packages/20261221_hillslope_study
p=.venv/bin/python
pin=716195208cb3180badb45b9b36b46099d9d30dee
scratch=$(mktemp -d)
echo "$scratch"
out="$scratch/results"
mkdir "$out"
if [[ ${1:-} == histories ]]; then
    "$p" -B "$a/plan.py" | diff -u "$a/cases.csv" -
    git -C ../wepp-forest show b96bfced25b7388e930100693f5549df93375a99:release/wepp_261207_hill > "$scratch/native"
    echo "3679bc0e6b9d33338d1e6f7ca3cc6799e6f3c4f41692b4c922874fda961e2ef7  $scratch/native" | sha256sum -c -
    chmod +x "$scratch/native"
    "$p" -B "$w/build_water.py" "$scratch" fixed "$pin"
    cp "$scratch/fixed" "$scratch/plain"
    "$p" -B "$w/histories.py" "$scratch" fixed plain
    "$p" -B "$j/capture.py" "$scratch"
    "$p" -B "$j/cost.py" "$scratch"
    cp "$scratch/reuse" "$scratch/control"
    "$p" -B "$w/histories.py" "$scratch" reuse control
    "$p" -B "$j/cost.py" "$scratch" observed
    "$p" -B "$w/histories.py" "$scratch" observed
    "$p" -B "$j/verify.py" "$scratch" "$out" daily
    taskset -c 6 "$p" -B "$a/bench.py" "$scratch" serial native plain fixed reuse
    taskset -c 6 "$p" -B "$a/bench.py" "$scratch" common native plain fixed reuse --common
    "$p" -B "$j/verify.py" "$scratch" "$out"
    "$p" -B "$j/field.py" "${2:-$scratch/field}" "$out"
    "$p" -B "$j/lab.py" "$scratch" "$scratch/matrix" matrix
    cp "$scratch/matrix/patches.csv" "$out"
    "$p" -B "$j/contrasts.py" "${2:-$scratch/field}" "$out"
else
    "$p" -B "$j/lab.py" "$scratch" "$scratch/matrix" matrix
    cp "$scratch/matrix/patches.csv" "$out"
fi
"$p" -B "$j/cascade.py" "$scratch/matrix" "$out"
for mode in original rescue; do
    "$p" -B "$j/lab.py" "$scratch" "$scratch/$mode" "$mode"
done
"$p" -B "$j/analyze.py" "$scratch" "$out"
for name in inputs sections classes failures transport_failures totals reference patches cascade hydrographs; do
    cmp "$out/$name.csv" "$j/$name.csv"
done
if [[ ${1:-} == histories ]]; then
    taskset -c 6 "$p" -B "$j/lab.py" "$scratch" "$scratch/timed" timed
    cp "$scratch/timed/component.csv" "$out"
    for name in files inventory paired observations contrasts budgets chemistry harvest; do
        cmp "$out/$name.csv" "$j/$name.csv"
    done
fi
