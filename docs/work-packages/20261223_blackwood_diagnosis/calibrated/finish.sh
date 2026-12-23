#!/usr/bin/env bash
# Recheck existing complete runs without repeating model execution.
set -euo pipefail
study=$(cd "$(dirname "$0")" && pwd)
p=$(realpath "$1/.venv/bin")/python
cd "$2"
mkdir -p results
for task in verify water compare render; do
  "$p" -B "$study/$task.py"
done
