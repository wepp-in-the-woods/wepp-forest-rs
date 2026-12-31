#!/bin/bash
# Keep the revised inputs on one release build. Verify each arm before routing.
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
hills() {
  E="$X/retry" "$PY" -Bu "$J/paired.py" "$@"
}
hills 46 C Z shared repeat >"$X/full-C.log"
(
  bash "$J/finish.sh" C Z
  "$PY" -Bu "$J/route.py" C restart
) >"$X/full-C-net.log" 2>&1 &
cz=$!
hills 44 E >"$X/full-E.log"
bash "$J/finish.sh" E >"$X/full-E-net.log" 2>&1 &
e=$!
hills 44 F >"$X/full-F.log"
bash "$J/finish.sh" F >"$X/full-F-net.log" 2>&1 &
f=$!
"$PY" -B "$J/compare.py"
wait "$cz"
wait "$e"
wait "$f"
