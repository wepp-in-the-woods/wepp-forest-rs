#!/usr/bin/env bash
# Run at the archived revision, never in the active model source tree.
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
root=$(git -C "$src" rev-parse --show-toplevel)
rev=79a14fcfcb8f61d08269d4b95d535eaa257c793a
p=python3
case "$*" in
  ""|--check) ;;
  *) echo "Usage: bash replay.sh [--check]" >&2; exit 2 ;;
esac
dest=$(mktemp -d "${TMPDIR:-/tmp}/wepp-gradient-XXXXXXXX")
printf 'Replay in %s\n' "$dest"
cd "$dest"
mkdir -p results probe base/src/continuous
cp -R "$src/code" "$src/raw" .
git -C "$root" archive "$rev" Cargo.toml Cargo.lock src third_party examples \
  docs/work-packages/20261212_alfalfa_frost docs/work-packages/20261212_tile_inlet \
  docs/work-packages/20261213_hourly_tile docs/work-packages/20261213_sediment_precision |
  tar -x -C probe
cp probe/src/continuous/soil.rs base/src/continuous/
"$p" -B code/prepare.py
if [[ ${1:-} == --check ]]; then
  bash code/test.sh --skip campaigns --skip costs --skip matched_splits
  for file in checks_{D,S}.csv matched_{D,S}.csv; do
    cmp "$src/results/$file" "results/$file"
  done
  exit 0
fi
bash code/test.sh
"$p" -B code/parse.py
"$p" -B code/analyze.py
"$p" -B code/report.py
for file in checks_{D,S}.csv matched_{D,S}.csv comparison.csv perch.csv; do
  cmp "$src/results/$file" "results/$file"
done
printf 'Column results match. View %s/compare.html\n' "$dest"
