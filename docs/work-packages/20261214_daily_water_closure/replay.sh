#!/usr/bin/env bash
# Run from the Rust root with a Forest clone, fresh scratch, and optionally
# a completed copy of the original comparison to use as the clean reference.
set -euo pipefail
pkg=$(dirname "$(realpath "$0")")
py=${PYTHON:-python3}
mkdir "$2"
root=$(realpath "$2")
export TMPDIR="$root"
study=${3:-"$root/study"}
if [[ $# == 2 ]]; then
    bash "$pkg/../20261214_hillslope_balances/replay.sh" "$1" "$study"
fi
work="$root/trace"
bash "$pkg/build.sh" "$1" "$work"
"$py" -B "$pkg/run_panel.py" "$work"
"$py" -B "$pkg/run_panel.py" "$work/clean" parent fix
"$py" -B "$pkg/closure.py" "$study" "$work"
"$py" -B "$pkg/pullman.py" "$work"
