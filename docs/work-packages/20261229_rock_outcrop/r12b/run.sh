#!/bin/bash
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 E="$X/retry"
test ! -e "$X/C"
"$PY" -B "$B/prepare.py"
"$PY" -Bu "$J/paired.py" 42 C >"$X/hills.log"
bash "$J/finish.sh" C >"$X/network.log" 2>&1
