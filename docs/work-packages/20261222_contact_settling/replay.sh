#!/usr/bin/env bash
# Repository root, project Python, scratch-only controls.
set -euo pipefail
k=docs/work-packages/20261222_contact_settling
p=.venv/bin/python
scratch=$(mktemp -d)
echo "$scratch"
out="$scratch/results"
mkdir "$out"
lab() { "$p" -B "$k/run.py" "$scratch/lab" "$@"; }
if [[ ${1:-} == histories ]]; then
    w=docs/work-packages/20261221_conservative_water_state
    a=docs/work-packages/20261221_hydrology_architecture
    j=docs/work-packages/20261221_hillslope_study
    "$p" -B "$a/plan.py" | diff -u "$a/cases.csv" -
    git -C ../wepp-forest show b96bfced25b7388e930100693f5549df93375a99:release/wepp_261207_hill > "$scratch/native"
    echo "3679bc0e6b9d33338d1e6f7ca3cc6799e6f3c4f41692b4c922874fda961e2ef7  $scratch/native" | sha256sum -c -
    chmod +x "$scratch/native"
    "$p" -B "$w/build_water.py" "$scratch" fixed 716195208cb3180badb45b9b36b46099d9d30dee
    "$p" -B "$k/measure.py" "$scratch" work
    "$p" -B "$k/measure.py" "$scratch" report "$scratch"
    "$p" -B "$j/cost.py" "$scratch"
    "$p" -B "$k/shortcut.py" "$scratch"
    taskset -c 6 "$p" -B -c 'import sys;sys.path.insert(0,sys.argv.pop(1));import bench;bench.DEVELOPMENT=(1617,1660);bench.main()' "$a" "$scratch" paired native fixed reuse ranges constants
    "$p" -B "$k/performance.py" "$scratch" "$out"
    "$p" -B "$k/history.py" "$scratch" "$out"
    cmp "$k/work.csv" "$out/work.csv"
    cmp "$k/histories.csv" "$out/histories.csv"
    exit 0
fi
lab build
lab 1641 exact
lab 1641 phase
lab 925 exact & grade=$!
lab 1641 muscl & short=$!
lab 925 muscl & routed=$!
wait "$grade"
wait "$short"
wait "$routed"
lab 1641 age & front=$!
lab 925 age
wait "$front"
"$p" -B "$k/results.py" "$scratch/lab" "$out"
for name in events sections minerals differences arrival phase onset settling; do
    cmp "$out/$name.csv" "$k/$name.csv"
done
