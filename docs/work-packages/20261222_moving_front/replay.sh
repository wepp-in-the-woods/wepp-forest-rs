#!/usr/bin/env bash
# Run from the repository root. Both branches create fresh scratch trees.
set -euo pipefail
m=docs/work-packages/20261222_moving_front
p=.venv/bin/python
scratch=$(mktemp -d)
echo "$scratch"
out="$scratch/results"
mkdir "$out"
case ${1-lab} in
lab)
    "$p" -B "$m/build.py" "$scratch/lab"
    "$p" -B "$m/run.py" "$scratch/lab" "$out"
    "$p" -B "$m/check.py" "$out"
    for table in events water minerals sections spatial cycle fate geometry; do
        cmp "$m/$table.csv" "$out/$table.csv"
    done
    ;;
histories)
    a=docs/work-packages/20261221_hydrology_architecture
    w=docs/work-packages/20261221_conservative_water_state
    "$p" -B "$a/plan.py" | diff -u "$a/cases.csv" -
    "$p" -B "$w/build_water.py" "$scratch" fixed 716195208cb3180badb45b9b36b46099d9d30dee
    "$p" -B "$m/observe.py" "$scratch" "$out"
    cmp "$m/history.csv" "$out/history.csv"
    ;;
*) exit 2 ;;
esac
