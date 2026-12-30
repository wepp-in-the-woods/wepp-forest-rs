#!/bin/bash
# R12's C slot is local to the new directory. Never write into the R12 archive.
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
test -z "$(ls -A "$X")"
export E="$X/retry"
"$PY" -B "$H/stage.py"
if "$PY" -Bu "$J/paired.py" 36 C > "$X/hills.log"; then
  echo "Expected the recorded hill 24 failure" >&2
  exit 1
fi
test "$(awk '$4!=0 {print $3}' "$X/hills.log")" = 24
"$PY" -Bu "$H/control.py" > "$X/control.log"
bash "$J/finish.sh" C > "$X/network.log" 2>&1
