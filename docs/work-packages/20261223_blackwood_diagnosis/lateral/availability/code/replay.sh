#!/usr/bin/env bash
# Launch from the repository root. Only the new scratch directory receives model outputs.
set -euo pipefail
root=$(git rev-parse --show-toplevel)
src=$(cd "$(dirname "$0")" && pwd)
cal=/home/workdir/blackwood-s7-11-wJBQjzfU/rerun/calibration
dest=$(mktemp -d /home/workdir/blackwood-hourly-XXXXXXXX)
echo "Scratch in $dest"
cp -R "$src" "$dest/code"
cd "$dest"
mkdir results
export PATH="$root/.venv/bin:$PATH"
p=$root/.venv/bin/python
bash code/build.sh "$root" >build.log 2>&1
bash code/watershed.sh "$root" "$cal" 25 >C25.log 2>&1 & high=$!
bash code/watershed.sh "$root" "$cal" 10 >C10.log 2>&1 & low=$!
bash code/trace.sh "$root" "$cal" >trace.log 2>&1 &&
bash code/swap.sh "$root" "$cal" >swap.log 2>&1 & trace=$!
"$p" -B code/validate.py "$root" "$cal" D10 D25 S10 S25 >controls.log 2>&1
"$p" -B code/water.py "$root" "$cal" D10 D25 >water-control.log 2>&1
wait "$trace"
wait "$high"
wait "$low"
"$p" -B code/validate.py "$root" "$cal" C10 C25
"$p" -B code/water.py "$root" "$cal" C10 C25
bash code/finish.sh "$root" "$cal"
