#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
v=$1
work=$2
py=${PYTHON:-/workdir/wepppy/.venv/bin/python}
mkdir -p "$work"/{10336660,14139800}
pids=()
trial() {
    "$py" -B trial.py "$v" "$work" "$@" 5 > "$work/$1/$2.log" 2>&1 &
    pids+=("$!")
}
trial 10336660 k85 0.85 1 19
trial 10336660 k75 0.75 1 19
trial 10336660 rock50 0.95 0.5 19
trial 10336660 rock25 0.95 0.25 19
trial 14139800 k110 1.10 1 160
trial 14139800 k120 1.20 1 160
trial 14139800 rock50 1 0.5 160
trial 14139800 rock25 1 0.25 160
for p in "${pids[@]}"; do wait "$p"; done
