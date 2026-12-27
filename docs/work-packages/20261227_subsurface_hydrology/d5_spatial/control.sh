#!/usr/bin/env bash
# Manual D5 control replay. Start at repo root, use a new scratch directory.
set -euo pipefail
s=$(realpath "$(dirname "$0")")
b=$(dirname "$s")
d=$b/d5
a=/workdir/scratch/forest-subsurface.pMVG3G/d5c
w=$(realpath "$1")
py=$PWD/.venv/bin/python
test -d "$w" && test -z "$(ls -A "$w")" || exit 1
(cd "$a" && sha256sum -c "$d/binaries.sha256")
for stem in cold_impact daily event_steps half half_events increments planes profile receiver regroup storms swap; do
    cmp "$d/$stem.csv" "$a/$stem.csv"
done
/usr/bin/time -v "$py" -B "$s/archive.py" "$w" >"$w/archive.log" 2>&1
rustc --edition 2024 -O "$d/pulse.rs" -o "$w/pulse"
"$w/pulse" >"$w/pulse.csv" 2>"$w/depth"
cmp "$d/pulse.csv" "$w/pulse.csv"
rustc --edition 2024 -O "$b/d4/bench.rs" -o "$w/bench"
"$w/bench" >"$w/out"
"$py" -B "$b/d4/check.py" "$w" >"$w/d4.log"
for stem in ref linear; do cmp "$w/$stem.csv" "$b/d4/$stem.csv"; done
diff <(cut -d, -f1-12 "$w/trials.csv") <(cut -d, -f1-12 "$b/d4/trials.csv")
mkdir -p "$w/tests/2-8"
cp -RL "$a/2-8/model" "$w/tests/2-8/model"
bash "$d/receiver.sh" "$w/tests" >"$w/receipt.log" 2>&1
diff <(grep 'CASE,' "$w/receipt.log" | sed 's/.*CASE,/after,/') <(grep '^after' "$d/receiver.csv")
"$py" -B "$s/trace.py" "$w" event
"$py" -B "$s/localize.py" "$w" event
/usr/bin/time -v "$py" -B "$s/instrument.py" "$w/control" >"$w/log" 2>&1
"$py" -B "$s/trace.py" "$w" series
MPLCONFIGDIR="$w/mpl" "$py" -B "$s/localize.py" "$w" series
