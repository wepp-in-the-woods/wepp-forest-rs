#!/usr/bin/env bash
# Manual, synthetic, full-history scratch experiment. Run from the repository root.
set -euo pipefail
z=$(realpath "$(dirname "$0")")
d=$(dirname "$z")/d5
work=$(realpath "$1")
py=$PWD/.venv/bin/python
a=/workdir/scratch/forest-subsurface.pMVG3G/d5c
test -d "$work" && test -z "$(ls -A "$work")" || exit 1
"$py" -B -c 'import sys; sys.exit(not __debug__)'
(cd "$a" && sha256sum -c "$d/binaries.sha256")
for stem in cold_impact daily event_steps half half_events increments planes profile receiver regroup storms swap; do
    cmp "$d/$stem.csv" "$a/$stem.csv"
done
(cd "$a/0.5-8/model" && sha256sum -c "$z/source.sha256")
mkdir "$work"/{numeric,d1}
cp -L /workdir/scratch/forest-d5-spatial.oYEka5/d1/hourly "$work/d1/hourly"
bash "$z/../d5_integrated/repeat.sh" "$work/numeric"
"$py" -B "$z/timing.py" "$work"
"$py" -B "$z/sync_build.py" "$work" >"$work/build.log" 2>&1
bash "$z/tests.sh" "$work"
"$py" -B "$z/sync_histories.py" "$work" controls
"$py" -B "$z/sync_histories.py" "$work" planes
"$py" -B "$z/sync_histories.py" "$work" interaction
"$py" -B "$z/sync_reduce.py" "$work"
"$py" -B "$z/sync_histories.py" "$work" cross
"$py" -B "$d/swap_results.py" "$work/integrated"
"$py" -B "$z/midmonth.py" "$work"
"$py" -B "$z/midmonth.py" "$work" summarize
"$py" -B "$z/depth.py" "$work"
"$py" -B "$z/depth.py" "$work" summarize
"$py" -B "$z/quiet.py" "$work"
"$py" -B "$z/quiet.py" "$work" summarize
"$py" -B "$z/fine.py" "$work"
"$py" -B "$z/fine.py" "$work" summarize
"$py" -B "$z/compare.py" "$work"
"$py" -B "$z/antecedent.py" "$work"
"$py" -B "$z/exceptions.py" "$work"
"$py" -B "$z/verify.py" "$work"
MPLCONFIGDIR="$work/mpl" "$py" -B "$z/figure.py" "$work"
