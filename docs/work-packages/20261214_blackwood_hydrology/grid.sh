#!/usr/bin/env bash
set -euo pipefail
export pkg=$(dirname "$(realpath "$0")")
export base=$1 work=$2
mkdir -p "$work"
xargs -P 6 -n 6 bash -ec '
    name=$1
    shift
    python3 -B "$pkg/simulate.py" "$base" "$work/$name" "$@" 6 > "$work/$name.log" 2>&1
' simulation
