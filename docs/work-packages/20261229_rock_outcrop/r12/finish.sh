#!/bin/bash
# Each process publishes only a fully verified cohort.
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
pids=()
for a in "$@"; do
  (
    exec 7>"$X/$a.lock"
    flock 7
    if test -f "$X/network/$a/main/verified.json" && test -f "$X/$a.audit.csv"; then exit 0; fi
    "$PY" -Bu "$J/validate.py" "$a"
    bash "$J/publish.sh" "$a"
    "$PY" -Bu "$J/route.py" "$a"
    "$PY" -Bu "$J/score.py" "$a"
  ) &
  pids+=($!)
done
failed=0
for pid in "${pids[@]}"; do wait "$pid" || failed=1; done
exit "$failed"
